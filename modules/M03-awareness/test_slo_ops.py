import json
import tempfile
import unittest
from unittest.mock import patch, Mock
from datetime import timedelta
from pathlib import Path
from slo import utc, D
from slo_demo import sample, END
from slo_ops import snapshots, reconcile, Journal
from slo_publish import destination
from slo_views import generate, columns
from slo_probe import follow
import transactions as tx


class Operations(unittest.TestCase):
    def test_synthetic(self):
        ledger=sample()
        rows=snapshots(ledger,END)
        self.assertEqual(len(rows),5)
        for row in rows:
            self.assertFalse(set(row)-set(columns))
            self.assertNotIn('attempt',json.dumps(row))
        self.assertNotIn('Score',rows[0])
        payment=rows[-1]
        self.assertEqual(set(payment),set(columns))
        self.assertEqual((payment['Score'], payment['CompletionRemaining'], payment['TimelyRemaining']),(1,2,20))
        self.assertEqual(payment['TimelyBurn24h'],0)
        ledger['starts'][-1].update(outcome='timeout')
        r=snapshots(ledger,END)[-1]
        self.assertAlmostEqual(r['CompletionBurn24h'],1000/r['Starts24h'])
        ledger['starts'][-2].update(ms=180001)
        self.assertEqual(snapshots(ledger,END)[-1]['Score'],1)
        ledger['starts'][-3].update(ms=180001)
        self.assertEqual(snapshots(ledger,END)[-1]['Score'],2)
        ledger['starts'][0].update(outcome='unknown')
        r=snapshots(ledger,END)[-1]
        self.assertNotIn('Score',r)
        self.assertEqual(r['CompletionBad'],10)
        self.assertNotIn('CompletionSpent',r)

    def test_interruption(self):
        with tempfile.TemporaryDirectory() as folder:
            j=Journal(folder)
            j.start('identity')
            j.finish('success',1000)
            j.start('order')
            end=utc(json.loads((Path(folder)/'starts.ndjson').read_text().splitlines()[0])['started'])
            end=end.replace(hour=0,minute=0,second=0,microsecond=0)+timedelta(days=1)
            data=reconcile(folder,end,end+timedelta(minutes=4))
            self.assertEqual(data['expected']['order'],1)
            self.assertEqual(snapshots(data,end.isoformat())[3]['UnknownCount'],1)
            j.write('outcomes.ndjson',dict(attempt='unknown-id',outcome='success',ms=1))
            with self.assertRaises(ValueError):
                reconcile(folder,end,end)

    def test_watch(self):
        for state,ms,expected in [('paid',120000,'success'),('submitted',180000,'timeout'),
                                  ('paid',180001,'success'),('cancelled',7000,'failure')]:
            journal=Mock()
            with patch.object(tx,'history',return_value={'key':(tx.PRICE,state)}),patch.object(tx,'elapsed',return_value=ms):
                if expected=='failure':
                    with self.assertRaises(ValueError):
                        follow(None,None,'key',0,journal)
                else:
                    follow(None,None,'key',0,journal)
            journal.finish.assert_called_once_with(expected,ms)

    def test_generator(self):
        docs=generate()
        for name,doc in docs.items():
            self.assertEqual(json.loads((D/name).read_text()),doc)
        for i,s in enumerate(docs['slo.signals.json']):
            q=docs['grafana.slo.json']['panels'][i]['targets'][0]['azureLogAnalytics']['query']
            self.assertIn(s['query'].split('| where Score')[0].strip(),q)
            self.assertIn('WindowEnd == startofday',q)
        self.assertIn("impact: 'Suppressed'",(D/'health.slo.bicep').read_text())
        self.assertEqual((D/'health.slo-store.bicep').read_text().count('StringEquals'),3)
        with patch.dict('os.environ',SLO_ENDPOINT='https://invalid.example',SLO_ID='dcr-'+'a'*32):
            with self.assertRaises(ValueError):
                destination()
