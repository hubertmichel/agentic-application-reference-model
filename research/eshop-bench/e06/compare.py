"""Evaluate the E06 handler-time experiment using the shared E05 checks."""
from functools import partial
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from e05 import compare as common
from e05.compare import MODES, POLICIES, TELEMETRY, PAIRS
from e06 import decision

METRICS = ("q2_requested", *common.SHARED_METRICS)
measure = partial(common.measure, adapter=decision)
difference = partial(common.difference, adapter=decision)
compare = partial(common.compare, adapter=decision)
from_files = partial(common.from_files, adapter=decision)


if __name__ == "__main__":
    print(json.dumps(from_files(sys.argv[1:]), sort_keys=True, indent=2))
