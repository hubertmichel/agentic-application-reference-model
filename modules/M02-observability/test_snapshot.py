import unittest
from datetime import datetime, timezone
from snapshot import metric_summary, log_count, check_window, read_signal

class SnapshotTests(unittest.TestCase):
    def payload(self, vals, agg="total"):
        return {"value":[{"name":{"value":"Requests"},"timeseries":[{"data":[{agg:v} for v in vals]}]}]}
    def test_request_total(self):
        self.assertEqual(metric_summary(self.payload([2,None,3]),"Requests","Total")["value"],5)
    def test_missing_is_not_zero(self):
        self.assertIsNone(metric_summary(self.payload([None]),"Requests","Total")["value"])
        self.assertEqual(metric_summary(self.payload([0]),"Requests","Total")["value"],0)
    def test_maximum(self):
        self.assertEqual(metric_summary(self.payload([10,7],"maximum"),"Requests","Maximum")["value"],10)
    def test_reject_ambiguous_series(self):
        p=self.payload([1]);p["value"][0]["timeseries"]*=2
        self.assertIsNone(metric_summary(p,"Requests","Total")["value"])
    def test_logs(self):
        self.assertEqual(log_count([{"rows":0}])["rows"],0)
        self.assertEqual(log_count([{"TableName":"PrimaryResult","rows":"42"}])["rows"],42)
        with self.assertRaises(ValueError):log_count([{"TableName":"Error","rows":"42"}])
        with self.assertRaises(ValueError):log_count([{"rows":1,"Log_s":"private"}])
    def test_sanitized_failure(self):
        def fail():raise RuntimeError("sensitive")
        self.assertEqual(read_signal(fail,{"rows":None}),{"status":"unavailable","rows":None})
    def test_window(self):
        now=datetime(2026,12,19,13,30,tzinfo=timezone.utc)
        check_window("2026-12-19T14:30:00Z",now)
        for end in ("2026-12-19T13:29:00Z","2026-12-19T13:34:00Z","2026-12-19T16:30:00Z"):
            with self.assertRaises(ValueError):check_window(end,now)
if __name__=="__main__":unittest.main()
