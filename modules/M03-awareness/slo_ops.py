"""Reconcile append-only start and outcome journals. Export aggregate rows only."""
import argparse
import json
import os
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from slo import POLICY, evaluate, utc, TARGET


class Journal:
    def __init__(self, path):
        self.path = Path(path)
        self.path.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.active = None

    def write(self, name, data):
        with (self.path/name).open('a', encoding='utf8') as file:
            file.write(json.dumps(data)+'\n')
            file.flush()
            os.fsync(file.fileno())

    def start(self, journey):
        if journey not in POLICY['journeys'] or self.active:
            raise ValueError('invalid or overlapping stage')
        token = uuid.uuid4().hex
        self.write('starts.ndjson', dict(version=POLICY['version'], journey=journey,
                   attempt=token, started=datetime.now(timezone.utc).isoformat()))
        self.active = token

    def finish(self, outcome, ms):
        if not self.active:
            raise ValueError('missing start')
        self.write('outcomes.ndjson', dict(attempt=self.active, outcome=outcome, ms=ms))
        self.active = None


def reconcile(path, end, now):
    def read(name):
        p = Path(path)/name
        if not p.exists() and name == 'outcomes.ndjson':
            return []
        return [json.loads(line) for line in p.read_text().splitlines()]
    rows = {}
    counts = dict.fromkeys(POLICY['journeys'],0)
    for r in read('starts.ndjson'):
        if set(r) != {'version','attempt','journey','started'} or r.pop('version') != POLICY['version']:
            raise ValueError('wrong schema or version')
        if r['attempt'] in rows:
            raise ValueError('duplicate start')
        rows[r['attempt']] = dict(r,outcome='unknown',ms=None)
        if end-timedelta(days=POLICY['windowDays']) <= utc(r['started']) < end:
            counts[r['journey']] += 1
    seen = set()
    for r in read('outcomes.ndjson'):
        if set(r) != {'attempt','outcome','ms'} or r['attempt'] in seen or r['attempt'] not in rows:
            raise ValueError('orphan or duplicate outcome')
        seen.add(r['attempt'])
        rows[r['attempt']].update(r)
    return dict(version=POLICY['version'], asOf=now.isoformat(),
                starts=list(rows.values()), expected=counts)


def snapshots(ledger, end):
    report = evaluate(ledger,end)
    close = utc(end)
    result = []
    for key, summary in report.items():
        spec = POLICY['journeys'][key]
        profile = POLICY['profiles'][spec['priority']]
        events = [r for r in ledger['starts'] if r['journey']==key
                  and close-timedelta(days=1)<=utc(r['started'])<close]
        row = dict(TimeGenerated=ledger['asOf'], WindowEnd=close.isoformat(),
                   Policy=POLICY['version'], Journey=key, Starts=summary['starts'],
                   UnknownCount=summary['unknown'], ActiveDays=summary['days'],
                   Starts24h=len(events))
        scores = []
        for metric, field in [('completion','deadlineMs'),('timely','timelyMs')]:
            prefix = metric.capitalize()
            bps = profile[TARGET[metric]]
            row[prefix+'Target'] = bps/100
            row[prefix+'Bad'] = summary[metric+'KnownBad']
            values = summary[metric]
            if values is None:
                continue
            row.update({prefix+name:values[k] for name,k in
                        [('Sli','sliPct'),('Bad','bad'),('Allowed','allowed'),
                         ('Remaining','remaining'),('Spent','consumedPct')]})
            if events:
                bad = sum(r['outcome']!='success' or r['ms']>spec[field] for r in events)
                row[prefix+'Burn24h'] = bad*10000/(len(events)*(10000-bps))
            scores.append(2 if not values['met'] else int(values['consumedPct']>=80))
        # Never turn insufficient coverage green. Preserve known breaches.
        if len(scores)==2 or any(scores):
            row['Score'] = max(scores)
        result.append(row)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('journal',type=Path)
    parser.add_argument('--end',required=True)
    args = parser.parse_args()
    data = reconcile(args.journal,utc(args.end),datetime.now(timezone.utc))
    print(json.dumps(snapshots(data,args.end),indent=2))
