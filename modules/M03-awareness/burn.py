"""M03.12. Rolling, event-weighted windows from the M03.11 private ledgers."""
import argparse
import json
import os
import re
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import build_opener, Request
from business import NoRedirect
from slo import POLICY, TARGET, utc
from slo_ops import reconcile

WINDOWS = (5, 30, 60, 360)
METRICS = {'completion':'deadlineMs', 'timely':'timelyMs'}
VERSION = 'M03.12-v1/' + POLICY['version']
# 2% of a 28-day allowance in an hour, 5% in six hours at constant traffic.
PAIRS = ((5,60,1344,2),(30,360,560,1))
MIN_STARTS = 20
MIN_MISSES = 2


def classify(values):
    """Integer cross products. A complete firing pair wins over missing data."""
    unknown = False
    for short,long,threshold,score in PAIRS:
        pair = [values[minutes] for minutes in (short,long)]
        if any(n<MIN_STARTS or missing for n,bad,missing,bps in pair):
            unknown = True
        elif all(bad>=MIN_MISSES and bad*1000000>=threshold*n*(10000-bps)
                 for n,bad,missing,bps in pair):
            return score
    return None if unknown else 0


def cutoff(now):
    if now.tzinfo is None:
        raise ValueError('UTC offset required')
    mature=now.astimezone(timezone.utc)-timedelta(minutes=3)
    return mature.replace(minute=mature.minute//5*5,second=0,microsecond=0)


def aggregate(ledger,now):
    end=cutoff(now)
    if ledger['version']!=POLICY['version'] or utc(ledger['asOf'])!=now:
        raise ValueError('invalid version or evaluation time')
    seen=set()
    groups={j:[] for j in POLICY['journeys']}
    for r in ledger['starts']:
        k=r['journey']
        if not isinstance(r['attempt'],str) or not r['attempt'].strip() or r['attempt'] in seen:
            raise ValueError('invalid attempt')
        seen.add(r['attempt'])
        age=(end-utc(r['started'])).total_seconds()
        if not 0<age<=360*60:
            continue
        ms,state=r['ms'],r['outcome']
        if state not in ('success','failure','timeout','unknown') or (
                ms is not None and (type(ms) is not int or ms<0)) or (state=='success' and ms is None):
            raise ValueError('invalid outcome or duration')
        groups[k].append((age,state,ms))
    rows=[]
    for key,spec in POLICY['journeys'].items():
        profile=POLICY['profiles'][spec['priority']]
        row=dict(TimeGenerated=now.isoformat(),WindowEnd=end.isoformat(),Policy=VERSION,Journey=key)
        for minutes in WINDOWS:
            data=[(s,ms) for age,s,ms in groups[key] if age<=minutes*60]
            row[f'N{minutes}']=len(data)
            row[f'U{minutes}']=sum(s=='unknown' for s,ms in data)
            for metric,field in METRICS.items():
                prefix=metric.capitalize()
                row[prefix+'Bps']=profile[TARGET[metric]]
                row[prefix+str(minutes)]=sum(s!='unknown' and (s!='success' or ms>spec[field]) for s,ms in data)
        rows.append(row)
    return rows


def decision(row,metric):
    prefix=metric.capitalize()
    return classify({m:(row[f'N{m}'],row[prefix+str(m)],row[f'U{m}'],row[prefix+'Bps']) for m in WINDOWS})


def destination():
    endpoint=os.environ['BURN_ENDPOINT'].rstrip('/')
    rule=os.environ['BURN_ID']
    if not (re.fullmatch(r'https://dcr-aarm-burn-lab01-[a-z0-9]+-westeurope\.logs\.z[0-9]+\.ingest\.monitor\.azure\.com',endpoint)
            and re.fullmatch('dcr-[a-f0-9]{32}',rule)):
        raise ValueError('invalid lab01 DCR')
    return f'{endpoint}/dataCollectionRules/{rule}/streams/Custom-AarmBurn_CL?api-version=2023-01-01'


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('journal',type=Path)
    parser.add_argument('--registry',required=True,type=Path)
    parser.add_argument('--publish-lab01',action='store_true')
    args=parser.parse_args()
    now=datetime.now(timezone.utc)
    rows=aggregate(reconcile(args.journal,cutoff(now),now,args.registry),now)
    print(json.dumps(rows,indent=2))
    if args.publish_lab01:
        url=destination()
        token=subprocess.check_output(['az','account','get-access-token','--resource','https://monitor.azure.com',
                                       '--query','accessToken','-o','tsv'],text=True).strip()
        req=Request(url,json.dumps(rows).encode(),{'Authorization':'Bearer '+token,'Content-Type':'application/json'})
        with build_opener(NoRedirect).open(req,timeout=30) as reply:
            if reply.status!=204:
                raise RuntimeError('ingestion not confirmed')
