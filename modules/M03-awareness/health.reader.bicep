targetScope = 'resourceGroup'

resource model 'Microsoft.CloudHealth/healthmodels@2026-11-01' existing = {
  name: 'hm-aarm-m03-weu-lab01'
}

var apps = loadJsonContent('health.apps.json')
var reader = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', 'acdd72a7-3385-48ef-bd42-f606fba81ae7')

resource targets 'Microsoft.App/containerApps@2024-03-01' existing = [for app in apps: {
  name: app.name
}]

resource assignments 'Microsoft.Authorization/roleAssignments@2022-04-01' = [for (app, i) in apps: {
  scope: targets[i]
  name: guid(targets[i].id, model.id, reader)
  properties: {
    principalId: model.identity.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: reader
  }
}]
