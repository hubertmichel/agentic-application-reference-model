"""Opt-in single customer journey. Called with an authenticated test configuration."""
import time
import subprocess
import os
import sys
import transactions as tx
from slo import POLICY
from slo_ops import Journal


def follow(page, root, key, start, journal):
    deadline = POLICY['journeys']['payment']['deadlineMs']
    timely = POLICY['journeys']['payment']['timelyMs']
    while True:
        before=time.monotonic()
        boundary=timely if before<start+timely/1000 else deadline
        row = tx.history(page,root,start+boundary/1000).get(key)
        ms = tx.elapsed(start)
        if row is None:
            raise ValueError('lost order visibility')
        amount, state = row
        if amount != tx.PRICE or state == 'cancelled':
            journal.finish('failure',ms)
            raise ValueError('payment rejected or inconsistent')
        if state == 'paid':
            journal.finish('success',ms)
            return
        if ms >= deadline:
            journal.finish('timeout',ms)
            return
        wake=min(before+5,start+boundary/1000)
        time.sleep(max(0,wake-time.monotonic()))


def measure(page, root, path, registry=None):
    journal = Journal(path,registry)
    results = {s['id']:[] for s in tx.SPECS}
    key, start = tx.attempt(page,tx.origin(root),1,results,journal)
    follow(page,root,key,start,journal)


def trusted_origin():
    root=tx.origin(os.environ['ESHOP_URL'])
    def azure(*args):
        return subprocess.check_output(['az',*args,'-o','tsv','--only-show-errors'],
                                       text=True,stderr=subprocess.DEVNULL,timeout=30).strip()
    subscription=azure('account','show','--query','id')
    tx.require(subscription.endswith('ebf0'))
    fqdn=azure('containerapp','show','--subscription',subscription,'--resource-group',
               'rg-aarm-m01-weu-lab01','--name','webapp','--query','properties.configuration.ingress.fqdn')
    tx.require(root=='https://'+fqdn)
    return root


def main():
    import argparse
    from playwright.sync_api import sync_playwright
    parser=argparse.ArgumentParser()
    parser.add_argument('journal')
    parser.add_argument('--registry',required=True)
    parser.add_argument('--consent',choices=['LAB01-ONE'],required=True)
    args=parser.parse_args()
    root=trusted_origin()
    tx.require(bool(os.environ.get('DEMO_PASSWORD')))
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome')
        with browser.new_context(locale='en-US',service_workers='block') as context:
            page=context.new_page()
            page.set_default_timeout(15000)
            measure(page,root,args.journal,args.registry)
        browser.close()


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print(f'Stopped: {type(exc).__name__}, submissions={tx.submitted}',file=sys.stderr)
        sys.exit(1)
