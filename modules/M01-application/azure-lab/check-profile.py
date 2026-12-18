#!/usr/bin/env python3
"""Fail closed unless the compiled plan contains exactly the bounded demo apps."""
import json
import sys
from pathlib import Path
NAMES = {"redis", "eventbus", "postgres", "identity-api", "basket-api",
         "catalog-api", "ordering-api", "order-processor", "payment-processor",
         "webhooks-api", "mobile-bff", "webhooksclient", "webapp"}
def validate(inventory):
    apps = [r for t in inventory["templates"] for r in t["resources"]
            if r.get("type","").lower()=="microsoft.app/containerapps"]
    if len(apps) != 13 or {a.get("appName") for a in apps} != NAMES:
        raise ValueError("Unexpected/missing application names or duplicate templates")
    cpu_total = ram_total = 0
    external = set()
    for a in apps:
        name = a["appName"]
        cpu, ram = (1, 2) if name in {"postgres","eventbus"} else (0.5, 1)
        if a["minReplicas"] != 1 or a["maxReplicas"] != 1:
            raise ValueError(f"{name}: replica limits not fixed")
        if a.get("minReplicasSource") != "literal" or a.get("maxReplicasSource") != "literal":
            raise ValueError(f"{name}: scaling limits not literal")
        c = a["containers"]
        if not isinstance(c, list) or len(c) != 1:
            raise ValueError(f"{name}: container count not bounded")
        if c[0]["cpu"] != cpu or c[0]["memory"] != f"{ram}Gi":
            raise ValueError(f"{name}: resource limits differ from review")
        if c[0]["cpuSource"] not in {"literal","numeric-expression"} or c[0]["memorySource"] != "literal":
            raise ValueError(f"{name}: resources use unresolved or overridable defaults")
        if a["externalIngress"] is True:
            external.add(name)
        elif a["externalIngress"] is not False:
            raise ValueError(f"{name}: ingress unresolved")
        cpu_total += cpu
        ram_total += ram
    if external != {"webapp","identity-api","mobile-bff"}:
        raise ValueError("Unexpected external ingress")
    return {"profile": "M01 bounded demo", "apps": len(apps),
            "max_replicas_total": len(apps), "max_vcpu": cpu_total,
            "max_memory_gib": ram_total, "vcpu_hours_2h": cpu_total*2,
            "gib_hours_2h": ram_total*2, "external_ingress": sorted(external),
            "warning": "Per-revision configured limits, not a financial or resource-group quota. No cloud deployment, Azure rate estimate or availability proof."}
if __name__=="__main__":
    result=validate(json.loads(Path(sys.argv[1]).read_text()))
    Path(sys.argv[2]).write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
