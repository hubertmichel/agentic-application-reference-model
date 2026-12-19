"""Generate offline views from the verified M03 identity and M02 declarations."""
import argparse
import csv
import io
import re
from collections import defaultdict, deque

import identity as app

CATALOG = ("webapp", "catalog-api", "postgres")
API = "2026-11-01"


def graph(manifest, source):
    app.require(source["source_commit"] == manifest["source"]["revision"] and
                source["classification"] == "declared_not_observed", "map provenance")
    nodes = manifest["declared_components"]
    ids = {x["id"] for x in nodes}
    edges = []
    pairs = set()
    for item in source["dependencies"]:
        a, b = item["source"], item["target"]
        app.require(a in ids and b in ids and a != b, "invalid endpoint")
        app.require((a, b) not in pairs, "parallel or duplicate edge needs review")
        pairs.add((a, b))
        app.require(item["kind"] in {"reference", "identity_url", "route", "database"}
                    and re.fullmatch(r"[a-zA-Z0-9_]+", item["detail"]), "unexpected relation")
        edges.append({key: item[key] for key in ("source", "target", "kind", "detail")})
    app.require(len(edges) == 25, "review the lab topology")
    return {"schema": "aarm.m03.graph.v1", "application_id": manifest["application_id"],
            "environment_id": manifest["environment"]["id"],
            "revision": source["source_commit"], "classification": source["classification"],
            "current_health": "unknown", "nodes": nodes,
            "edges": sorted(edges, key=lambda e: (e["source"], e["target"]))}


def impact(g, target):
    """One deterministic shortest path per upstream consumer, even with cycles."""
    app.require(target in {n["id"] for n in g["nodes"]}, "unknown component")
    reverse = defaultdict(set)
    for edge in g["edges"]:
        reverse[edge["target"]].add(edge["source"])
    queue = deque([target])
    paths = {target: [target]}
    while queue:
        child = queue.popleft()
        for parent in sorted(reverse[child]):
            if parent not in paths:
                paths[parent] = [parent] + paths[child]
                queue.append(parent)
    del paths[target]
    return {"hypothetical_loss": target, "observed_incident": False,
            "direct": sorted(k for k, v in paths.items() if len(v) == 2),
            "indirect": sorted(k for k, v in paths.items() if len(v) > 2),
            "possible_paths": paths}


def azure(g):
    """ARM child resources only. Caller supplies an existing lab model and root."""
    relations = {(e["source"], e["target"]): e for e in g["edges"]}
    for pair, kind, detail in [(CATALOG[:2], "reference", "API"),
                               (CATALOG[1:], "database", "catalogdb")]:
        edge = relations.get(pair)
        app.require(edge and (edge["kind"], edge["detail"]) == (kind, detail),
                    "catalog path changed")
    entities = ["catalog-journey", *CATALOG]
    base = "Microsoft.CloudHealth/healthmodels/"
    resources = []

    def resource(kind, name, props, dependencies):
        resources.append({"type": base + kind, "apiVersion": API,
                          "name": f"[format('{{0}}/aarm-{name}', parameters('modelName'))]",
                          "dependsOn": dependencies, "properties": props})

    for i, name in enumerate(entities):
        resource("entities", name, {"displayName": "Catalogue eShop" if not i else name,
                 "impact": "Suppressed" if not i else "Standard",
                 "canvasPosition": {"x": 320 * (i + 1), "y": 120}}, [])
    for i, child in enumerate(entities):
        parent = entities[i-1] if i else None
        deps = [f"[resourceId('{base}entities', parameters('modelName'), 'aarm-{key}')]"
                for key in (parent, child) if key]
        resource("relationships", "link-" + child, {
            "parentEntityName": "aarm-" + parent if parent else "[parameters('rootEntityName')]",
            "childEntityName": "aarm-" + child}, deps)
    return {"$schema": "https://schema.management.azure.com/schemas/2019-04-01/deploymentTemplate.json#",
            "contentVersion": "1.0.0.0",
            "parameters": {k: {"type": "string", "minLength": 3}
                           for k in ("modelName", "rootEntityName")}, "resources": resources}


def table(rows):
    buf = io.StringIO()
    csv.writer(buf, lineterminator="\n").writerows(rows)
    return buf.getvalue()


def grafana(g, risk):
    plugin = "grafana-testdata-datasource"
    ds = {"type": plugin, "uid": "${DS_TESTDATA}"}
    panels = []
    for i, title in enumerate(("Topologie déclarée • 13 composants et 25 relations",
                               "PostgreSQL • un chemin possible par consommateur")):
        selected = {pair for p in risk["possible_paths"].values() for pair in zip(p, p[1:])}
        edges = [e for e in g["edges"] if not i or (e["source"], e["target"]) in selected]
        nodes = [n for n in g["nodes"] if not i or n["id"] in risk["possible_paths"]
                 or n["id"] == risk["hypothetical_loss"]]
        frames = {
            "nodes": [["id", "title", "subtitle", "color"]] +
                     [[n["id"], n["id"], n["kind"], "#805AD5" if n["id"] in CATALOG
                       else "#6487AA"] for n in nodes],
            "edges": [["id", "source", "target", "mainstat", "detail__reference"]] +
                     [[f"rel-{k}", e["source"], e["target"], e["kind"], e["detail"]]
                      for k, e in enumerate(edges)]}
        panels.append({"id": i+1, "type": "nodeGraph", "title": title,
                       "description": "Données statiques. Violet = catalogue. Santé inconnue.",
                       "gridPos": {"x": 0, "y": i*19, "w": 24, "h": 19},
                       "datasource": ds, "options": {},
                       "targets": [{"refId": key, "datasource": ds, "scenarioId": "csv_content",
                                    "csvContent": table(rows)} for key, rows in frames.items()]})
    return {"title": "AARM • Contoso Commerce | M03.2 • simulation hors ligne",
            "id": None, "uid": None, "schemaVersion": 39, "version": 1,
            "__inputs": [{"name": "DS_TESTDATA", "type": "datasource", "label": "TestData",
                          "pluginId": plugin, "pluginName": "TestData"}],
            "refresh": "", "time": {"from": "now-1h", "to": "now"}, "panels": panels}


def outputs():
    manifest = app.expected()
    app.check(app.MANIFEST, manifest)
    g = graph(manifest, app.read(app.MODULES / app.MAP))
    risk = impact(g, "postgres")
    return {"application.graph.json": g, "impact.postgres.json": risk,
            "azure.catalog.arm.json": azure(g), "grafana.dashboard.json": grafana(g, risk)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--impact")
    args = parser.parse_args()
    files = outputs()
    for name, value in files.items():
        path = app.HERE / name
        if args.write:
            path.write_text(app.encode(value), encoding="utf-8")
        app.check(path, value)
    print(app.encode(impact(files["application.graph.json"], args.impact or "postgres")))
