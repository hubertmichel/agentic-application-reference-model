"""Generate one KQL decision for Health Models, Azure log alerts and Grafana."""
import json
from pathlib import Path
from burn import POLICY, WINDOWS, PAIRS, MIN_STARTS, MIN_MISSES, VERSION
from burn_demo import example

D=Path(__file__).parent
MARKER='| extend Mode="LIVE"'
BASE=f"""AarmBurn_CL
| where Policy == "{VERSION}" and TimeGenerated between (ago(10m) .. now())
| where WindowEnd between (ago(18m) .. ago(3m)) and TimeGenerated >= WindowEnd + 3m
{MARKER}
| summarize arg_max(TimeGenerated, *) by Journey
| mv-expand Objective=dynamic(["completion","timely"]) to typeof(string)
| extend TargetBps=iff(Objective=="completion",CompletionBps,TimelyBps)
| where TargetBps between (1 .. 9999)
"""
for m in WINDOWS:
    BASE+=f'| extend B{m}=iff(Objective=="completion",Completion{m},Timely{m})\n'
    BASE+=f'| extend X{m}=iff(N{m}>={MIN_STARTS} and U{m}==0 and B{m} between (0 .. N{m}),10000.0*B{m}/N{m}/(10000-TargetBps),real(null))\n'
for short,long,threshold,score in PAIRS:
    clause=' and '.join(f'isnotnull(X{m}) and B{m}>={MIN_MISSES} and tolong(B{m})*1000000>=tolong({threshold})*N{m}*(10000-TargetBps)' for m in (short,long))
    BASE+=f'| extend Hit{score}={clause}\n'
BASE+='| extend Score=case(Hit2,2,Hit1,1,isnull(X5) or isnull(X30) or isnull(X60) or isnull(X360),long(null),0)\n'
PANEL='| project Mode, Objective, Score, X5, X60, X30, X360, N5, N60, N30, N360, U360, WindowEnd'
SIGNAL='| where isnotnull(Score)\n| summarize Score=max(Score)\n| where isnotnull(Score)'


def replay():
    # Keep KQL single-line and single-quoted for embedding in serialized Grafana JSON.
    fast,restored=example('fast'),example('recovery')
    fields=[]
    for k,v in fast.items():
        if k in ('Policy','Journey','WindowEnd','TimeGenerated'):
            continue
        val=str(v) if v==restored[k] else f'iff(now() < T0 + 10m,{v},{restored[k]})'
        fields.append(k+'=toint('+val+')')
    return ("| union (print T0=unixtime_seconds_todatetime(ANCHOR) "
            "| where now() >= T0 and now() < T0 + 35m "
            "| extend TimeGenerated=ago(5m), WindowEnd=ago(8m), Journey='payment', Mode='SIMULATION', "
            +', '.join(fields)+')')


def generate():
    data=example('fast')
    types={'TimeGenerated':'datetime','WindowEnd':'datetime','Policy':'string','Journey':'string'}
    columns=[dict(name=k,type=types.get(k,'int')) for k in data]
    classic=json.loads((D/'grafana.slo.json').read_text())
    v2=json.loads((D/'grafana.slo.v2.json').read_text())
    spec=v2['spec']
    spec['title']=classic['title']='AARM · Burn rate multi-fenêtres · lab01'
    spec['tags']=classic['tags']=['AARM','M03.12']
    spec['timeSettings']['from']=classic['time']['from']='now-15m'
    signals=[]
    for i,(key,j) in enumerate(POLICY['journeys'].items()):
        q=BASE+f'| where Journey == "{key}"\n'
        signals.append(dict(id=key,title='Burn · '+j['name'],check='5 min / 1 h · 30 min / 6 h',query=q+SIGNAL))
        panel=classic['panels'][i]
        p=spec['elements'][f'panel-{i+1}']['spec']
        panel['targets'][0]['azureLogAnalytics']['query']=q+PANEL
        p['data']['spec']['queries'][0]['spec']['query']['spec']['azureLogAnalytics']['query']=q+PANEL
        panel['title']=p['title']=j['name']+' · burn rate'
        panel['description']=p['description']='0 stable · 1 soutenu · 2 rapide · Inconnu si couverture insuffisante. X = multiple, N = départs, U = inconnus.'
    return {'burn.columns.json':columns,'burn.signals.json':signals,'grafana.burn.json':classic,
            'grafana.burn.v2.json':v2,'burn.alerts.json':[
                dict(id=name,level=level,query=BASE+f'| where Score == {value}\n| project TimeGenerated, Journey, Objective, Score, Mode')
                for name,level,value in [('fast',1,2),('slow',2,1)]]}


if __name__=='__main__':
    for name,obj in generate().items():
        (D/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
    (D/'burn.kql').write_text(BASE+PANEL+'\n')
    (D/'burn.replay.kql').write_text(replay())
