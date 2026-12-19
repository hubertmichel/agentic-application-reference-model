"""Generate fictional data offline. No network or order submission."""
import json
from datetime import datetime, timedelta, timezone
from slo import POLICY

END = '2026-12-19T00:00:00Z'


def sample():
    start = datetime(2026, 11, 21, tzinfo=timezone.utc)
    rows = []
    for i in range(10000):
        rows.append(dict(journey='payment', attempt=f'demo-{i}',
                         started=(start+timedelta(seconds=i*240)).isoformat(),
                         outcome='timeout' if i<8 else 'success',
                         ms=180000 if i<8 else 150000 if i<80 else 90000))
    return dict(version=POLICY['version'], asOf='2026-12-19T00:03:00Z',
                expected={'payment':10000}, starts=rows)


if __name__ == '__main__':
    print(json.dumps(sample()))
