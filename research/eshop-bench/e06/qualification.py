"""Replay a fixed E06 block without trusting the declared telemetry outcomes."""
from functools import partial
from e05.qualification import deviations as audit_trial
from e06 import decision

deviations = partial(audit_trial, adapter=decision)
