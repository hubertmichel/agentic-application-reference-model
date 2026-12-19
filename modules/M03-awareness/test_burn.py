import json
import unittest
from datetime import timedelta
from unittest.mock import patch
from burn import aggregate, classify, cutoff, decision, destination, METRICS
from burn_demo import NOW, scenario, example
from burn_views import D, generate, replay, BASE, PANEL


class Burn(unittest.TestCase):
    def test_examples(self):
        for label,expected in {'normal':[0,0],'spike':[0,0],'fast':[2,0],'slow':[1,0],
                               'late':[0,2],'gap':[None,None],'recovery':[0,0]}.items():
            row=example(label)
            self.assertEqual([decision(row,k) for k in METRICS],expected)

    def test_thresholds(self):
        def all_windows(n,bad):
            return {m:(n,bad,0,9990) for m in (5,30,60,360)}
        self.assertEqual(classify(all_windows(100000,1344)),2)
        self.assertEqual(classify(all_windows(100000,1343)),1)
        self.assertEqual(classify(all_windows(100000,560)),1)
        self.assertEqual(classify(all_windows(100000,559)),0)
        self.assertEqual(classify(all_windows(20,1)),0)
        self.assertIsNone(classify(all_windows(19,2)))
        data=all_windows(100,2)
        data[360]=(100,2,1,9990)
        self.assertEqual(classify(data),2)

    def test_maturity_and_coverage(self):
        data=scenario('normal')
        end=cutoff(NOW)
        self.assertEqual(end.minute,0)
        self.assertEqual(cutoff(NOW-timedelta(seconds=1)).minute,55)
        data['starts'][0]['started']=end.isoformat()
        data['starts'][1]['started']=(end-timedelta(minutes=5)).isoformat()
        data['starts'][2]['started']=(end-timedelta(minutes=5,microseconds=1)).isoformat()
        row=aggregate(data,NOW)[-1]
        self.assertEqual(row['N5'],98)
        self.assertNotIn('attempt',row)
        self.assertIsNone(decision(aggregate(data,NOW)[0],'completion'))
        data['starts'].append(data['starts'][1])
        with self.assertRaises(ValueError):
            aggregate(data,NOW)

    def test_consistency(self):
        docs=generate()
        for name,doc in docs.items():
            self.assertEqual(doc,json.loads((D/name).read_text()))
        self.assertEqual(BASE+PANEL+'\n',(D/'burn.kql').read_text())
        self.assertEqual(replay(),(D/'burn.replay.kql').read_text())
        self.assertNotIn('"',replay())
        self.assertNotIn('\n',replay())
        for s in docs['burn.signals.json']+docs['burn.alerts.json']:
            self.assertTrue(s['query'].startswith(BASE))
        for p in docs['grafana.burn.json']['panels']:
            self.assertTrue(p['targets'][0]['azureLogAnalytics']['query'].startswith(BASE))
        body=(D/'health.burn.bicep').read_text()
        self.assertIn("impact: 'Suppressed'",body)
        self.assertIn('param exercise bool = false',body)
        self.assertNotIn('actionGroups',body)
        self.assertNotIn('autoMitigate',body)
        self.assertIn('resolveConfiguration',body)
        self.assertEqual(docs['grafana.burn.json']['tags'],docs['grafana.burn.v2.json']['spec']['tags'])
        self.assertIn('T0 + 35m',replay())
        with patch.dict('os.environ',BURN_ID='dcr-'+'1'*32,BURN_ENDPOINT='https://invalid.example'):
            with self.assertRaises(ValueError):
                destination()
