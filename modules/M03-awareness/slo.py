"""Offline evaluation only. Never infer missing outcomes from a successful batch."""
import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

D = Path(__file__).parent
POLICY = json.loads((D/'slo.policy.json').read_text())
TARGET = {'completion': 'completionBps', 'timely': 'timelyBps'}


def budget(n, good, bps):
    if not (all(type(x) is int for x in (n, good, bps)) and
            0 <= good <= n and 0 < bps < 10000):
        raise ValueError('invalid population, count or target')
    if not n:
        return None
    loss = n-good
    units = n*(10000-bps)
    return dict(sliPct=100*good/n, targetPct=bps/100, bad=loss,
                allowed=units//10000, remaining=units//10000-loss,
                consumedPct=loss*1_000_000/units, met=loss*10000<=units)


def utc(value):
    dt = datetime.fromisoformat(value.replace('Z','+00:00'))
    if dt.tzinfo is None:
        raise ValueError('UTC offset required')
    return dt.astimezone(timezone.utc)


def evaluate(ledger, end):
    """The independent start ledger must include missing and aborted attempts.
    end is the exclusive UTC day boundary of a closed, fully matured window.
    """
    end = utc(end)
    if end != end.replace(hour=0,minute=0,second=0,microsecond=0):
        raise ValueError('end must be 00:00 UTC')
    start = end-timedelta(days=POLICY['windowDays'])
    if ledger['version']!=POLICY['version'] or utc(ledger['asOf']) < end+timedelta(
            milliseconds=max(j['deadlineMs'] for j in POLICY['journeys'].values())):
        raise ValueError('version mismatch or immature window')
    events = {key: {} for key in POLICY['journeys']}
    for row in ledger['starts']:
        if set(row) != {'journey','attempt','started','outcome','ms'}:
            raise ValueError('unexpected fields')
        key, token = row['journey'], row['attempt']
        if key not in events or not isinstance(token,str) or not token.strip():
            raise ValueError('invalid key')
        ts = utc(row['started'])
        if not start <= ts < end:
            continue
        if token in events[key]:
            raise ValueError('duplicate attempt')
        ms, state = row['ms'], row['outcome']
        if state not in ('success','failure','timeout','unknown'):
            raise ValueError('invalid outcome')
        if ms is not None and (type(ms) is not int or ms < 0):
            raise ValueError('invalid duration')
        if state == 'success' and ms is None:
            raise ValueError('missing duration')
        events[key][token] = ts.date(),state,ms
    report = {}
    for key, group in events.items():
        spec = POLICY['journeys'][key]
        profile = POLICY['profiles'][spec['priority']]
        n = len(group)
        missing = sum(s=='unknown' for _,s,_ in group.values())
        days = len({d for d,_,_ in group.values()})
        complete = (ledger['expected'].get(key)==n and type(ledger['expected'].get(key)) is int
                    and not missing and days>=POLICY['minActiveDays'])
        summary = dict(starts=n,unknown=missing,days=days)
        for metric, threshold in [('completion','deadlineMs'),('timely','timelyMs')]:
            bps = profile[TARGET[metric]]
            good = sum(s=='success' and ms<=spec[threshold] for _,s,ms in group.values())
            summary[metric+"KnownBad"] = n-missing-good
            enough = complete and n*(10000-bps)>=10000
            summary[metric] = budget(n,good,bps) if enough else None
        report[key] = summary
    return report


def pilot(rows):
    """Read the recorded M03.9 batch. Report bounds, never a 28-day verdict."""
    spec = POLICY['journeys']
    if len(rows)!=len(spec) or {r['Journey'] for r in rows}!=set(spec):
        raise ValueError('missing or duplicated journey')
    out = {}
    for r in rows:
        k = r['Journey']
        n,ok,fast,m = (r[x] for x in ('Started','Succeeded','Fast','SlowestMs'))
        if not (all(type(v) is int for v in (n,ok,fast,m)) and n==ok==5 and 0<=fast<=ok and m>=0):
            raise ValueError('requires the complete historical success batch')
        old = 10000 if k=='payment' else spec[k]['timelyMs']
        if (m<=old)!=(fast==n):
            raise ValueError('inconsistent maximum')
        def bounds(limit):
            if m<=limit:
                return [n,n]
            if limit==old:
                return [fast,fast]
            if limit>old:
                return [fast,n-1]
            return [0,fast]
        out[k]=dict(completion=bounds(spec[k]['deadlineMs']),timely=bounds(spec[k]['timelyMs']),
                    maxMs=m, historicalFast=fast, windowVerdict=None)
    return out


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--ledger',type=Path)
    parser.add_argument('--end')
    args=parser.parse_args()
    if bool(args.ledger)!=bool(args.end):
        parser.error('specify --ledger and --end together')
    data=(evaluate(json.loads(args.ledger.read_text()),args.end) if args.ledger else
          pilot(json.loads((D/'transactions.observed.json').read_text())['rows']))
    print(json.dumps(data,indent=2))
