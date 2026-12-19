"""Independent ARM reference for the full eShop Bicep deployment."""
from graphlib import TopologicalSorter, CycleError

import graph

# Keep all original positions. Stagger the other dependencies by layer.
EXTRA = {
    "mobile-bff": (320, 340),
    "webhooksclient": (320, 560),
    "order-processor": (320, 780),
    "payment-processor": (320, 1000),
    "ordering-api": (640, 340),
    "webhooks-api": (640, 560),
    "basket-api": (640, 780),
    "identity-api": (960, 440),
    "redis": (1280, 780),
    "eventbus": (1280, 1000),
}
ENTRIES = {"mobile-bff", "webhooksclient", "order-processor", "payment-processor"}
BASE = "Microsoft.CloudHealth/healthmodels/"


def reference(g):
    template = graph.azure(g)
    ids = {n["id"] for n in g["nodes"]}
    pairs = {(e["source"], e["target"]) for e in g["edges"]}
    if ids != set(EXTRA).union(graph.CATALOG) or len(pairs) != 25:
        raise ValueError("review component coverage")
    if ids - {b for _, b in pairs} != ENTRIES | {"webapp"}:
        raise ValueError("review root connections")
    order = TopologicalSorter()
    for a, b in pairs:
        if a not in ids or b not in ids:
            raise ValueError("unknown endpoint")
        order.add(a, b)
    try:
        order.prepare()
    except CycleError as exc:
        raise ValueError("health graph cycle") from exc

    def add(kind, key, props, endpoints=()):
        template["resources"].append({
            "type": BASE + kind, "apiVersion": graph.API,
            "name": f"[format('{{0}}/aarm-{key}', parameters('modelName'))]",
            "properties": props,
            "dependsOn": [f"[resourceId('{BASE}entities', parameters('modelName'), 'aarm-{n}')]"
                          for n in endpoints]})

    for name, (x, y) in EXTRA.items():
        add("entities", name, {"displayName": name, "impact": "Suppressed",
                               "canvasPosition": {"x": x, "y": y}})
    for name in sorted(ENTRIES):
        add("relationships", "link-root-" + name, {
            "parentEntityName": "[parameters('rootEntityName')]",
            "childEntityName": "aarm-" + name}, [name])
    for a, b in sorted(pairs - {graph.CATALOG[:2], graph.CATALOG[1:]}):
        add("relationships", f"link-{a}-to-{b}", {
            "parentEntityName": "aarm-" + a, "childEntityName": "aarm-" + b}, [a, b])
    return template
