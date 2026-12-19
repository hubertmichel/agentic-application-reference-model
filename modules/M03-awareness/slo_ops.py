"""Reconcile append-only start and outcome journals. Export aggregate rows only."""
import argparse
import json
import os
import uuid
import stat
from datetime import datetime, timedelta, timezone
from pathlib import Path
from slo import POLICY, evaluate, utc, TARGET


def private(folder):
    info=folder.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid!=os.getuid() or info.st_mode & 0o077:
        raise PermissionError('owner-only directory required')


def secure_file(path,mode):
    flags=os.O_NOFOLLOW | os.O_NONBLOCK
    flags |= (os.O_APPEND|os.O_CREAT|os.O_WRONLY) if mode=='a' else os.O_RDONLY
    fd=os.open(path,flags,0o600)
    info=os.fstat(fd)
    if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or info.st_mode & 0o077 or info.st_nlink!=1:
        os.close(fd)
        raise PermissionError('owner-only regular file required')
    return os.fdopen(fd,mode,encoding='utf8')


class Journal:
    def __init__(self, path, registry=None):
        self.path = Path(path)
        self.registry = Path(registry) if registry else None
        for folder in (self.path,self.registry):
            if folder is None:
                continue
            folder.mkdir(mode=0o700, parents=True, exist_ok=True)
            private(folder)
        if self.registry and self.path.samefile(self.registry):
            raise ValueError('independent directory required')
        self.active = None

    def write(self, name, data):
        folder=self.registry if name=='expected.ndjson' else self.path
        private(folder)
        with secure_file(folder/name,'a') as file:
            file.write(json.dumps(data)+'\n')
            file.flush()
            os.fsync(file.fileno())

    def start(self, journey, when=None):
        if journey not in POLICY['journeys'] or self.active:
            raise ValueError('invalid or overlapping stage')
        token = uuid.uuid4().hex
        event=dict(version=POLICY['version'],journey=journey,attempt=token,
                   started=(when or datetime.now(timezone.utc)).isoformat())
        if self.registry:
            self.write('expected.ndjson',event)
        self.write('starts.ndjson',event)
        self.active = token

    def finish(self, outcome, ms):
        if not self.active:
            raise ValueError('missing start')
        self.write('outcomes.ndjson', dict(attempt=self.active, outcome=outcome, ms=ms))
        self.active = None


def reconcile(path, end, now, registry=None):
    private(Path(path))
    def read(name):
        p = Path(path)/name
        if not p.exists() and name == 'outcomes.ndjson':
            return []
        with secure_file(p,'r') as file:
            return [json.loads(line) for line in file]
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
    if registry:
        folder=Path(registry)
        private(folder)
        if Path(path).samefile(folder):
            raise ValueError('independent directory required')
        with secure_file(folder/'expected.ndjson','r') as file:
            expected=[json.loads(line) for line in file]
        if not expected or len(expected)!=len(rows) or any(
                entry!=dict(version=POLICY['version'],attempt=r['attempt'],journey=r['journey'],started=r['started'])
                for entry,r in zip(expected,rows.values())):
            raise ValueError('independent start registry mismatch')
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
            if events and all(r['outcome']!='unknown' for r in events):
                bad = sum(r['outcome']!='success' or r['ms']>spec[field] for r in events)
                row[prefix+'Burn24h'] = bad*10000/(len(events)*(10000-bps))
            values = summary[metric]
            if values is None:
                continue
            row.update({prefix+name:values[k] for name,k in
                        [('Sli','sliPct'),('Bad','bad'),('Allowed','allowed'),
                         ('Remaining','remaining'),('Spent','consumedPct')]})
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
