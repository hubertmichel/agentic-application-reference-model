"""E06 uses the same clocks, observations, authorization gates and lab as E05."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from e05.trial import Trial as BaseTrial, main, retain_partial
from e06 import decision


class Trial(BaseTrial):
    adapter = decision


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4], sys.argv[5],
         trial_class=Trial)
