"""M03.2b. Only run against the disposable localhost instance in CI."""
import base64
import csv
import io
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

BASE = "http://127.0.0.1:3300/api"
UID = "aarm-testdata"


def call(path, payload=None):
    key = "admin:" + os.environ["GF_SECURITY_ADMIN_PASSWORD"]
    headers = {"Content-Type": "application/json",
               "Authorization": "Basic " + base64.b64encode(key.encode()).decode()}
    body = None if payload is None else json.dumps(payload).encode()
    with urlopen(Request(BASE + path, data=body, headers=headers), timeout=30) as response:
        return json.load(response)


def verify():
    call("/datasources", {"name": "AARM TestData", "type": "grafana-testdata-datasource",
                          "uid": UID, "access": "proxy"})
    source = Path(__file__).with_name("grafana.dashboard.json").read_text(encoding="utf-8")
    dashboard = json.loads(source.replace("${DS_TESTDATA}", UID))
    dashboard.pop("__inputs")
    result = call("/dashboards/db", {"dashboard": dashboard, "overwrite": False})
    saved = call("/dashboards/uid/" + result["uid"])["dashboard"]
    if len(saved["panels"]) != 2:
        raise ValueError("two panels required")
    print("### M03.2b — Grafana " + call("/health")["version"])
    for panel, expected in zip(saved["panels"], [(13, 25), (10, 9)]):
        if panel["type"] != "nodeGraph":
            raise ValueError("unexpected panel")
        queries = panel["targets"]
        data = call("/ds/query", {"queries": queries, "from": "1700000000000",
                                  "to": "1700003600000"})["results"]
        counts = {}
        for query in queries:
            ref = query["refId"]
            frame, = data[ref]["frames"]
            names = [f["name"] for f in frame["schema"]["fields"]]
            rows = list(csv.DictReader(io.StringIO(query["csvContent"])))
            actual = [dict(zip(names, row)) for row in zip(*frame["data"]["values"])]
            if actual != rows:
                raise ValueError("CSV mismatch: " + ref)
            counts[ref] = len(actual)
        if (counts["nodes"], counts["edges"]) != expected:
            raise ValueError("wrong topology")
        print(f"- Panel {panel['id']} imported and queried: {expected[0]} nodes, {expected[1]} edges")


if __name__ == "__main__":
    verify()
