"""Read-only, bounded M02 evidence from the dedicated M01 lab."""
from datetime import datetime, timezone, timedelta
from pathlib import Path
import json
import math
import os
import re
import subprocess
import sys

RG = "rg-aarm-m01-weu-lab01"
ENV = "cae-aarm-m01-weu-lab01"
WORKSPACE = "log-aarm-m01-weu-lab01"
APPS = frozenset("redis eventbus postgres identity-api basket-api catalog-api ordering-api order-processor payment-processor webhooks-api mobile-bff webhooksclient webapp".split())
NOW = lambda: datetime.now(timezone.utc)

def fmt(value):
    return value.strftime("%Y-%m-%dT%H:%M:%SZ")

def check_window(expiry, now=None):
    now = now or NOW()
    end = datetime.strptime(expiry, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    if not timedelta(minutes=10) <= end - now <= timedelta(hours=2):
        raise ValueError("outside approved collection window")
    return end

def az(*args):
    # No raw Azure payload or exception text is emitted to public logs.
    proc = subprocess.run(["az", *args, "--only-show-errors", "-o", "json"],
                          capture_output=True, timeout=60, check=False)
    if proc.returncode:
        raise RuntimeError("Azure read failed")
    return json.loads(proc.stdout)

def numeric(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0

def metric_summary(payload, expected, aggregation):
    rows = payload["value"]
    if len(rows) != 1 or rows[0]["name"]["value"] != expected:
        raise ValueError("unexpected metric")
    series = rows[0]["timeseries"]
    # No dimension split is requested. Refuse ambiguous multiple series.
    if len(series) != 1:
        return {"status": "unavailable", "points": 0, "value": None}
    vals = [p.get(aggregation.lower()) for p in series[0]["data"] if p.get(aggregation.lower()) is not None]
    if not vals or not all(numeric(v) for v in vals):
        return {"status": "unavailable", "points": 0, "value": None}
    # Requests = sum of interval totals. CPU/memory = max of interval maxima.
    value = sum(vals) if aggregation == "Total" else max(vals)
    return {"status": "observed", "points": len(vals), "value": round(value, 3)}

def log_count(payload):
    if not isinstance(payload, list) or len(payload) != 1 or not isinstance(payload[0], dict) or set(payload[0]) not in ({"rows"}, {"rows", "TableName"}):
        raise ValueError("unexpected aggregate result")
    if payload[0].get("TableName", "PrimaryResult") != "PrimaryResult":
        raise ValueError("unexpected result table")
    value = payload[0]["rows"]
    if isinstance(value, str) and re.fullmatch(r"[0-9]{1,18}", value):
        value = int(value)
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError("invalid log count")
    return {"status": "observed", "rows": value}

def read_signal(fn, empty):
    try:
        return fn()
    except (ValueError, KeyError, TypeError, RuntimeError, subprocess.TimeoutExpired):
        return {"status": "unavailable", **empty}

def collect():
    sub = os.environ["AZURE_SUBSCRIPTION_ID"]
    expiry = os.environ["M02_EXPIRY_UTC"]
    check_window(expiry)
    if os.environ["AARM_RESOURCE_GROUP"] != RG or not sub.endswith("ebf0"):
        raise ValueError("unexpected scope")
    if az("account", "show", "--query", "id") != sub:
        raise ValueError("unexpected subscription")
    if az("group", "show", "--subscription", sub, "--name", RG, "--query", "location") != "westeurope":
        raise ValueError("unexpected region")
    resources = az("resource", "list", "--subscription", sub, "-g", RG,
                   "--query", "[].{name:name,type:type,location:location}")
    apps = {r["name"] for r in resources if r["type"].lower() == "microsoft.app/containerapps"}
    required = {(ENV, "microsoft.app/managedenvironments"), (WORKSPACE, "microsoft.operationalinsights/workspaces")}
    found = {(r["name"], r["type"].lower()) for r in resources if r["location"] == "westeurope"}
    if apps != APPS or not required.issubset(found):
        raise ValueError("unexpected lab inventory")
    prefix = f"/subscriptions/{sub}/resourceGroups/{RG}/providers"
    env_id = f"{prefix}/Microsoft.App/managedEnvironments/{ENV}"
    destination = az("resource", "show", "--ids", env_id, "--query", "properties.appLogsConfiguration.destination")
    if destination != "log-analytics":
        raise ValueError("unexpected log destination")
    ws_id = f"{prefix}/Microsoft.OperationalInsights/workspaces/{WORKSPACE}"
    customer_id = az("resource", "show", "--ids", ws_id, "--query", "properties.customerId")
    linked_id = az("resource", "show", "--ids", env_id, "--query", "properties.appLogsConfiguration.logAnalyticsConfiguration.customerId")
    if not isinstance(customer_id, str) or not re.fullmatch(r"[0-9a-fA-F-]{36}", customer_id) or linked_id != customer_id:
        raise ValueError("unexpected workspace link")
    now = NOW()
    start, end = fmt(now-timedelta(hours=1)), fmt(now)
    out = {"schema": "aarm.m02.snapshot.v1", "region": "westeurope", "window_utc": {"start": start, "end": end}, "app_count": len(apps),
           "metrics": {}, "logs": {}, "traces": "not_measured"}
    web_id = f"{prefix}/Microsoft.App/containerApps/webapp"
    for metric, agg, unit in [("Requests", "Total", "Count"), ("UsageNanoCores", "Maximum", "Nanocores"), ("WorkingSetBytes", "Maximum", "Bytes")]:
        check_window(expiry)
        out["metrics"][metric] = {"unit": unit, "aggregation": agg, **read_signal(
            lambda: metric_summary(az("monitor", "metrics", "list", "--resource", web_id, "--metrics", metric,
                                      "--aggregation", agg, "--interval", "5m", "--start-time", start, "--end-time", end), metric, agg),
            {"points": 0, "value": None})}
    names = ",".join(f'"{name}"' for name in sorted(APPS))
    for table in ("ContainerAppConsoleLogs_CL", "ContainerAppSystemLogs_CL"):
        check_window(expiry)
        query = (f'{table} | where TimeGenerated between (datetime({start}) .. datetime({end})) '
                 f'| where ContainerAppName_s in ({names}) | summarize rows=count()')
        out["logs"][table] = read_signal(lambda: log_count(az("monitor", "log-analytics", "query",
                            "--workspace", customer_id, "--analytics-query", query, "--timespan", "PT1H")), {"rows": None})
    out["platform_baseline_passed"] = (all(x["status"] == "observed" for x in out["metrics"].values())
        and out["metrics"]["Requests"]["value"] > 0
        and all(x["status"] == "observed" for x in out["logs"].values())
        and out["logs"]["ContainerAppConsoleLogs_CL"]["rows"] > 0)
    return out

if __name__ == "__main__":
    try:
        result = collect()
    except (ValueError, KeyError, TypeError, RuntimeError, subprocess.TimeoutExpired):
        # Only a fixed message; scope IDs, CLI output, and raw telemetry remain private.
        print("Collection stopped: scope, window, or Azure read verification failed.")
        sys.exit(1)
    target = Path(sys.argv[1])
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    sys.exit(0 if result["platform_baseline_passed"] else 1)
