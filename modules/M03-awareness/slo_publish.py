"""One manual export of the last mature UTC window from a trusted lab journal."""
import argparse
import json
import os
import re
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import build_opener, Request
from business import NoRedirect
from slo_ops import reconcile, snapshots


def destination():
    endpoint=os.environ['SLO_ENDPOINT'].rstrip('/')
    rule=os.environ['SLO_ID']
    if not (re.fullmatch(r'https://dcr-aarm-slo-lab01-[a-z0-9]+-westeurope\.logs\.z[0-9]+\.ingest\.monitor\.azure\.com',endpoint)
            and re.fullmatch('dcr-[a-f0-9]{32}',rule)):
        raise ValueError('invalid lab01 DCR')
    return f'{endpoint}/dataCollectionRules/{rule}/streams/Custom-AarmSlo_CL?api-version=2023-01-01'


def export(path, now, registry=None):
    end=(now-timedelta(minutes=3)).replace(hour=0,minute=0,second=0,microsecond=0)
    return snapshots(reconcile(path,end,now,registry),end.isoformat())


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('journal',type=Path)
    parser.add_argument('--publish-lab01',action='store_true')
    parser.add_argument('--registry',type=Path)
    args=parser.parse_args()
    if args.publish_lab01 and not args.registry:
        parser.error('independent registry required')
    rows=export(args.journal,datetime.now(timezone.utc),args.registry)
    print(json.dumps(rows,indent=2))
    if args.publish_lab01:
        url=destination()
        token=subprocess.check_output(['az','account','get-access-token','--resource','https://monitor.azure.com',
                                       '--query','accessToken','-o','tsv'],text=True).strip()
        req=Request(url,json.dumps(rows).encode(),{'Authorization':'Bearer '+token,'Content-Type':'application/json'})
        with build_opener(NoRedirect).open(req,timeout=30) as reply:
            if reply.status!=204:
                raise RuntimeError('ingestion not confirmed')
