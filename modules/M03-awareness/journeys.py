"""Generate dashboards from the same five queries used by Health Models."""
import json
from pathlib import Path
from copy import deepcopy

D = Path(__file__).parent
J = json.loads((D/'journeys.json').read_text())


def query(j, simulate):
    q = (D/'journeys.kql').read_text().replace('__ID__', j['id'])
    if simulate:
        q = ('print TimeGenerated=datetime(__START__), Started=5, '
             f'Succeeded={j["ok"]}, Fast={j["fast"]}\n' + q[q.index('| where TimeGenerated'):])
    return q


def build(simulate, v2):
    suffix = '.v2.json' if v2 else '.json'
    doc = json.loads((D/('grafana.business'+suffix)).read_text())
    spec = doc['spec'] if v2 else doc
    spec['title'] = 'AARM · Parcours clients' + (' · SIMULATION hors catalogue' if simulate else '')
    spec['tags'] = ['AARM','M03.8']
    if v2:
        base = spec['elements']['panel-1']
        spec['elements'] = {}
        items = spec['layout']['spec']['items']
        del items[5:]
    else:
        base = spec['panels'][0]
        spec['panels'] = []
    for i, j in enumerate([None]+J):
        entry = deepcopy(base)
        name = f'panel-{i+1}'
        grid = dict(x=(i%3)*8 if i<3 else (i-3)*12, y=6*(i//3), width=8 if i<3 else 12, height=6)
        if v2:
            spec['elements'][name] = entry
            items[i]['spec'].update(grid)
            p = entry['spec']
            target = p['data']['spec']['queries'][0]['spec']['query']['spec']
            cfg = p['vizConfig']['spec']
        else:
            spec['panels'].append(entry)
            p = cfg = entry
            p['gridPos'].update(x=grid['x'],y=grid['y'],w=grid['width'],h=6)
            target = p['targets'][0]
        p['id'] = i+1
        p['title'] = ('SIM · ' if simulate and j else '') + (j['title'] if j else 'Catalogue · mesure')
        cfg['options']['text'] = {'valueSize':32}
        p['description'] = (j['check'] + f" · {j['budgetMs']} ms · {j['priority']}" if j else 'Produit, prix et lien · 2 000 ms') + '. Dernier lot de cinq sur quinze minutes.'
        kql = query(j,simulate) if j else (D/'business.kql').read_text()
        target['azureLogAnalytics']['query'] = kql+'| project Value = Score'
    return doc


if __name__ == '__main__':
    (D/'journeys.queries.json').write_text(json.dumps([dict(live=query(j,False)+'| project Score', simulation=query(j,True)+'| project Score') for j in J],indent=2)+'\n')
    for sim in (True,False):
        for v in (True,False):
            name = 'grafana.journeys'+('.simulation' if sim else '')+('.v2' if v else '')+'.json'
            (D/name).write_text(json.dumps(build(sim,v),ensure_ascii=False,indent=2)+'\n')
