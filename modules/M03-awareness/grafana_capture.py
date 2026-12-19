"""M03.2d • render the checked-in dashboard in disposable Grafana only."""
import csv
import io
import os
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright
from grafana_smoke import call

ORIGIN = "http://127.0.0.1:3300"


def capture():
    output = Path("captures")
    output.mkdir(exist_ok=True)
    dashboard, = call("/search?type=dash-db")
    saved = call("/dashboards/uid/" + dashboard["uid"])["dashboard"]
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("google-chrome"))
        context = browser.new_context(locale="fr-FR")
        response = context.request.post(ORIGIN + "/login", data={
            "user": "admin", "password": os.environ["GF_SECURITY_ADMIN_PASSWORD"]})
        if not response.ok:
            raise RuntimeError(f"Local login failed ({response.status})")
        for panel in saved["panels"]:
            page = context.new_page()
            page.set_viewport_size({"width": 1200, "height": 1500 if panel["id"] == 1 else 1180})
            page.goto(f"{ORIGIN}/d/{saved['uid']}/aarm?viewPanel={panel['id']}&theme=light&kiosk")
            nodes, = (q for q in panel["targets"] if q["refId"] == "nodes")
            labels = [r["title"] for r in csv.DictReader(io.StringIO(nodes["csvContent"]))]
            try:
                for name in labels:
                    page.get_by_text(name, exact=True).first.wait_for(state="visible", timeout=25000)
                page.evaluate("document.fonts.ready")
                page.wait_for_timeout(1800)  # let the force-directed layout settle
                for name in labels:
                    box = page.get_by_text(name, exact=True).first.bounding_box()
                    if not box or not (50 < box["x"] < page.viewport_size["width"] - box["width"] - 50
                                       and 190 < box["y"] < page.viewport_size["height"] - 50):
                        raise RuntimeError(f"Check panel framing for {name}: {box}")
                page.screenshot(path=output / f"grafana-{panel['id']}.png", animations="disabled")
                print(f"Panel {panel['id']}: {len(labels)} visible component names")
            except Exception:
                print(page.locator("body").inner_text()[:750])
                raise
            finally:
                page.close()
        browser.close()


if __name__ == "__main__":
    capture()
