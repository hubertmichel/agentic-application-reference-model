"""One bounded lab01 run. No order ID, credentials, response body or session in logs."""
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from urllib.parse import urlsplit
from urllib.request import build_opener, Request

from business import NoRedirect
from catalog_probe import observe
from transactions_views import SPECS

PRODUCT = 'Adventurer GPS Watch'
PRICE = '$199.99'
HISTORY = '/user/orders'
stage = 'preflight'
submitted = 0


def require(condition):
    if not condition:
        raise ValueError('guard failed')


def elapsed(start):
    return int((time.monotonic()-start)*1000+0.999)


def origin(url):
    root=url.rstrip('/')
    require(re.fullmatch(r'https://webapp\.[a-z0-9-]+\.westeurope\.azurecontainerapps\.io',root))
    return root


def history(page,root,until=None):
    def timeout():
        return {} if until is None else {'timeout':max(1,int((until-time.monotonic())*1000))}
    page.goto(root+HISTORY,wait_until='domcontentloaded',**timeout())
    require(page.url==root+HISTORY)
    page.locator('.orders-empty, .orders-list').first.wait_for(**timeout())
    rows=page.locator('.orders-item:has(.order-number)').evaluate_all(
        """rows => rows.map(row => ['.order-number','.order-total','.order-status'].map(
        s => row.querySelector(s).innerText.trim()))""")
    require(len({x[0] for x in rows})==len(rows))
    return {key:(amount,status.lower()) for key,amount,status in rows}


def new_order(old,latest):
    require(set(old)<set(latest) and len(latest)==len(old)+1)
    key,=set(latest)-set(old)
    require(key and latest[key][0]==PRICE)
    return key


def empty(page,root):
    page.goto(root+'/cart',wait_until='domcontentloaded')
    page.locator('.cart-item, .cart-empty h2').first.wait_for()
    require(page.url==root+'/cart' and page.locator('.cart-item').count()==0)
    page.get_by_text('Your shopping bag is empty',exact=True).wait_for()


def line(page,quantity):
    from playwright.sync_api import expect
    expect(page.locator('.cart-item')).to_have_count(1)
    expect(page.locator('.cart-item')).to_contain_text(PRODUCT)
    expect(page.locator('[data-cart-quantity-input]')).to_have_value(str(quantity))
    expect(page.locator('.cart-summary-total')).to_contain_text(PRICE if quantity==1 else '$399.98')


def add(page,root):
    page.goto(root+'/item/99',wait_until='domcontentloaded')
    page.get_by_role('heading',name=PRODUCT).first.wait_for()
    require(page.url==root+'/item/99' and page.locator('.add-to-cart .price').inner_text().strip()==PRICE)
    page.get_by_role('button',name='Add to shopping bag').click()
    page.locator('.in-cart a').wait_for()
    page.goto(root+'/cart',wait_until='domcontentloaded')
    line(page,1)


def attempt(page,root,i,results,journal=None):
    global stage,submitted
    stage='catalog'
    if journal:
        journal.start(stage)
    row=observe(page,root,i,inclusive=True) if journal else observe(page,root,i)
    if journal and not row['match']:
        journal.finish({'browser_error':'unknown','timeout':'timeout'}.get(row['result'],'failure'),row['ms'])
    require(row['match'] and row['http']==200)
    results[stage].append((True,row['ms']))
    if journal:
        journal.finish('success',row['ms'])
    stage='identity'
    if journal:
        journal.start(stage)
    start=time.monotonic()
    page.get_by_label('Sign in',exact=True).click()
    page.get_by_placeholder('Username').wait_for()
    identity=urlsplit(page.url)
    require(identity.scheme=='https' and identity.netloc==urlsplit(root).netloc.replace('webapp.','identity-api.',1))
    page.get_by_placeholder('Username').fill('bob')
    page.get_by_placeholder('Password').fill(os.environ['DEMO_PASSWORD'])
    page.get_by_role('button',name='Login',exact=True).click()
    page.locator('.user-menu-name').wait_for(state='attached')
    account_ok=(page.url.startswith(root+'/') and page.locator('.user-menu-name').text_content().strip().casefold() in
            {'bob','bob smith','bobsmith@email.com'})
    if journal and not account_ok:
        journal.finish('failure',elapsed(start))
    require(account_ok)
    results[stage].append((True,elapsed(start)))
    if journal:
        journal.finish('success',results[stage][-1][1])
    stage='empty-cart'
    empty(page,root)
    stage='basket'
    if journal:
        journal.start(stage)
    start=time.monotonic()
    try:
        add(page,root)
        page.get_by_role('button',name=re.compile('^Increase quantity')).click()
        line(page,2)
        page.get_by_role('button',name=re.compile('^Remove ')).click()
        page.get_by_text('Your shopping bag is empty',exact=True).wait_for()
        empty(page,root)
    except (ValueError, AssertionError):
        if journal:
            journal.finish('failure',elapsed(start))
        raise
    results[stage].append((True,elapsed(start)))
    if journal:
        journal.finish('success',results[stage][-1][1])
    stage='checkout-guard'
    old=history(page,root)
    empty(page,root)
    add(page,root)
    page.get_by_role('link',name='Check out',exact=True).click()
    page.get_by_role('heading',name='Checkout',exact=True).wait_for()
    require(page.url==root+'/checkout' and submitted==i-1 and i<=5)
    for label,value in [('Address','15703 NE 61st Ct'),('City','Redmond'),('State','WA'),('Zip code','98052'),('Country','U.S.')]:
        require(page.get_by_label(label,exact=True).input_value()==value)
    stage='order'
    if journal:
        journal.start(stage)
    start=time.monotonic()
    submitted+=1
    page.get_by_role('button',name='Place order',exact=True).click()
    page.wait_for_url(root+HISTORY)
    page.locator('.orders-list').wait_for()
    latest=history(page,root)
    try:
        key=new_order(old,latest)
    except ValueError:
        if journal:
            journal.finish('failure',elapsed(start))
        raise
    visible=time.monotonic()
    stamp=datetime.now(timezone.utc)
    results[stage].append((True,elapsed(start)))
    if journal:
        journal.finish('success',results[stage][-1][1])
        journal.start('payment',stamp)
    return key,visible


