targetScope = 'resourceGroup'

@minLength(4)
param workspaceName string
@minLength(1)
param authenticationSetting string
var journeys = loadJsonContent('slo.signals.json')

resource workspace 'Microsoft.OperationalInsights/workspaces@2023-09-01' existing = {
  name: workspaceName
}
resource model 'Microsoft.CloudHealth/healthmodels@2026-11-01' existing = {
  name: 'hm-aarm-m03-weu-lab01'
}

resource business 'Microsoft.CloudHealth/healthmodels/entities@2026-11-01' = [for (j, i) in journeys: {
  parent: model
  name: 'aarm-${j.id}-slo'
  properties: {
    displayName: j.title
    impact: 'Suppressed'
    canvasPosition: {
      x: 320 + 320 * i
      y: 1920
    }
    signalGroups: {
      azureLogAnalytics: {
        logAnalyticsWorkspaceResourceId: workspace.id
        authenticationSetting: authenticationSetting
        signals: [
          {
            name: 'aarm-${j.id}-budget'
            displayName: j.check
            signalKind: 'LogAnalyticsQuery'
            refreshInterval: 'PT5M'
            dataUnit: 'Count'
            queryText: j.query
            valueColumnName: 'Score'
            evaluationRules: {
              degradedRule: {
                operator: 'GreaterThanOrEqual'
                threshold: 1
              }
              unhealthyRule: {
                operator: 'GreaterThanOrEqual'
                threshold: 2
              }
            }
          }
        ]
      }
    }
  }
}]

var source = string(loadJsonContent('grafana.slo.v2.json').spec)
var content = replace(replace(source, '\${SUBSCRIPTION}', subscription().subscriptionId), '\${WORKSPACE_ID}', workspace.id)

resource dashboard 'Microsoft.Dashboard/dashboards@2025-09-01-preview' = {
  name: 'aarm-m03-eshop-slo-lab01'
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
