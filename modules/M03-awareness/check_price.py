"""Reproduce the dated retail estimate without relying on API uptime."""
import json
from decimal import Decimal
from pathlib import Path

here = Path(__file__).parent
price = json.loads((here / "health.price.2026-12-19.json").read_text(), parse_float=Decimal)
apps = json.loads((here / "health.apps.json").read_text())
if (price["meterName"], price["unitOfMeasure"], price["currencyCode"], price["armRegionName"],
    price["type"], price["tierMinimumUnits"]) != (
        "Health Metric Monitored", "1/Month", "EUR", "westeurope", "Consumption", 0):
    raise ValueError("unexpected retail meter")
cost = len(apps) * price["retailPrice"]
if cost != Decimal("3.5555"):
    raise ValueError("review the published M03.3 estimate")
print(f"2026-12-19 retail snapshot: {len(apps)} signals, EUR {cost:.2f}/month. Recheck live rates before activation.")
