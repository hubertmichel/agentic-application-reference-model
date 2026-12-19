"""Generate both dashboard formats and the five isolated Health Models queries."""
import json
from pathlib import Path
from slo import POLICY

D = Path(__file__).parent
columns = dict(TimeGenerated='datetime', WindowEnd='datetime', Policy='string', Journey='string',
               Starts='int', UnknownCount='int', ActiveDays='int', Starts24h='int', Score='int')
for prefix in ('Completion','Timely'):
    for suffix in ('Target','Sli','Bad','Allowed','Remaining','Spent','Burn24h'):
        columns[prefix+suffix]='int' if suffix in ('Bad','Allowed','Remaining') else 'real'


def generate():
    classic=json.loads((D/'grafana.transactions.json').read_text())
    v2=json.loads((D/'grafana.transactions.v2.json').read_text())
    spec=v2['spec']
    spec['title']=classic['title']='AARM · Objectifs métier sur 28 jours'
    spec['tags']=['AARM','M03.11']
    spec['timeSettings'].update(autoRefresh='5m', **{'from':'now-2d'})
    classic['time']['from']='now-2d'
    classic['refresh']='5m'
    signals=[]
    for i,(key,j) in enumerate(POLICY['journeys'].items()):
        q=f"""AarmSlo_CL
| where Policy == "{POLICY['version']}" and Journey == "{key}"
| where TimeGenerated between (ago(1d) .. now())
| where WindowEnd == startofday(now() - 3m) and TimeGenerated >= WindowEnd + 3m
| top 1 by TimeGenerated desc
"""
        signals.append(dict(id=key,title='SLO · '+j['name'],check='Budget sur 28 jours',
                            query=q+'| where Score in (0,1,2)\n| project Score'))
        projections=[]
        for prefix,title in [('Completion','Aboutissement'),('Timely','Rapidité')]:
            projections.append(f'(R | project Objectif="{title}", CiblePct={prefix}Target, SliPct={prefix}Sli, EcartsConnus={prefix}Bad, Budget={prefix}Allowed, Solde={prefix}Remaining, ConsommePct={prefix}Spent, Burn24h={prefix}Burn24h, Starts24h, Starts, ActiveDays, UnknownCount, WindowEnd)')
        query='let R = '+q.strip()+';\nunion '+',\n'.join(projections)
        panel=classic['panels'][i]
        p=spec['elements'][f'panel-{i+1}']['spec']
        panel['targets'][0]['azureLogAnalytics']['query']=query
        p['data']['spec']['queries'][0]['spec']['query']['spec']['azureLogAnalytics']['query']=query
        p['title']=panel['title']=f"{j['name']} · {j['deadlineMs']/1000:g} s / {j['timelyMs']/1000:g} s"
        p['description']=panel['description']='28 jours UTC · deux objectifs · burn 24 h en multiples de la tolérance. Valeur absente ou aucune donnée = inconnu.'
        cfg=dict(options={'showHeader':True},fieldConfig={'defaults':{'noValue':'Inconnu','decimals':3},'overrides':[]})
        panel.update(type='table',**cfg)
        p['vizConfig'].update(group='table',spec=cfg)
        panel['gridPos']=dict(x=0,y=i*6,w=24,h=6)
        spec['layout']['spec']['items'][i]['spec'].update(x=0,y=i*6,width=24,height=6)
    return {'slo.signals.json':signals,'slo.columns.json':[dict(name=k,type=v) for k,v in columns.items()],
            'grafana.slo.json':classic,'grafana.slo.v2.json':v2}


if __name__=='__main__':
    for name,obj in generate().items():
        (D/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
