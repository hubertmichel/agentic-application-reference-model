#!/usr/bin/env python3
"""Read public Azure Retail Prices API. No auth, no resource changes."""
import datetime
import math
import json
import sys
import urllib.parse
import urllib.request
import urllib.error
import email.utils
import time
from pathlib import Path

ENDPOINT = "https://prices.azure.com/api/retail/prices"
SERVICES = ("Azure Container Apps", "Container Registry", "Azure Container Registry", "Log Analytics", "Azure Monitor")
FIELDS = ("serviceName","productName","skuName","meterName","unitOfMeasure","retailPrice",
          "currencyCode","tierMinimumUnits","armRegionName","effectiveStartDate","meterId")

def fetch_page(url):
    """Retry transient failures only; respect bounded Retry-After, never use stale data."""
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=30) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as error:
            if error.code not in (429, 500, 502, 503, 504) or attempt == 2:
                raise
            delay = 2 ** (attempt + 1)
            retry_after = error.headers.get("Retry-After") if error.headers else None
            if retry_after:
                try:
                    wait = float(retry_after)
                except ValueError:
                    try:
                        when = email.utils.parsedate_to_datetime(retry_after)
                        wait = (when - datetime.datetime.now(datetime.timezone.utc)).total_seconds()
                    except (ValueError, TypeError, OverflowError, AttributeError):
                        raise error
                if not math.isfinite(wait) or wait > 60:
                    raise error
                delay = max(delay, wait)
            error.close()
            time.sleep(delay)
        except (urllib.error.URLError, TimeoutError):
            if attempt == 2:
                raise
            time.sleep(2 ** (attempt + 1))

def query(service, currency="EUR"):
    if currency not in ("EUR", "USD"):
        raise ValueError("Unsupported currency")
    filt = f"armRegionName eq 'westeurope' and serviceName eq '{service}' and priceType eq 'Consumption'"
    url = ENDPOINT+"?"+urllib.parse.urlencode({"currencyCode":f"'{currency}'","$filter":filt})
    for _ in range(10):
        p = urllib.parse.urlsplit(url)
        if p.scheme != "https" or p.hostname != "prices.azure.com":
            raise ValueError("Unexpected pagination endpoint")
        page=fetch_page(url)
        for row in page.get("Items",[]):
            if row.get("currencyCode")==currency and row.get("armRegionName")=="westeurope" and row.get("type")=="Consumption":
                yield {k:row.get(k) for k in FIELDS}
        url=page.get("NextPageLink")
        if not url:
            return
    raise ValueError("Incomplete pagination")

def relevant(row):
    name=" ".join(str(row.get(k) or "").lower() for k in ("meterName","skuName","productName"))
    service=row["serviceName"]
    if service=="Azure Container Apps":
        return any(x in name for x in ("vcpu","memory","gib","request"))
    if "Registry" in service:
        return "basic" in name
    return any(x in name for x in ("data ingestion","pay-as-you-go","pay as you go","data retention"))

def active_rates(rows, currency):
    """Select exact Consumption active meters; never interpret zero as free."""
    result = {}
    for meter, unit in (
        ("Standard vCPU Active Usage", "1 Second"),
        ("Standard Memory Active Usage", "1 GiB Second"),
    ):
        matches = [
            r["retailPrice"] for r in rows
            if r.get("currencyCode") == currency
            and r.get("armRegionName") == "westeurope"
            and r.get("serviceName") == "Azure Container Apps"
            and r.get("productName") == "Azure Container Apps"
            and r.get("skuName") == "Standard"
            and r.get("meterName") == meter
            and r.get("unitOfMeasure") == unit
            and r.get("tierMinimumUnits") == 0
            and isinstance(r.get("retailPrice"), (int, float))
            and not isinstance(r.get("retailPrice"), bool)
            and math.isfinite(r["retailPrice"])
            and r["retailPrice"] > 0
        ]
        if not matches:
            return None
        # If both old and new positive rates are returned, choose the highest.
        result[meter] = max(matches)
    return result

if __name__=="__main__":
    rows=[]
    for service in SERVICES:
        rows.extend(r for r in query(service) if relevant(r))
    # Small per-second EUR meter values can appear as 0.0. Request the USD
    # meters independently; never assume a zero meter means free compute.
    if active_rates(rows, "EUR") is None:
        rows.extend(r for r in query("Azure Container Apps", "USD") if relevant(r))
    unique={json.dumps(r,sort_keys=True):r for r in rows}
    candidates=list(unique.values())
    currency="EUR" if active_rates(candidates, "EUR") else "USD"
    rates=active_rates(candidates, currency)
    data={"source":ENDPOINT,"retrieved_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
          "status":"retail rates only, no tenant discount or actual cost",
          "active_compute_currency":currency if rates else None,
          "active_compute_rates":rates,
          "rows":candidates}
    Path(sys.argv[1]).write_text(json.dumps(data,indent=2)+"\n")
    if not rates:
        raise SystemExit("No positive unambiguous active compute rates returned; cost gate remains blocked.")
    print(f"Retrieved {len(unique)} relevant retail meter rows. Not a complete cost estimate.")
    print(f"West Europe active compute ({currency}): vCPU-second {rates['Standard vCPU Active Usage']:.9f}; GiB-second {rates['Standard Memory Active Usage']:.9f}")
    print("2h one-revision compute only, no grants: "
          f"{54000*rates['Standard vCPU Active Usage'] + 108000*rates['Standard Memory Active Usage']:.4f} {currency}")
