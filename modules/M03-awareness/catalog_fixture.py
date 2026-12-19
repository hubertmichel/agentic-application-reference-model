"""Offline smoke test. All requests are intercepted in a disposable browser."""
from playwright.sync_api import sync_playwright
from catalog_probe import observe

URL = "https://shop.invalid/"
CARD = '<a href="/item/99"><img alt="Adventurer GPS Watch">SOLSTIX Adventurer GPS Watch $199.99</a>'
CASES = [(200, CARD, "ok"), (503, CARD, "http_error"),
         (200, CARD.replace("99.99", "99.98"), "timeout"),
         (200, CARD.replace("/99", "/98"), "mismatch"),
         (200, "<div>Empty</div>", "timeout")]

if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        for key, (status, html, expected) in enumerate(CASES):
            with browser.new_context(service_workers="block") as ctx:
                ctx.route("**/*", lambda route: route.fulfill(status=status, body=html, content_type="text/html"))
                r = observe(ctx.new_page(), URL, key, deadline=1500)
                print(r)
                if r["http"] != status or r["result"] != expected:
                    raise RuntimeError(expected)
        browser.close()
