"""Small fixture checks: tests of evidence logic, not evidence of eShop runtime."""
import importlib.util
from pathlib import Path
from copy import deepcopy
spec = importlib.util.spec_from_file_location("summary", Path(__file__).with_name("summarize-playwright.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
report = {
    "stats": {"expected": len(mod.REQUIRED), "unexpected": 0, "flaky": 0, "skipped": 0},
    "errors": [],
    "suites": [{"specs": [{"title": t, "tests": [{"status": "expected", "results": [{"status": "passed"}]}]} for t in mod.REQUIRED]}],
}
assert mod.summarize(report)["gate_passed"]
bad = deepcopy(report); bad["stats"]["flaky"] = 1
assert not mod.summarize(bad)["gate_passed"]
bad = deepcopy(report); bad["suites"][0]["specs"].pop()
assert not mod.summarize(bad)["gate_passed"]
bad = deepcopy(report); bad["suites"][0]["specs"][0]["tests"][0]["results"][-1]["status"] = "skipped"
assert not mod.summarize(bad)["gate_passed"]
assert not mod.summarize({})["gate_passed"]
print("5 evidence logic checks passed (synthetic fixtures)")
