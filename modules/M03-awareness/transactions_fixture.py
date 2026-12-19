"""Network-isolated Playwright rehearsal in CI. All requests are intercepted."""
import os
import shutil
from playwright.sync_api import sync_playwright
import transactions as tx


def run():
    root='https://webapp.fixture.westeurope.azurecontainerapps.io'
    login=root.replace('webapp.', 'identity-api.')
    bag=0
    count=0
    signed=False
    def handle(route):
        nonlocal bag,count,signed
        url=route.request.url
        if url==root+'/':
            html=('<a href="/item/99">Solstix Adventurer GPS Watch $199.99</a>'+
                  (f'<a aria-label="Sign in" href="{login}/login">Login</a>' if not signed
                   else '<div class="user-menu-name">Bob</div>'))
        elif url==login+'/login':
            html=f'<input placeholder="Username"><input placeholder="Password"><button onclick="location.href=\'{root}/\'">Login</button>'
            signed=True
        elif url==root+'/item/99':
            html='<h1>Adventurer GPS Watch</h1><div class="add-to-cart"><div class="price">$199.99</div><button onclick="location.href=\'/add\'">Add to shopping bag</button></div>'
        elif url==root+'/add':
            bag=1
            html='<p class="in-cart"><a href="/cart">shopping bag</a></p>'
        elif url in (root+'/cart',root+'/increase',root+'/remove'):
            if url.endswith('/increase'):
                bag=2
            if url.endswith('/remove'):
                bag=0
            html=('<div class="cart-empty"><h2>Your shopping bag is empty</h2></div>' if not bag else
                  f'<div class="cart-item">Adventurer GPS Watch<input data-cart-quantity-input value="{bag}"></div>'
                  f'<div class="cart-summary-total">${199.99*bag:.2f}</div>'
                  '<button onclick="location.href=\'/increase\'">Increase quantity</button>'
                  '<button onclick="location.href=\'/remove\'">Remove watch</button><a href="/checkout">Check out</a>')
        elif url==root+'/checkout':
            html='<h1>Checkout</h1>'+''.join(f'<label>{k}<input value="{v}"></label>' for k,v in zip(
                ['Address','City','State','Zip code','Country'],['15703 NE 61st Ct','Redmond','WA','98052','U.S.']))
            html+='<button onclick="location.href=\'/place\'">Place order</button>'
        elif url==root+'/place':
            count+=1
            bag=0
            html='<script>location.replace("/user/orders")</script>'
        elif url==root+tx.HISTORY:
            html='<div class="orders-list">Orders'+''.join(
                f'<div class="orders-item"><div class="order-number">{i}</div><div class="order-total">$199.99</div><div class="order-status">Paid</div></div>'
                for i in range(count))+'</div>'
        else:
            return route.abort()
        route.fulfill(status=200,body=html,content_type='text/html')
    os.environ['DEMO_PASSWORD']='fixture'
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'))
        results={j['id']:[] for j in tx.SPECS}
        pending={}
        for i in range(1,6):
            signed=False
            with browser.new_context(service_workers='block') as ctx:
                ctx.route('**/*',handle)
                p=ctx.new_page()
                p.set_default_timeout(4000)
                key,start=tx.attempt(p,root,i,results)
                pending[key]=start
                if i==5:
                    tx.payments(p,root,pending,results,deadline=5)
                    bag=1
                    try:
                        tx.empty(p,root)
                    except ValueError:
                        assert bag==1
                    else:
                        raise AssertionError('occupied basket accepted')
        assert len(tx.aggregate(results,'now'))==5 and count==5
        # Rehearse one isolated M03.11 checkout after resetting the local fixture only.
        from tempfile import TemporaryDirectory
        from pathlib import Path
        import json
        from slo_probe import measure
        bag=0
        signed=False
        tx.submitted=0
        with TemporaryDirectory() as tmp, browser.new_context(service_workers='block') as ctx:
            ctx.route('**/*',handle)
            measure(ctx.new_page(),root,tmp)
            rows=[json.loads(line) for line in (Path(tmp)/'outcomes.ndjson').read_text().splitlines()]
            assert len(rows)==5 and all(r['outcome']=='success' for r in rows)
            assert count==6
        browser.close()
        print('Five isolated journeys verified, nonempty basket preserved.')


if __name__=='__main__':
    run()
