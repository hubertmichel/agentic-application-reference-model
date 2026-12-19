"""Compare Bicep build output to the independently generated M03 ARM baseline."""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def normalize(template):
    # Bicep uses two format placeholders for a child of an existing parent.
    by_name = {}
    for item in template["resources"]:
        resource = item.copy()
        name = resource.pop("name")
        match = re.fullmatch(
            r"\[format\('\{0\}/\{1\}', parameters\('modelName'\), '(aarm-[a-z-]+)'\)\]", name)
        if match:
            name = "[format('{0}/" + match[1] + "', parameters('modelName'))]"
        if name in by_name:
            raise ValueError(f"duplicate resource {name}")
        resource["dependsOn"] = sorted(resource.get("dependsOn", []))
        by_name[name] = resource
    return by_name


def compare(actual, reference):
    for field in ("$schema", "contentVersion", "parameters", "resources"):
        if field not in actual:
            raise ValueError(f"missing {field}")
    if actual["$schema"] != reference["$schema"] or actual["contentVersion"] != reference["contentVersion"]:
        raise ValueError("unexpected deployment scope or version")
    params = {name: {k: v for k, v in p.items() if k != "metadata"}
              for name, p in actual["parameters"].items()}
    if params != reference["parameters"]:
        raise ValueError(f"parameter drift: {params}")
    expected, compiled = normalize(reference), normalize(actual)
    if len(expected) != 8 or compiled.keys() != expected.keys():
        raise ValueError(f"unexpected resource set: {compiled.keys() ^ expected.keys()}")
    for name in sorted(expected):
        if compiled[name] != expected[name]:
            raise ValueError(f"drift in {name}: {compiled[name]} vs {expected[name]}")


if __name__ == "__main__":
    compare(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8-sig")),
            json.loads((HERE / "azure.catalog.arm.json").read_text(encoding="utf-8")))
    params = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8-sig"))["parameters"]
    if params != {k: {"value": "hm-aarm-m03-weu-lab01"} for k in ("modelName", "rootEntityName")}:
        raise ValueError("lab01 target drift")
    print("Bicep matches ARM: 4 entities, 4 relationships, endpoint dependencies and lab01 parameters.")
