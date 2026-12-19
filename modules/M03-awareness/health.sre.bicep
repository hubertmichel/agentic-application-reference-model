targetScope = 'resourceGroup'

// Supply the full subscription ID from the independently approved private deployment context.
// A mismatch skips provisioning; never derive this parameter from the current CLI context.
param approvedSubscriptionId string
var lab = 'rg-aarm-m01-weu-lab01'
var region = 'francecentral'
var tags = { module: 'M03.14', environment: 'lab01' }
var scopeOk = toLower(resourceGroup().name) == lab && toLower(subscription().subscriptionId) == toLower(approvedSubscriptionId)
var roles = [
  'acdd72a7-3385-48ef-bd42-f606fba81ae7'
  '43d0d8ad-25c7-4714-9337-8ba259a9fe05'
  '73c42c96-874c-492b-b04d-ab87d138a893'
]

resource identity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = if (scopeOk) {
  name: 'id-aarm-sre-lab01'
  location: region
  tags: tags
}
resource logs 'Microsoft.OperationalInsights/workspaces@2023-09-01' = if (scopeOk) {
  name: 'log-aarm-sre-fc-lab01'
  location: region
  tags: tags
  properties: {
    sku: { name: 'PerGB2018' }
    retentionInDays: 30
  }
}
resource telemetry 'Microsoft.Insights/components@2020-02-02' = if (scopeOk) {
  name: 'appi-aarm-sre-lab01'
  kind: 'web'
  location: region
  tags: tags
  properties: {
    Application_Type: 'web'
    Request_Source: 'SreAgent'
    WorkspaceResourceId: logs.id
  }
}
resource readers 'Microsoft.Authorization/roleAssignments@2022-04-01' = [for role in roles: if (scopeOk) {
  name: guid(resourceGroup().id, identity.id, role)
  properties: {
    principalType: 'ServicePrincipal'
    principalId: identity!.properties.principalId
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', role)
  }
}]
resource agent 'Microsoft.App/agents@2026-01-01' = if (scopeOk) {
  name: 'aarm-sre-fc-lab01'
  location: region
  tags: tags
  identity: {
    type: 'SystemAssigned, UserAssigned'
    userAssignedIdentities: { '${identity.id}': {} }
  }
  properties: {
    actionConfiguration: {
      mode: 'Review'
      accessLevel: 'Low'
      identity: identity.id
    }
    knowledgeGraphConfiguration: {
      identity: identity.id
      managedResources: [resourceGroup().id]
    }
    logConfiguration: {
      applicationInsightsConfiguration: {
        appId: telemetry!.properties.AppId
        connectionString: telemetry!.properties.ConnectionString
      }
    }
    upgradeChannel: 'Stable'
  }
  dependsOn: [readers]
}
