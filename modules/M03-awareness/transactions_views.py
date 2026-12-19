"""Generate one Azure query per entity, identical to the corresponding Grafana calculation."""
import json
from pathlib import Path
from journeys import J, build

D=Path(__file__).parent
SPECS=[dict(id='catalog',title='Catalogue',budgetMs=2000,check='Produit, prix et fiche 99')]+J


def generate():
    queries=[(D/'transactions.kql').read_text().replace('__ID__',s['id']) for s in SPECS]
    # Keep M03.6 read-only runs visible without writing duplicate telemetry.
    queries[0]=queries[0].replace('AarmJourneys_CL', """AarmJourneys_CL
| union (AarmCatalog_CL
    | where Http200 >= Succeeded and Http200 <= Started
    | extend Journey = "catalog")""")
    out={'transactions.signals.json':[dict(id=s['id'],title=s['title'],check=s['check'],
         query=q+'| project Score') for s,q in zip(SPECS,queries)]}
    for v in (False,True):
        doc=build(False,v)
        for i,q in enumerate(queries):
            t=(doc['spec']['elements'][f'panel-{i+1}']['spec']['data']['spec']['queries'][0]['spec']['query']['spec']
               if v else doc['panels'][i]['targets'][0])
            t['azureLogAnalytics']['query']=q+'| project Value = Score'
        out['grafana.transactions'+('.v2' if v else '')+'.json']=doc
    return out


if __name__=='__main__':
    for name,value in generate().items():
        (D/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
