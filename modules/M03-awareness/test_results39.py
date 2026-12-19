import json
from pathlib import Path
import unittest
from transactions_views import SPECS

class Evidence(unittest.TestCase):
    def test_pilot(self):
        r=json.loads(Path(__file__).with_name('transactions.observed.json').read_text())
        self.assertEqual(len(r['rows']),5)
        self.assertEqual(len(r['states']),20)
        self.assertEqual(r['states']['hm-aarm-m03-weu-lab01'],'Healthy')
        self.assertEqual(len(r['grafana']),5)
        for spec,row,label in zip(SPECS,r['rows'],r['grafana']):
            self.assertEqual(row['Journey'],spec['id'])
            self.assertEqual(row['Started'],5)
            self.assertEqual(row['Succeeded'],5)
            self.assertEqual(row['Fast']==5,row['SlowestMs']<=spec['budgetMs'])
            expected='Healthy' if row['Fast']==5 else 'Degraded'
            self.assertEqual(r['states']['aarm-'+spec['id']+'-synthetic'],expected)
            self.assertEqual(label,{'Healthy':'Sain','Degraded':'Dégradé'}[expected])

    def test_ingestion(self):
        r=json.loads(Path(__file__).with_name('transactions.observed.json').read_text())
        self.assertEqual(sorted(r['logs']),sorted([[x[k] for k in ('Journey','Started','Succeeded','Fast','SlowestMs')] for x in r['rows']]))
        self.assertEqual(r['grafana'],['Sain']*4+['Dégradé'])
        self.assertEqual(sum(x['Succeeded'] for x in r['rows']),25)
        self.assertEqual(sum(x['Fast'] for x in r['rows']),20)
