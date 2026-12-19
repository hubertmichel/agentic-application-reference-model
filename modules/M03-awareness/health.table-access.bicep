targetScope = 'resourceGroup'

@minLength(4)
param workspaceName string

resource workspace 'Microsoft.OperationalInsights/workspaces@2023-09-01' existing = {
  name: workspaceName
}

@allowed([
  'catalog'
  'journeys'
  'slo'
  'burn'
])
param profile string

resource health 'Microsoft.CloudHealth/healthmodels@2026-11-01' existing = {
  name: 'hm-aarm-m03-weu-lab01'
}
var reader = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '3b03c2da-16b3-4a49-8834-0f8130efdd3b')
var catalog = '''
(!(ActionMatches{'Microsoft.OperationalInsights/workspaces/tables/data/read'}) OR (@Resource[Microsoft.OperationalInsights/workspaces/tables:name] StringEquals 'AarmCatalog_CL'))
'''
var journeys = '''
(!(ActionMatches{'Microsoft.OperationalInsights/workspaces/tables/data/read'}) OR (@Resource[Microsoft.OperationalInsights/workspaces/tables:name] StringEquals 'AarmCatalog_CL') OR (@Resource[Microsoft.OperationalInsights/workspaces/tables:name] StringEquals 'AarmJourneys_CL'))
'''
var slo = '''
(!(ActionMatches{'Microsoft.OperationalInsights/workspaces/tables/data/read'}) OR (@Resource[Microsoft.OperationalInsights/workspaces/tables:name] StringEquals 'AarmCatalog_CL') OR (@Resource[Microsoft.OperationalInsights/workspaces/tables:name] StringEquals 'AarmJourneys_CL') OR (@Resource[Microsoft.OperationalInsights/workspaces/tables:name] StringEquals 'AarmSlo_CL'))
'''

var burn = '''
(!(ActionMatches{'Microsoft.OperationalInsights/workspaces/tables/data/read'}) OR (@Resource[Microsoft.OperationalInsights/workspaces/tables:name] StringEquals 'AarmCatalog_CL') OR (@Resource[Microsoft.OperationalInsights/workspaces/tables:name] StringEquals 'AarmJourneys_CL') OR (@Resource[Microsoft.OperationalInsights/workspaces/tables:name] StringEquals 'AarmSlo_CL') OR (@Resource[Microsoft.OperationalInsights/workspaces/tables:name] StringEquals 'AarmBurn_CL'))
'''

resource query 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  // Same assignment as M03.6. A second assignment with the same role, principal and scope conflicts.
  name: guid(workspace.id, health.id, reader, 'AarmCatalog_CL')
  scope: workspace
  properties: {
    roleDefinitionId: reader
    principalId: health.identity.principalId
    principalType: 'ServicePrincipal'
    conditionVersion: '2.0'
    condition: profile == 'burn' ? burn : (profile == 'slo' ? slo : (profile == 'journeys' ? journeys : catalog))
  }
}
