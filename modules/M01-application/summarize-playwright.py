#!/usr/bin/env python3
"""Publish only aggregate, non-secret test evidence; fail closed on missing coverage."""
import json
import sys
from pathlib import Path

REQUIRED = {
    "browse catalog pages and view product details",
    "Login",
    "add, update, and remove an item from the cart",
    "place an order through checkout",
}

def summarize(report):
    titles = {}
    def visit(suite):
        for spec in suite.get("specs", []):
            tests = spec.get("tests", [])
            # Playwright test status: expected, unexpected, flaky, skipped.
            final_pass = bool(tests) and all(
                t.get("status") == "expected" and bool(t.get("results"))
                and t["results"][-1].get("status") == "passed" for t in tests
            )
            title = spec.get("title", "")
            if title in REQUIRED:
                titles[title] = titles.get(title, True) and final_pass
        for child in suite.get("suites", []):
            visit(child)
    for suite in report.get("suites", []):
        visit(suite)
    stats = {k: report.get("stats", {}).get(k) for k in ("expected", "unexpected", "flaky", "skipped")}
    gate = (
        isinstance(stats["expected"], int) and stats["expected"] >= len(REQUIRED)
        and all(stats[k] == 0 for k in ("unexpected", "flaky", "skipped"))
        and all(titles.get(title, False) for title in REQUIRED)
        and not report.get("errors")
    )
    return {"stats": stats, "required_journeys": {title: titles.get(title, False) for title in sorted(REQUIRED)}, "gate_passed": gate}

if __name__ == "__main__":
    try:
        result = summarize(json.loads(Path(sys.argv[1]).read_text()))
    except (OSError, ValueError, IndexError, TypeError):
        result = {"gate_passed": False, "reason": "missing_or_invalid_report"}
    out = Path(sys.argv[2])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    sys.exit(0 if result["gate_passed"] else 1)
