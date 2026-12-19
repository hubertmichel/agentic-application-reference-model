"""Generate a Grafana Azure Monitor dashboard and check UTC samples offline."""
import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).parent
APPS = json.loads((HERE / "health.apps.json").read_text())
DS = "grafana-azure-monitor-datasource"
NS = "microsoft.app/containerapps"


def classify(value, at, now):
    if (type(value) not in (int, float) or not math.isfinite(value) or value < 0
            or not at or at.utcoffset() is None or now.utcoffset() is None
            or not timedelta(0) <= now - at <= timedelta(minutes=5)):
        return "Unknown"
    return "Unhealthy" if value >= 90 else "Degraded" if value >= 80 else "Healthy"


def panel(i, app):
    source = {"type": DS, "uid": "${DS_AZURE_MONITOR}"}
    resource = {"subscription": "${SUBSCRIPTION}", "resourceGroup": "rg-aarm-m01-weu-lab01",
                "metricNamespace": NS, "resourceName": app["name"]}
    metric = {"aggregation": "Average", "metricName": "MemoryPercentage", "metricNamespace": NS,
              "resources": [resource], "timeGrain": "PT1M", "dimensionFilters": []}
    target = {"refId": "A", "queryType": "Azure Monitor", "azureMonitor": metric,
              "subscription": resource["subscription"], "datasource": source}
    defaults = {"unit": "percent", "decimals": 1, "min": 0, "max": 100,
                "noValue": "Inconnu", "color": {"mode": "thresholds"},
                "thresholds": {"mode": "absolute", "steps": [
                    {"color": "green", "value": None}, {"color": "orange", "value": 80},
                    {"color": "red", "value": 90}]}}
    return {"id": i + 1, "type": "stat", "title": app["name"], "datasource": source,
            "description": "Mémoire · moyenne sur une minute. Vérifier la fraîcheur avant toute conclusion.",
            "timeFrom": "5m", "targets": [target],
            "gridPos": {"x": (i % 3) * 8, "y": (i // 3) * 5, "w": 8, "h": 5},
            "options": {"reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
                        "colorMode": "value", "graphMode": "area", "textMode": "value"},
            "fieldConfig": {"defaults": defaults, "overrides": []}}


def dashboard():
    return {"title": "AARM · eShop · Pression mémoire sur 5 minutes", "uid": None, "id": None,
            "schemaVersion": 39, "version": 1, "time": {"from": "now-5m", "to": "now"},
            "refresh": "1m", "timepicker": {"hidden": True}, "timezone": "utc",
            "__inputs": [{"name": "DS_AZURE_MONITOR", "type": "datasource",
                          "pluginId": DS, "pluginName": "Azure Monitor", "label": "Azure Monitor"},
                         {"name": "SUBSCRIPTION", "type": "constant", "label": "ID abonnement lab01",
                          "value": "", "description": "Identifiant Azure du laboratoire"}],
            "panels": [panel(i, app) for i, app in enumerate(APPS)]}


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["--write"]:
        (HERE / "grafana.memory.json").write_text(json.dumps(dashboard(), ensure_ascii=False, indent=2) + "\n")
    else:
        samples = json.load(sys.stdin)
        now = datetime.now(timezone.utc)
        for app in APPS:
            row = samples.get(app["name"]) or {}
            try:
                at = datetime.fromisoformat(row.get("utc", "").replace("Z", "+00:00"))
            except (ValueError, AttributeError):
                at = None
            print(app["name"], classify(row.get("percent"), at, now))
