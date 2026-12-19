targetScope = 'resourceGroup'

@minLength(4)
param workspaceName string

resource workspace 'Microsoft.OperationalInsights/workspaces@2023-09-01' existing = {
  name: workspaceName
}

var columns = [
  { name: 'TimeGenerated', type: 'datetime' }
  { name: 'Started', type: 'int' }
  { name: 'Succeeded', type: 'int' }
  { name: 'Fast', type: 'int' }
  { name: 'Http200', type: 'int' }
  { name: 'SlowestMs', type: 'int' }
]
resource table 'Microsoft.OperationalInsights/workspaces/tables@2023-09-01' = {
  parent: workspace
  name: 'AarmCatalog_CL'
  properties: {
    plan: 'Analytics'
    schema: {
      name: 'AarmCatalog_CL'
      columns: columns
    }
  }
}
resource rule 'Microsoft.Insights/dataCollectionRules@2024-03-11' = {
  name: 'dcr-aarm-catalog-lab01'
  location: 'westeurope'
  kind: 'Direct'
  properties: {
    streamDeclarations: {
      'Custom-AarmCatalog_CL': {
        columns: columns
      }
    }
    destinations: {
      logAnalytics: [
        {
          name: 'lab01'
          workspaceResourceId: workspace.id
        }
      ]
    }
    dataFlows: [
      {
        streams: [ 'Custom-AarmCatalog_CL' ]
        destinations: [ 'lab01' ]
        transformKql: 'source'
        outputStream: 'Custom-AarmCatalog_CL'
      }
    ]
  }
  dependsOn: [ table ]
}
output ruleId string = rule.properties.immutableId
output ingestionEndpoint string = rule.properties.endpoints.logsIngestion

resource writer 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: 'id-aarm-catalog-lab01'
  location: 'westeurope'
}
resource github 'Microsoft.ManagedIdentity/userAssignedIdentities/federatedIdentityCredentials@2023-01-31' = {
  parent: writer
  name: 'github-m036'
  properties: {
    issuer: 'https://token.actions.githubusercontent.com'
    audiences: [ 'api://AzureADTokenExchange' ]
    subject: 'repo:hubertmichel@27852275/agentic-application-reference-model@1502451908:environment:aarm-m036-lab01'
  }
}

var publisher = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '3913510d-42f4-4e42-8a64-420c390055eb')
resource publish 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(rule.id, writer.id, publisher)
  scope: rule
  properties: {
    roleDefinitionId: publisher
    principalId: writer.properties.principalId
    principalType: 'ServicePrincipal'
  }
}

resource health 'Microsoft.CloudHealth/healthmodels@2026-11-01' existing = {
  name: 'hm-aarm-m03-weu-lab01'
}
var reader = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '3b03c2da-16b3-4a49-8834-0f8130efdd3b')
resource query 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(workspace.id, health.id, reader, 'AarmCatalog_CL')
  scope: workspace
  properties: {
    roleDefinitionId: reader
    principalId: health.identity.principalId
    principalType: 'ServicePrincipal'
    conditionVersion: '2.0'
    condition: '''
(!(ActionMatches{'Microsoft.OperationalInsights/workspaces/tables/data/read'}) OR (@Resource[Microsoft.OperationalInsights/workspaces/tables:name] StringEquals 'AarmCatalog_CL'))
'''
  }
  dependsOn: [ table ]
}
output clientId string = writer.properties.clientId
