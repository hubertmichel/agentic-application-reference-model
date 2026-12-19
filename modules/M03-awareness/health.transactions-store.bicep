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
  { name: 'Journey', type: 'string' }
  { name: 'SlowestMs', type: 'int' }
]
resource table 'Microsoft.OperationalInsights/workspaces/tables@2023-09-01' = {
  parent: workspace
  name: 'AarmJourneys_CL'
  properties: {
    plan: 'Analytics'
    schema: {
      name: 'AarmJourneys_CL'
      columns: columns
    }
  }
}
resource rule 'Microsoft.Insights/dataCollectionRules@2024-03-11' = {
  name: 'dcr-aarm-journeys-lab01'
  location: 'westeurope'
  kind: 'Direct'
  properties: {
    streamDeclarations: {
      'Custom-AarmJourneys_CL': {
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
        streams: [ 'Custom-AarmJourneys_CL' ]
        destinations: [ 'lab01' ]
        transformKql: 'source'
        outputStream: 'Custom-AarmJourneys_CL'
      }
    ]
  }
  dependsOn: [ table ]
}
output ruleId string = rule.properties.immutableId
output ingestionEndpoint string = rule.properties.endpoints.logsIngestion

resource writer 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' existing = {
  name: 'id-aarm-catalog-lab01'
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

// Reader scope is managed only by health.table-access.bicep.
