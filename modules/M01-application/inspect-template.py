#!/usr/bin/env python3
"""Extract a conservative inventory from compiled ARM templates, never raw values/secrets."""
import json
import re
import sys
from pathlib import Path

RESOURCE_TYPE = re.compile(r"^Microsoft\.[A-Za-z0-9.]+(?:/[A-Za-z0-9_.-]+)+$", re.I)
SAFE_SKU = re.compile(r"^(?:Basic|Standard|Premium|Free|Consumption|Dedicated|PerGB2018|CapacityReservation|D[0-9]+|E[0-9]+|F[0-9]+|[A-Z]+[0-9]+[a-z]?)$", re.I)
SAFE_SIZE = re.compile(r"^[0-9]+(?:\.[0-9]+)?\s?(?:Gi|Mi|G|M|GiB|MiB|GB|MB)?$")

def size(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value
    if isinstance(value, str) and SAFE_SIZE.fullmatch(value):
        return value
    return "unresolved"

def sku(value):
    if isinstance(value, str) and SAFE_SKU.fullmatch(value):
        return value
    return "unresolved"

# Do not evaluate arbitrary ARM code or print expressions. Resolve only literal
# defaults and literal numeric functions; mark the provenance for admission review.
_REF = re.compile(r"^\[(parameters|variables)\('([A-Za-z0-9_.-]+)'\)\]$", re.I)
_NUM = re.compile(r"^\[(json|int|float)\('([0-9]+(?:\.[0-9]+)?)'\)\]$", re.I)
_CALL = re.compile(r"^\[([A-Za-z]+)\(")
APP_NAMES = {"redis", "eventbus", "postgres", "identity-api", "basket-api",
             "catalog-api", "ordering-api", "order-processor", "payment-processor",
             "webhooks-api", "mobile-bff", "webhooksclient", "webapp"}

def resolve(value, template, seen=()):
    if len(seen) >= 8:
        return None, "reference-depth-limit"
    if value is None:
        return None, "omitted"
    if not isinstance(value, str) or not value.startswith("["):
        return value, "literal"
    ref = _REF.fullmatch(value)
    if ref:
        kind, name = ref.groups()
        kind = kind.lower()
        key = (kind, name)
        if key in seen:
            return None, "reference-cycle"
        if kind == "parameters":
            param = template.get("parameters", {}).get(name, {})
            if not isinstance(param, dict) or str(param.get("type", "")).lower().startswith("secure"):
                return None, "parameter-unresolved"
            if "defaultValue" not in param:
                return None, "parameter-without-default"
            candidate, provenance = resolve(param["defaultValue"], template, seen+(key,))
            return candidate, "parameter-default:" + provenance
        variables = template.get("variables", {})
        if name not in variables:
            return None, "variable-unresolved"
        candidate, provenance = resolve(variables[name], template, seen+(key,))
        return candidate, "variable:" + provenance
    n = _NUM.fullmatch(value)
    if n:
        try:
            return (int(n.group(2)) if n.group(1).lower()=="int" else float(n.group(2))), "numeric-expression"
        except ValueError:
            return None, "numeric-expression-unresolved"
    return None, "other-expression"

def cost_field(value, template):
    result, provenance = resolve(value, template)
    return size(result), provenance

def resources(template, parent_type=""):
    items = template.get("resources", [])
    if isinstance(items, dict):
        items = items.values()
    if not isinstance(items, (list, tuple)) and not hasattr(items, "__iter__"):
        yield {"type": "unresolved resource collection"}
        return
    if isinstance(items, str):
        yield {"type": "unresolved resource collection"}
        return
    for item in items:
        if not isinstance(item, dict):
            yield {"type": "unresolved resource"}
            continue
        t = item.get("type", "")
        if not isinstance(t, str):
            t = ""
        if not RESOURCE_TYPE.fullmatch(t) and parent_type and re.fullmatch(r"[A-Za-z0-9_.-]+", t):
            t = f"{parent_type}/{t}"
        if not RESOURCE_TYPE.fullmatch(t):
            t = "unresolved resource type"
        p = item.get("properties") if isinstance(item.get("properties"), dict) else {}
        entry = {"type": t, "conditional": "condition" in item, "looped": "copy" in item}
        if "sku" in item:
            s = item["sku"]
            entry["sku"] = {k: sku(s[k]) for k in ("name", "tier") if k in s} if isinstance(s, dict) else sku(s)
        if t.lower() == "microsoft.app/containerapps":
            tpl = p.get("template") if isinstance(p.get("template"), dict) else {}
            scale = tpl.get("scale") if isinstance(tpl.get("scale"), dict) else {}
            cfg = p.get("configuration") if isinstance(p.get("configuration"), dict) else {}
            ingress = cfg.get("ingress") if isinstance(cfg.get("ingress"), dict) else {}
            for field in ("minReplicas", "maxReplicas"):
                entry[field], entry[field+"Source"] = cost_field(scale.get(field), template)
            entry["externalIngress"], entry["externalIngressSource"] = cost_field(ingress.get("external"), template)
            app_name, _ = resolve(item.get("name"), template)
            if isinstance(app_name, str) and app_name in APP_NAMES:
                entry["appName"] = app_name
            containers = tpl.get("containers", [])
            entry["containers"] = []
            if isinstance(containers, list) and containers:
                for c in containers:
                    raw = c.get("resources") if isinstance(c, dict) else None
                    raw, resource_source = resolve(raw, template)
                    if not isinstance(raw, dict):
                        raw = {}
                    cpu, cpu_source = cost_field(raw.get("cpu"), template)
                    memory, memory_source = cost_field(raw.get("memory"), template)
                    entry["containers"].append({"cpu": cpu, "memory": memory,
                        "cpuSource": cpu_source, "memorySource": memory_source,
                        "resourcesSource": resource_source})
            else:
                entry["containers"] = "unresolved"
        if t.lower() == "microsoft.app/managedenvironments":
            profiles = p.get("workloadProfiles")
            entry["workloadProfiles"] = [
                {"type": sku(v.get("workloadProfileType")), "minimumCount": size(v.get("minimumCount")), "maximumCount": size(v.get("maximumCount"))}
                for v in profiles if isinstance(v, dict)
            ] if isinstance(profiles, list) else "unresolved"
        if t.lower() == "microsoft.operationalinsights/workspaces":
            s = p.get("sku")
            entry["workspaceSku"] = sku(s.get("name")) if isinstance(s, dict) else "unresolved"
            entry["retentionDays"] = size(p.get("retentionInDays"))
        if "quota" in p:
            entry["quota"] = size(p.get("quota"))
        yield entry
        if "resources" in item:
            yield from resources(item, t if t.startswith("Microsoft.") else "")
        if isinstance(p.get("template"), dict) and "resources" in p["template"]:
            yield from resources(p["template"])

def main():
    directory = Path(sys.argv[1])
    output = Path(sys.argv[2])
    templates = []
    for path in sorted(directory.glob("template-*.json")):
        data = json.loads(path.read_text())
        templates.append({"template": path.name, "resources": list(resources(data))})
    if not templates or not any(t["resources"] for t in templates):
        raise SystemExit("No inventory emitted; do not approve cloud deploy.")
    report = {
        "status": "offline preview only",
        "region_assumption": "westeurope",
        "warning": "Not an ARM what-if, quota check or cost estimate. Per-template entries can duplicate nested modules; do not sum until verified. Literal parameter defaults are not deployed values; omitted/unknown fields and overrides require review.",
        "templates": templates,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
if __name__ == "__main__":
    main()
