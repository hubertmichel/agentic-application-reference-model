import json
from unittest import TestCase
from unittest.mock import patch
import transactions as tx
from transactions_views import generate, D


class Transactions(TestCase):
    def test_isolation(self):
        for name,obj in generate().items():
            self.assertEqual(json.loads((D/name).read_text()),obj)
            text=json.dumps(obj)
            self.assertEqual(text.count('AarmCatalog_CL'),1)
            self.assertEqual(text.count('AarmJourneys_CL'),5)
        store=(D/'health.transactions-store.bicep').read_text()
        self.assertIn("scope: rule",store)
        self.assertNotIn('conditionVersion',store)
        store=(D/'health.table-access.bicep').read_text()
        self.assertIn("StringEquals 'AarmJourneys_CL'",store)
        self.assertIn("guid(workspace.id, health.id, reader, 'AarmCatalog_CL')",store)
        self.assertIn("StringEquals 'AarmCatalog_CL'",store)
        self.assertEqual(store.count('StringEquals'),10)
        self.assertNotIn('federatedIdentityCredentials',store)
        self.assertIn("impact: 'Suppressed'",(D/'health.transactions.bicep').read_text())

    def test_reducer(self):
        from journey_events import reduce_batch
        now=tx.datetime.now(tx.timezone.utc)
        data=[dict(attempt=i,when=now.isoformat(),ms=100+i,evidence=dict(authenticated=True,expectedAccount=True)) for i in range(1,6)]
        self.assertEqual(reduce_batch('identity',data,now)['SlowestMs'],105)

    def test_only_one_new_order(self):
        old={'A':('$199.99','paid')}
        self.assertEqual(tx.new_order(old,{**old,'B':('$199.99','submitted')}),'B')
        for bad in [old,{},dict(old,B=('$399.98','paid')),dict(old,B=('$199.99','paid'),C=('$199.99','paid'))]:
            with self.assertRaises(ValueError):
                tx.new_order(old,bad)

    def test_unrelated_paid_is_not_confirmation(self):
        results={'payment':[]}
        with patch.object(tx,'history',return_value={'X':(tx.PRICE,'paid'),'Y':(tx.PRICE,'submitted')}),patch.object(tx.time,'sleep',side_effect=TimeoutError):
            with self.assertRaises(TimeoutError):
                tx.payments(None,None,{'Y':0},results)
        self.assertFalse(results['payment'])
        with patch.object(tx,'history',return_value={'Y':(tx.PRICE,'paid')}):
            tx.payments(None,None,{'Y':tx.time.monotonic()},results)
        self.assertTrue(results['payment'][0][0])

    def test_coverage(self):
        r={j['id']:[(True,j['budgetMs'])]*5 for j in tx.SPECS}
        r['payment']=[(True,65000)]*5
        a=tx.aggregate(r,'now')
        self.assertEqual([x['Fast'] for x in a],[5,5,5,5,0])
        self.assertEqual(a[-1]['Succeeded'],5)
        r['payment'].pop()
        self.assertEqual(len(tx.aggregate(r,'now')),4)
        self.assertEqual(set(a[0]),{'Journey','TimeGenerated','Started','Succeeded','Fast','SlowestMs'})

    def test_guards(self):
        for u in ['http://webapp.x.westeurope.azurecontainerapps.io','https://shop.invalid','https://webapp.x.westeurope.azurecontainerapps.io/path']:
            with self.assertRaises(ValueError):
                tx.origin(u)
        with patch.dict(tx.os.environ,JOURNEYS_ID='dcr-'+'a'*32,JOURNEYS_ENDPOINT='https://invalid.example'):
            with self.assertRaises(ValueError):
                tx.destination()
