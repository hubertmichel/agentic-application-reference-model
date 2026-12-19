"""M03.5. Anonymous catalogue checks. No target, cookies or bodies in output."""
import json
import os
import re
import time
from datetime import datetime, timezone
from urllib.parse import urlsplit

EXPECTED = "Solstix Adventurer GPS Watch $199.99"


def summarize(starts, rows):
    ids = [r["id"] for r in rows]
    n = len(starts)
    if not n or len(set(starts)) != n or sorted(ids) != sorted(starts):
        return dict(n=n, success=None, fast=None, state="Unknown")
    ok = [r for r in rows if r["match"] and r["http"] == 200 and 0 <= r["ms"] < 10000]
    fast = sum(r["ms"] <= 2000 for r in ok)
    state = "Healthy" if fast == n else "Degraded" if ok else "Unhealthy"
    return dict(n=n, success=len(ok), fast=fast, state=state)


def expired(ms, deadline, inclusive):
    return ms > deadline if inclusive else ms >= deadline


def observe(page, url, key, deadline=10000, inclusive=False):
    from playwright.sync_api import Error, TimeoutError
    row = dict(id=key, http=None, match=False)
    start = time.monotonic_ns()

    def remaining():
        return max(1, deadline - (time.monotonic_ns() - start) // 1000000)

    try:
        response = page.goto(url, wait_until="commit", timeout=remaining())
        row["http"] = response.status if response else None
        if row["http"] != 200:
            row["result"] = "http_error"
        elif urlsplit(page.url).netloc != urlsplit(url).netloc:
            row["result"] = "redirect"
        else:
            card = page.get_by_role("link", name=re.compile(re.escape(EXPECTED) + "$", re.I))
            card.wait_for(state="visible", timeout=remaining())
            label = " ".join(card.inner_text(timeout=remaining()).split())
            href = card.get_attribute("href", timeout=remaining()) or ""
            row["match"] = (label.casefold() == EXPECTED.casefold()
                            and href in ("/item/99", "item/99", url.rstrip("/") + "/item/99"))
            row["result"] = "ok" if row["match"] else "mismatch"
    except TimeoutError:
        row["result"] = "timeout"
    except Error:
        row["result"] = "browser_error"
    row["ms"] = (time.monotonic_ns() - start + 999999) // 1000000
    if expired(row["ms"],deadline,inclusive):
        row.update(match=False, result="timeout")
    return row


def main():
    from playwright.sync_api import sync_playwright
    url = os.environ.get("ESHOP_URL", "")
    if not re.fullmatch(r"https://webapp\.[a-z0-9-]+\.westeurope\.azurecontainerapps\.io/?", url):
        raise SystemExit("Set ESHOP_URL to the West Europe lab webapp HTTPS origin")
    batches = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        for key in range(1, 6):
            with browser.new_context(locale="en-US", service_workers="block") as ctx:
                page = ctx.new_page()
                now = datetime.now(timezone.utc).isoformat()
                starts, rows = batches.setdefault(now[:13], ([], []))
                starts.append(key)
                print(json.dumps(dict(start=now, id=key)), flush=True)
                row = observe(page, url, key)
                rows.append(row)
                print(json.dumps(row), flush=True)
        browser.close()
    for hour, (starts, rows) in batches.items():
        print(json.dumps(dict(hourUTC=hour, **summarize(starts, rows))))


if __name__ == "__main__":
    main()
