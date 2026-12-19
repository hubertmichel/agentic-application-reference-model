"""One aggregate per five isolated, read-only catalogue navigations."""
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from urllib.request import HTTPRedirectHandler, build_opener, Request

from catalog_probe import summarize


def aggregate(rows, utc):
    stats = summarize(list(range(1, 6)), rows)
    if stats["state"] == "Unknown":
        raise ValueError("incomplete or duplicated batch")
    return dict(TimeGenerated=utc, Started=5, Succeeded=stats["success"],
                Fast=stats["fast"], Http200=sum(r["http"] == 200 for r in rows),
                SlowestMs=max(r["ms"] for r in rows))


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def publish(record):
    base = os.environ["DCR_ENDPOINT"].rstrip("/")
    rule = os.environ["DCR_ID"]
    if not re.fullmatch(r"https://dcr-aarm-catalog-lab01-[a-z0-9]+-westeurope\.logs\.z[0-9]+\.ingest\.monitor\.azure\.com", base):
        raise ValueError("unexpected ingestion endpoint")
    if not re.fullmatch(r"dcr-[a-f0-9]{32}", rule):
        raise ValueError("unexpected immutable id")
    url = f"{base}/dataCollectionRules/{rule}/streams/Custom-AarmCatalog_CL?api-version=2023-01-01"
    token = subprocess.check_output(["az", "account", "get-access-token", "--resource",
                                     "https://monitor.azure.com", "--query", "accessToken",
                                     "-o", "tsv"], text=True).strip()
    req = Request(url, json.dumps([record]).encode(),
                  {"Authorization": "Bearer " + token, "Content-Type": "application/json"})
    with build_opener(NoRedirect).open(req, timeout=30) as reply:
        if reply.status != 204:
            raise RuntimeError("unexpected ingestion status")


def pilot(send):
    first = time.monotonic()
    for i in range(3):
        time.sleep(max(0, first + i * 300 - time.monotonic()))
        result = subprocess.run([sys.executable, "catalog_probe.py"], capture_output=True,
                                text=True, timeout=120, check=True)
        lines = [json.loads(line) for line in result.stdout.splitlines()]
        if sorted(r["id"] for r in lines if "start" in r) != list(range(1, 6)):
            raise ValueError("start register mismatch")
        rows = [r for r in lines if "http" in r]
        record = aggregate(rows, datetime.now(timezone.utc).isoformat())
        print(json.dumps(record), flush=True)
        if send:
            publish(record)


if __name__ == "__main__":
    if sys.argv[1:] not in (["--publish"], ["--dry-run"]):
        raise SystemExit("use --publish or --dry-run")
    pilot(sys.argv[1] == "--publish")
