targetScope = 'resourceGroup'

@minLength(4)
param workspaceName string

resource workspace 'Microsoft.OperationalInsights/workspaces@2023-09-01' existing = {
  name: workspaceName
}

var source = string(loadJsonContent('grafana.business.v2.json').spec)
var content = replace(replace(source, '\${SUBSCRIPTION}', subscription().subscriptionId), '\${WORKSPACE_ID}', workspace.id)

resource dashboard 'Microsoft.Dashboard/dashboards@2025-09-01-preview' = {
  name: 'aarm-m03-eshop-business-lab01'
  location: 'westeurope'
  properties: {}
}
resource definition 'Microsoft.Dashboard/dashboards/dashboardDefinitions@2025-09-01-preview' = {
  parent: dashboard
  name: 'default'
  properties: {
    serializedData: content
  }
}
