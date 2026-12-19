"""Opt-in single customer journey. Called with an authenticated test configuration."""
import time
import transactions as tx
from slo import POLICY
from slo_ops import Journal


def follow(page, root, key, start, journal):
    deadline = POLICY['journeys']['payment']['deadlineMs']
    while True:
        row = tx.history(page,root).get(key)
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
        time.sleep(min(5,(deadline-ms)/1000))


def measure(page, root, path):
    journal = Journal(path)
    results = {s['id']:[] for s in tx.SPECS}
    key, start = tx.attempt(page,tx.origin(root),1,results,journal)
    journal.start('payment')
    follow(page,root,key,start,journal)


if __name__ == '__main__':
    import argparse
    import os
    from playwright.sync_api import sync_playwright
    parser=argparse.ArgumentParser()
    parser.add_argument('journal')
    parser.add_argument('--consent',choices=['LAB01-ONE'],required=True)
    args=parser.parse_args()
    root=tx.origin(os.environ['ESHOP_URL'])
    tx.require(bool(os.environ.get('DEMO_PASSWORD')))
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome')
        with browser.new_context(locale='en-US',service_workers='block') as context:
            page=context.new_page()
            page.set_default_timeout(15000)
            measure(page,root,args.journal)
        browser.close()
