#!/usr/bin/env python3
"""Read public Azure Retail Prices API. No auth, no resource changes."""
import datetime
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ENDPOINT = "https://prices.azure.com/api/retail/prices"
SERVICES = ("Azure Container Apps", "Container Registry", "Azure Container Registry", "Log Analytics", "Azure Monitor")
FIELDS = ("serviceName","productName","skuName","meterName","unitOfMeasure","retailPrice",
          "currencyCode","tierMinimumUnits","armRegionName","effectiveStartDate","meterId")

def query(service):
    filt = f"armRegionName eq 'westeurope' and serviceName eq '{service}' and priceType eq 'Consumption'"
    url = ENDPOINT+"?"+urllib.parse.urlencode({"currencyCode":"'EUR'","$filter":filt})
    for _ in range(10):
        p = urllib.parse.urlsplit(url)
        if p.scheme != "https" or p.hostname != "prices.azure.com":
            raise ValueError("Unexpected pagination endpoint")
        with urllib.request.urlopen(url,timeout=30) as resp:
            page=json.load(resp)
        for row in page.get("Items",[]):
            if row.get("currencyCode")=="EUR" and row.get("armRegionName")=="westeurope" and row.get("type")=="Consumption":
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

if __name__=="__main__":
    rows=[]
    for service in SERVICES:
        rows.extend(r for r in query(service) if relevant(r))
    unique={json.dumps(r,sort_keys=True):r for r in rows}
    data={"source":ENDPOINT,"retrieved_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
          "status":"retail rates only, no tenant discount or actual cost",
          "rows":list(unique.values())}
    Path(sys.argv[1]).write_text(json.dumps(data,indent=2)+"\n")
    if not unique: raise SystemExit("No applicable public meters returned")
    print(f"Retrieved {len(unique)} relevant retail meter rows. Not a complete cost estimate.")
