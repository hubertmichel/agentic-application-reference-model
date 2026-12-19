"""Offline payment scenarios. No Azure publisher."""
from datetime import datetime, timedelta, timezone
from burn import POLICY, aggregate, decision, cutoff, METRICS

NOW=datetime(2026,12,19,12,3,tzinfo=timezone.utc)


def scenario(label):
    # Disjoint age bands. 100, 500, 1000, 6000 cumulative starts.
    faults={'normal':[0,0,0,0],'spike':[2,0,0,0],'fast':[2,12,0,0],
            'slow':[0,3,3,30],'recovery':[0,0,14,0],'gap':[0,0,0,0],
            'late':[15,125,0,0]}[label]
    rows=[]
    for i,(minutes,size) in enumerate([(2,100),(15,400),(45,500),(120,5000)]):
        for j in range(size):
            state='success'
            ms=90000
            if j<faults[i]:
                if label=='late':
                    ms=150000
                else:
                    state,ms='timeout',180000
            if label=='gap' and i==0 and j==0:
                state,ms='unknown',None
            rows.append(dict(journey='payment',started=(cutoff(NOW)-timedelta(minutes=minutes)).isoformat(),
                             attempt=f'{i}-{j}',ms=ms,outcome=state))
    return dict(starts=rows,version=POLICY['version'],asOf=NOW.isoformat())


def example(label):
    return aggregate(scenario(label),NOW)[-1]


if __name__=='__main__':
    for label in ('normal','spike','fast','slow','recovery','gap','late'):
        row=example(label)
        print(label,{metric:decision(row,metric) for metric in METRICS})