def payments(page,root,pending,results,deadline=180):
    global stage
    stage='payment'
    end=time.monotonic()+deadline
    while pending and time.monotonic()<end:
        current=history(page,root)
        for key,start in list(pending.items()):
            total,status=current[key]
            require(total==PRICE)
            if status=='paid':
                results[stage].append((True,elapsed(start)))
                del pending[key]
            elif status=='cancelled':
                raise ValueError('no payment proof')
        if pending:
            time.sleep(5)


def aggregate(results,stamp):
    rows=[]
    for spec in SPECS:
        data=results[spec['id']]
        if len(data)!=5:
            continue
        require(all(type(ok) is bool and type(ms) is int and ms>=0 for ok,ms in data))
        rows.append(dict(TimeGenerated=stamp,Journey=spec['id'],Started=5,
                         Succeeded=sum(ok for ok,ms in data),
                         Fast=sum(ok and ms<=spec['budgetMs'] for ok,ms in data),
                         SlowestMs=max(ms for ok,ms in data)))
    return rows


def destination():
    endpoint=os.environ['JOURNEYS_ENDPOINT'].rstrip('/')
    rule=os.environ['JOURNEYS_ID']
    require(re.fullmatch(r'https://dcr-aarm-journeys-lab01-[a-z0-9]+-westeurope\.logs\.z[0-9]+\.ingest\.monitor\.azure\.com',endpoint))
    require(re.fullmatch('dcr-[a-f0-9]{32}',rule))
    return f'{endpoint}/dataCollectionRules/{rule}/streams/Custom-AarmJourneys_CL?api-version=2023-01-01'


def publish(rows):
    token=subprocess.check_output(['az','account','get-access-token','--resource','https://monitor.azure.com',
                                   '--query','accessToken','-o','tsv'],text=True).strip()
    req=Request(destination(),json.dumps(rows).encode(),{'Authorization':'Bearer '+token,'Content-Type':'application/json'})
    with build_opener(NoRedirect).open(req,timeout=30) as reply:
        require(reply.status==204)


def pilot():
    global stage
    from playwright.sync_api import sync_playwright
    root=origin(os.environ['ESHOP_URL'])
    destination()
    results={s['id']:[] for s in SPECS}
    pending={}
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome')
        for i in range(1,6):
            ctx=browser.new_context(locale='en-US',service_workers='block')
            page=ctx.new_page()
            page.set_default_timeout(15000)
            key,start=attempt(page,root,i,results)
            require(key not in pending)
            pending[key]=start
            if i<5:
                ctx.close()
        payments(page,root,pending,results)
        browser.close()
    stage='ingestion'
    rows=aggregate(results,datetime.now(timezone.utc).isoformat())
    print(json.dumps(rows),flush=True)
    publish(rows)
    print('Ingestion accepted',flush=True)
    stage='payment-coverage'
    require(len(rows)==5)


if __name__=='__main__':
    try:
        require(sys.argv[1:]==['--lab01'] and os.environ.get('GITHUB_REF')=='refs/heads/main'
                and os.environ.get('GITHUB_RUN_ATTEMPT')=='1')
        pilot()
    except Exception as e:
        print(f'Stopped at {stage}, submissions={submitted}, type={type(e).__name__}',flush=True)
        sys.exit(1)
