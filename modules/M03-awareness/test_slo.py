import json
import unittest
from slo import budget, evaluate, pilot, D
from slo_demo import END, sample


class TestSlo(unittest.TestCase):
    def test_budget(self):
        self.assertIsNone(budget(0,0,9990))
        self.assertEqual(budget(1999,1997,9990)['remaining'], -1)
        self.assertTrue(budget(1000,999,9990)['met'])
        self.assertFalse(budget(1000,998,9990)['met'])
        self.assertEqual(budget(10000,9950,9950)['consumedPct'],100)
        for args in [(1,2,9000),(0,0,10000),(1,True,9990)]:
            with self.assertRaises(ValueError):
                budget(*args)

    def test_window(self):
        data = sample()
        r = evaluate(data, END)
        self.assertIsNone(r['catalog']['completion'])
        for key, left in [('completion',2),('timely',20)]:
            self.assertEqual(r['payment'][key]['remaining'],left)
            self.assertEqual(r['payment'][key]['consumedPct'],80)
        for i, ms in enumerate([120000,120001,180000,180001],80):
            data['starts'][i]['ms'] = ms
        data['starts'][84]['outcome']='failure'
        data['starts'].append(dict(data['starts'][0],started=END))
        r = evaluate(data, END)['payment']
        self.assertEqual((r['completion']['bad'],r['timely']['bad']), (10,84))

    def test_no_verdict(self):
        data = sample()
        for change in ['missing','unknown','days','volume']:
            if change=='missing':
                data['starts'].pop()
            elif change=='unknown':
                data['expected']['payment']=9999
                data['starts'][0]['outcome']='unknown'
            else:
                data=sample()
                data['starts']=data['starts'][:1000] if change=='days' else data['starts'][::20]
                data['expected']['payment']=len(data['starts'])
            r=evaluate(data,END)['payment']
            self.assertIsNone(r['completion'])
            self.assertEqual(r['timely'] is not None,change=='volume')

    def test_reject(self):
        for key, value in [('version','old'),('asOf','2026-12-19T00:02:59Z')]:
            with self.assertRaises(ValueError):
                evaluate(dict(sample(),**{key:value}), END)
        for patch in [dict(attempt='demo-1'),dict(ms=-1),dict(ms=None,outcome='success'),
                      dict(started='2026-12-01'),dict(outcome='paid')]:
            data=sample()
            data['starts'][0].update(patch)
            with self.assertRaises(ValueError):
                evaluate(data,END)

    def test_partial_and_integral(self):
        data = sample()
        data['starts'][0]['outcome']='unknown'
        r=evaluate(data,END)['payment']
        self.assertIsNone(r['completion'])
        self.assertEqual((r['completionKnownBad'],r['timelyKnownBad']),(7,79))
        rows=json.loads((D/'transactions.observed.json').read_text())['rows']
        for field,value in [('Fast',0.5),('Started',5.0),('SlowestMs',True),('Succeeded',5.0)]:
            with self.assertRaises(ValueError):
                pilot(rows[:-1]+[dict(rows[-1],**{field:value})])

    def test_evidence(self):
        rows=json.loads((D/'transactions.observed.json').read_text())['rows']
        r=pilot(rows)
        self.assertEqual(r['payment']['timely'],[0,4])
        self.assertEqual(r['payment']['completion'],[5,5])
        self.assertTrue(all(v['windowVerdict'] is None for v in r.values()))
        with self.assertRaises(ValueError):
            pilot(rows[:-1])
