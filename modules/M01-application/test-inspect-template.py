"""Synthetic fixture tests, not evidence of Azure resources."""
import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location("inspect_template", Path(__file__).with_name("inspect-template.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
template = {"resources": {"app": {
    "type": "Microsoft.App/containerApps",
    "name": "PRIVATE_NAME",
    "properties": {
        "configuration": {"ingress": {"external": True}, "secrets": [{"value": "PRIVATE_SECRET"}]},
        "template": {
            "scale": {"minReplicas": 1, "maxReplicas": "[parameters('max')]"},
            "containers": [{"name": "PRIVATE_NAME", "resources": {"cpu": 0.5, "memory": "1Gi"}}],
        },
    },
}}}
items = list(mod.resources(template))
assert len(items) == 1
assert items[0]["containers"][0]["cpu"] == 0.5 and items[0]["containers"][0]["memory"] == "1Gi"
assert items[0]["maxReplicas"] == "unresolved"
assert items[0]["externalIngress"] is True
assert "PRIVATE" not in str(items)
nested = {"resources": [{"type": "Microsoft.Resources/deployments", "properties": {"template": template}}]}
assert len(list(mod.resources(nested))) == 2
assert list(mod.resources({"resources": "[something()]" }))[0]["type"] == "unresolved resource collection"
assert mod.cost_field("[json('0.5')]", {}) == (0.5, "numeric-expression")
assert mod.cost_field("[parameters('x')]", {"parameters":{"x":{"type":"int","defaultValue":2}}}) == (2,"parameter-default:literal")
assert mod.cost_field("[parameters('x')]", {"parameters":{"x":{"type":"secureString","defaultValue":"123"}}}) == ("unresolved","parameter-unresolved")
assert mod.cost_field(None, {}) == ("unresolved","omitted")
print("11 offline inventory logic checks passed")
