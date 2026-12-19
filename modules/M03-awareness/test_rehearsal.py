import json
from pathlib import Path
import unittest

D = Path(__file__).parent


class Rehearsal(unittest.TestCase):
    def test_batch(self):
        batch = json.loads((D/'business.observed.json').read_text())['batches'][-1]
        self.assertEqual((batch['Succeeded'], batch['Fast']), (5, 5))
        batch.update(Succeeded=4, Fast=4)
        fixture = (D/'rehearsal.kql').read_text().strip()
        self.assertEqual(fixture, "print TimeGenerated=datetime(__START__), " +
                         ", ".join(f"{k}={batch[k]}" for k in
                                   ('Started','Succeeded','Fast','Http200','SlowestMs')))
        self.assertEqual(batch['Succeeded']/batch['Started'], 0.8)

    def test_shared_query(self):
        live = (D/'business.kql').read_text()
        self.assertIn('between (ago(15m) .. now())', live)
        self.assertIn('case(Succeeded == 0, 2, Fast < Started, 1, 0)', live)
        doc = json.loads((D/'grafana.business.v2.json').read_text())['spec']
        fixture = (D/'rehearsal.kql').read_text().strip().replace('__START__','2026-12-19T19:00:00Z')
        demo = json.dumps(doc).replace('AarmCatalog_CL',fixture)
        self.assertEqual(demo.count(fixture), 6)
        for panel in json.loads(demo)['elements'].values():
            q = panel['spec']['data']['spec']['queries'][0]['spec']['query']['spec']
            self.assertTrue(q['azureLogAnalytics']['query'].startswith(live.replace('AarmCatalog_CL',fixture)))

    def test_restore(self):
        code = (D/'health.rehearsal.bicep').read_text()
        self.assertIn("param phase string = 'restore'", code)
        self.assertIn("impact: exercise ? 'Standard' : 'Suppressed'", code)
        self.assertIn("exercise ? demo : original", code)
        self.assertIn("exercise ? replace(live, 'AarmCatalog_CL', fixture) : live", code)
        self.assertEqual(sum(l.startswith('resource ') and ' existing ' not in l for l in code.splitlines()),2)

    def test_observed_propagation(self):
        r = json.loads((D/'rehearsal.observed.json').read_text())
        self.assertTrue(r['simulation'])
        self.assertEqual(len(r['before']), 16)
        self.assertEqual(r['before'], r['after'])
        root, leaf = 'hm-aarm-m03-weu-lab01', 'aarm-catalog-synthetic'
        self.assertEqual(r['before'][leaf], 'Unknown')
        self.assertEqual(sum(v == 'Healthy' for v in r['before'].values()), 15)
        self.assertEqual(r['during'], {**r['before'], root:'Degraded', leaf:'Degraded'})
        self.assertEqual(r['grafana'][:5], ['Dégradé','80%','80%','5','1237 ms'])
        self.assertEqual(r['restoredPanels'], 6)
        self.assertEqual(r['impactAfter'], 'Suppressed')
