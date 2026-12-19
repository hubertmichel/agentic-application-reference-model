import json
import unittest
from datetime import datetime, timezone
from journeys import D, J, build, query
from journey_events import reduce_batch, check


class Journeys(unittest.TestCase):
    def test_scenarios(self):
        self.assertEqual([j['id'] for j in J],['identity','basket','order','payment'])
        self.assertEqual([2 if not j['ok'] else int(j['fast']<5) for j in J],[0,1,1,2])
        for j in J:
            self.assertTrue(0 <= j['fast'] <= j['ok'] <= 5)

    def test_parity(self):
        queries=json.loads((D/'journeys.queries.json').read_text())
        for demo in (False,True):
            for v2 in (False,True):
                file='grafana.journeys'+('.simulation' if demo else '')+('.v2' if v2 else '')+'.json'
                doc=json.loads((D/file).read_text())
                self.assertEqual(doc,build(demo,v2))
                rows=([p['spec']['data']['spec']['queries'][0]['spec']['query']['spec']
                       for p in doc['spec']['elements'].values()] if v2 else
                      [p['targets'][0] for p in doc['panels']])
                q=[p['azureLogAnalytics']['query'] for p in rows]
                self.assertEqual(len(q),5)
                self.assertEqual(q[0],(D/'business.kql').read_text()+'| project Value = Score')
                for i,j in enumerate(J):
                    k=query(j,demo)
                    self.assertEqual(q[i+1],k+'| project Value = Score')
                    self.assertEqual(queries[i]['simulation' if demo else 'live'],k+'| project Score')
                    self.assertIn('ago(15m)',k)
                    self.assertEqual('__START__' in k,demo)
                    if not demo:
                        self.assertIn('"'+j['id']+'"',k)

    def test_safety(self):
        b=(D/'health.journeys.bicep').read_text()
        self.assertIn("phase string = 'observe'",b)
        self.assertIn("impact: 'Suppressed'",b)
        self.assertIn("refreshInterval: 'PT5M'",b)
        for key in ['roleAssignments','Standard','alertRules','aarm-catalog-synthetic']:
            self.assertNotIn(key,b)

    def test_payment(self):
        self.assertFalse(check('payment',dict(simulatorApproved=True,sameOrder=False)))
        with self.assertRaises(ValueError):
            check('payment',dict(confirmed=True,newHistoryEntry=True))
        with self.assertRaises(ValueError):
            check('payment',dict(simulatorApproved=None,sameOrder=True))

    def test_batch(self):
        now=datetime(2026,12,19,19,0,tzinfo=timezone.utc)
        rows=[dict(attempt=i,when=now.isoformat(),ms=3000,evidence=dict(authenticated=True,expectedAccount=True)) for i in range(1,6)]
        rows[0]['ms']+=1
        self.assertEqual(reduce_batch('identity',rows,now)['Fast'],4)
        rows[1]['evidence']['expectedAccount']=False
        self.assertEqual(reduce_batch('identity',rows,now)['Succeeded'],4)
        for bad in [rows[:-1],rows[1:]+rows[-1:],rows[:-1]+[dict(rows[-1],when='2026-12-19T18:45:00Z')]]:
            with self.assertRaises(ValueError):
                reduce_batch('identity',bad,now)

    def test_lab01(self):
        r=json.loads((D/'journeys.observed.json').read_text())
        self.assertEqual(len(r['baseline']),16)
        self.assertEqual(len(r['during']),20)
        self.assertEqual(set(r['during']),set(r['after']))
        for key,value in r['baseline'].items():
            self.assertEqual(r['during'][key],value)
            self.assertEqual(r['after'][key],value)
        labels={'Healthy':'Sain','Degraded':'Dégradé','Unhealthy':'Indisponible','Unknown':'Inconnu'}
        ids=['aarm-'+k+'-synthetic' for k in ['catalog','identity','basket','order','payment']]
        self.assertEqual(r['values'],['Inconnu','Sain','Dégradé','Dégradé','Indisponible'])
        self.assertEqual(r['restored'],['Inconnu']*5)
        for stage,panels in [('during','values'),('after','restored')]:
            self.assertEqual([labels[r[stage][key]] for key in ids],r[panels])
