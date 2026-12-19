"""Render five fixture results in CI's disposable Grafana. No Azure connection."""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright
from grafana_smoke import call, UID
from grafana_capture import ORIGIN
from journeys import J

def render():
    board=json.loads(Path('grafana.journeys.simulation.json').read_text())
    board.pop('__inputs')
    board['title']='M03.8 · Simulation locale · cinq parcours'
    ds={'type':'grafana-testdata-datasource','uid':UID}
    scores=[0]+[2 if not j['ok'] else int(j['fast']<5) for j in J]
    for panel,score in zip(board['panels'],scores):
        panel['datasource']=ds
        if panel['id']==1:
            panel['title']='SIM · Catalogue'
        panel['targets']=[dict(refId='A',datasource=ds,scenarioId='csv_content',
                               csvContent=f'Value\n{score}\n')]
    uid=call('/dashboards/db',{'dashboard':board,'overwrite':False})['uid']
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome')
        ctx=browser.new_context(viewport={'width':1360,'height':660},locale='fr-FR')
        if not ctx.request.post(ORIGIN+'/login',data={'user':'admin','password':os.environ['GF_SECURITY_ADMIN_PASSWORD']}).ok:
            raise RuntimeError('Grafana login failed')
        page=ctx.new_page()
        page.goto(f'{ORIGIN}/d/{uid}/aarm?theme=light&kiosk')
        try:
            for panel in board['panels']:
                page.get_by_text(panel['title'],exact=True).first.wait_for(timeout=20000)
            for label,n in [('Sain',2),('Dégradé',2),('Indisponible',1)]:
                page.get_by_text(label,exact=True).nth(n-1).wait_for(timeout=12000)
            page.evaluate("document.fonts.ready")
            page.screenshot(path='captures/grafana-journeys.png',animations='disabled')
        except Exception:
            print(page.locator('body').inner_text()[:600])
            raise
        finally:
            browser.close()

if __name__=='__main__':
    render()
