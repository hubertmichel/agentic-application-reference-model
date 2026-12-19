"""Public list prices, not a subscription quote or an activation gate."""
import json
from urllib.parse import urlencode, urlsplit
from urllib.request import urlopen


def rates():
    for clause in ("serviceName eq 'Azure Monitor'", "contains(meterName, 'Health Model')",
                   "contains(productName, 'Health Model')"):
        query = "(armRegionName eq 'westeurope' or armRegionName eq 'global' or armRegionName eq '') and " + clause
        url = "https://prices.azure.com/api/retail/prices?" + urlencode({"currencyCode": "'EUR'", "$filter": query})
        for _ in range(10):
            if urlsplit(url).hostname != "prices.azure.com" or urlsplit(url).scheme != "https":
                raise ValueError("unexpected page")
            with urlopen(url, timeout=30) as res:
                page = json.load(res)
            print(clause, len(page["Items"]))
            for row in page["Items"]:
                name = " ".join(row[k] or "" for k in ("productName", "skuName", "meterName"))
                if any(word in name.lower() for word in ("health", "signal", "model")):
                    yield {k: row[k] for k in ("armRegionName", "productName", "skuName", "meterName",
                           "unitOfMeasure", "currencyCode", "retailPrice", "tierMinimumUnits",
                           "type", "effectiveStartDate", "meterId")}
            url = page.get("NextPageLink")
            if not url:
                break
        else:
            raise ValueError("pagination incomplete")


if __name__ == "__main__":
    rows = sorted({json.dumps(r, sort_keys=True) for r in rates()})
    for item in rows:
        print(item)
    if not rows:
        print("No matching meters. Do not infer free usage.")
