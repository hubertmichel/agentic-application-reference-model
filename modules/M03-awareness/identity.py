"""Reproduce the Contoso Commerce lab identity offline. No runtime discovery."""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODULES = HERE.parent
PIN = "M01-application/upstream.sha"
MAP = "M02-observability/dependency-map.json"
BASELINE = "M02-observability/evidence/2026-12-19-baseline.json"
MANIFEST = HERE / "application.manifest.json"
SCHEMA = HERE / "application.schema.json"
START = "2026-12-19T12:53:09Z"
END = "2026-12-19T13:53:09Z"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON property")
        result[key] = value
    return result


def read(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def build(pin, graph, snapshot):
    require(re.fullmatch("[0-9a-f]{40}", pin) and graph["source_commit"] == pin,
            "M01 and M02 revisions must match")
    require(graph["schema"] == "aarm.m02.dependency-map.v1" and
            graph["classification"] == "declared_not_observed", "unsupported map")
    nodes = graph["nodes"]
    ids = [node["id"] for node in nodes]
    require(all(isinstance(key, str) and re.fullmatch("[a-z][a-z0-9-]*", key)
                for key in ids) and len(ids) == len(set(ids)), "invalid component IDs")
    require(Counter(node["kind"] for node in nodes) ==
            {"application": 10, "infrastructure": 3}, "unexpected component mix")
    require(snapshot["schema"] == "aarm.m02.snapshot.v1" and
            snapshot["region"] == "westeurope" and
            snapshot["window_utc"] == {"start": START, "end": END},
            "wrong historical scope")
    require(type(snapshot["app_count"]) is int and snapshot["app_count"] == len(ids),
            "different inventory counts")
    require(snapshot["platform_baseline_passed"] is True and
            snapshot["traces"] == "not_measured", "unexpected evidence status")
    return {
        "schema": "aarm.m03.application.v1",
        "application_id": "contoso-commerce",
        "display_name": "Contoso Commerce",
        "source": {"repository": "dotnet/eShop", "revision": pin},
        "environment": {"id": "lab01", "platform": "Azure Container Apps",
                        "region": snapshot["region"]},
        "declared_components": sorted(
            ({"id": node["id"], "kind": node["kind"]} for node in nodes),
            key=lambda node: node["id"]),
        "historical_evidence": {"window_utc": snapshot["window_utc"],
                                "application_count": snapshot["app_count"],
                                "traces": "not_measured"},
        "runtime": {"deployed_revision": None, "current_health": "unknown"},
        "allowed_actions": [],
        "references_relative_to_modules": [PIN, MAP, BASELINE],
    }


def schema():
    # Closed profile for this lab. Exact evidence matching is a separate check.
    def closed(**properties):
        return {"type": "object", "required": list(properties),
                "properties": properties, "additionalProperties": False}

    def fixed(value):
        return {"const": value}

    component = closed(id={"type": "string", "pattern": "^[a-z][a-z0-9-]*$"},
                       kind={"enum": ["application", "infrastructure"]})
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "AARM M03.1 – Contoso Commerce lab01",
        **closed(
            schema=fixed("aarm.m03.application.v1"),
            application_id=fixed("contoso-commerce"),
            display_name=fixed("Contoso Commerce"),
            source=closed(repository=fixed("dotnet/eShop"),
                          revision={"type": "string", "minLength": 40, "maxLength": 40,
                                    "pattern": "^[0-9a-f]{40}$"}),
            environment=closed(id=fixed("lab01"), platform=fixed("Azure Container Apps"),
                               region=fixed("westeurope")),
            declared_components={"type": "array", "minItems": 13, "maxItems": 13,
                                 "uniqueItems": True, "items": component},
            historical_evidence=closed(window_utc=closed(start=fixed(START), end=fixed(END)),
                                       application_count=fixed(13), traces=fixed("not_measured")),
            runtime=closed(deployed_revision=fixed(None), current_health=fixed("unknown")),
            allowed_actions=fixed([]),
            references_relative_to_modules=fixed([PIN, MAP, BASELINE])),
    }


def expected():
    return build((MODULES / PIN).read_text(encoding="utf-8").strip(),
                 read(MODULES / MAP), read(MODULES / BASELINE))


def encode(data):
    return json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def check(path, data):
    require(encode(read(path)) == encode(data), f"review drift in {path.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate both local JSON files")
    args = parser.parse_args()
    for target, content in [(MANIFEST, expected()), (SCHEMA, schema())]:
        if args.write:
            target.write_text(encode(content), encoding="utf-8")
        check(target, content)
    print("Contoso Commerce | lab01 | 13 declared components | current health unknown")
