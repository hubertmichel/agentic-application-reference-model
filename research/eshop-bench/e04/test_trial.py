"""Exercise the inherited Lab state, timers, audit and both permission paths."""
from contextlib import redirect_stdout
import io
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from test_compare import block

# The real transports are installed by run.sh in the integration phase.
with patch.dict(sys.modules, {"pika": SimpleNamespace(), "psycopg2": SimpleNamespace(),
                              "psycopg2.extras": SimpleNamespace(RealDictCursor=None)}):
    from trial import Trial


class RunnerTests(unittest.TestCase):
    @patch.dict(os.environ, POSTGRES_PASSWORD="mock", E02_PG_PORT="1",
                E02_MQ_PORT="2", RABBITMQ_DEFAULT_PASS="mock")
    def test_inherited_state_and_all_schedules(self):
        for item in block():
            with self.subTest(cell=(item["mode"], item["freshness"], item["policy"])), \
                    tempfile.TemporaryDirectory() as work, redirect_stdout(io.StringIO()):
                lab = Trial(Path(work))
                lab.policy = item["policy"]
                lab.stamps = item["issued_ms"]
                lab.clock = 25004
                lab.now = lambda: lab.clock
                def advance(t):
                    self.assertGreaterEqual(t, lab.now())
                    lab.clock = t
                lab.until = advance
                lab.snapshot = lambda: dict(item["at26"], ms=lab.now())
                lab.launch = lab.workers.append
                lab.alive = lambda: True
                lab.queue = lambda: SimpleNamespace(consumer_count=3+len(lab.workers))
                (lab.tmp / "latency-test").write_text(str(item["audit_sample_ms"]))
                _, plan, sent, reply, five = lab.intervene(item["mode"])
                self.assertEqual(list(lab.points), [26000, 27000])
                self.assertEqual(len(lab.audit), 2)
                for k in ("first", "reads", "first_cost", "read_cost", "action", "q5"):
                    self.assertEqual(plan[k], item["plan"][k])
                if plan["action"] == "renew":
                    self.assertEqual((sent, reply, five), (plan["decision_ms"], sent+10000, sent+12000))
                else:
                    self.assertEqual((sent, reply, five), (None, None, None))
