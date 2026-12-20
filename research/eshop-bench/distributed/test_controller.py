import unittest

from controller import check_second, decide


class GateTests(unittest.TestCase):
    def test_select_by_measurement(self):
        for ms in (500, 7999):
            self.assertEqual(decide(ms)[1]["action"], "abandon")
        for ms in (8000, 16002):
            self.assertEqual(decide(ms)[1]["action"], "renew")
        for bad in (0, -1, True, None, "16000"):
            with self.assertRaises(ValueError):
                decide(bad)

    def test_timely_reply_only(self):
        z, plan = decide(16001)
        self.assertTrue(plan["old_scope_blocked"])
        self.assertTrue(check_second(z, "r8", True, 37000))
        self.assertTrue(check_second(z, "r8", True, 38999))
        for args in (("r7", True, 37000), ("r8", False, 37000), ("r8", 1, 37000),
                     ("r8", True, 36999), ("r8", True, 39000)):
            self.assertFalse(check_second(z, *args))

