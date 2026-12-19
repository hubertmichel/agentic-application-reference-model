"""Verify the portal export matches the compiled template and lab constraints."""
import json
from pathlib import Path


def check(doc):
    resources = doc['resources']
    assert len(resources) == 5
    types = {x['type']: x for x in resources}
    assert set(types) == {'Microsoft.App/agents', 'Microsoft.Authorization/roleAssignments',
                          'Microsoft.Insights/components', 'Microsoft.OperationalInsights/workspaces',
                          'Microsoft.ManagedIdentity/userAssignedIdentities'}
    assert not doc.get('outputs')
    assert doc['parameters'] == {'approvedSubscriptionId': {'type': 'string'}}
    assert all(r['condition'] == "[variables('scopeOk')]" for r in resources)
    v = doc['variables']
    assert v['lab'] == 'rg-aarm-m01-weu-lab01' and v['region'] == 'francecentral'
    assert v['scopeOk'] == ("[and(equals(toLower(resourceGroup().name), variables('lab')), "
                            "equals(toLower(subscription().subscriptionId), "
                            "toLower(parameters('approvedSubscriptionId'))))]")
    assert len(v['roles']) == 3 and set(v['roles']) == {
        'acdd72a7-3385-48ef-bd42-f606fba81ae7', '43d0d8ad-25c7-4714-9337-8ba259a9fe05',
        '73c42c96-874c-492b-b04d-ab87d138a893'}
    r = types['Microsoft.Authorization/roleAssignments']
    assert 'scope' not in r and 'userAssignedIdentities' in r['properties']['principalId']
    p = types['Microsoft.App/agents']['properties']
    assert set(p) == {'actionConfiguration','knowledgeGraphConfiguration','logConfiguration','upgradeChannel'}
    a = p['actionConfiguration']
    assert a['accessLevel'] == 'Low' and a['mode'] == 'Review'
    assert p['knowledgeGraphConfiguration']['managedResources'] == ['[resourceGroup().id]']
    assert a['identity'] == p['knowledgeGraphConfiguration']['identity']


if __name__ == '__main__':
    docs = []
    for name in ('portal/sre.json', 'compiled/sre.json'):
        doc = json.loads(Path(name).read_text())
        check(doc)
        doc.pop('metadata', None)
        docs.append(doc)
    assert docs[0] == docs[1]
