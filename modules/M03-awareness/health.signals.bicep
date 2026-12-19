targetScope = 'resourceGroup'

@minLength(3)
@description('Technical authentication setting name on the existing health model.')
param authenticationSetting string

resource model 'Microsoft.CloudHealth/healthmodels@2026-11-01' existing = {
  name: 'hm-aarm-m03-weu-lab01'
}

var apps = loadJsonContent('health.apps.json')

resource entities 'Microsoft.CloudHealth/healthmodels/entities@2026-11-01' = [for app in apps: {
  parent: model
  name: 'aarm-${app.name}'
  properties: {
    displayName: app.name
    impact: app.impact
    canvasPosition: {
      x: app.x
      y: app.y
    }
    signalGroups: {
      azureResource: {
        azureResourceId: resourceId('Microsoft.App/containerApps', app.name)
        authenticationSetting: authenticationSetting
        resourceHealth: {
          enabled: 'Disabled'
        }
        signals: [
          {
            name: 'aarm-memory'
            displayName: 'Mémoire utilisée (%)'
            signalKind: 'AzureResourceMetric'
            metricNamespace: 'Microsoft.App/containerApps'
            metricName: 'MemoryPercentage'
            dataUnit: 'Percent'
            aggregationType: 'Average'
            timeGrain: 'PT1M'
            refreshInterval: 'PT1M'
            evaluationRules: {
              degradedRule: {
                operator: 'GreaterThanOrEqual'
                threshold: 80
              }
              unhealthyRule: {
                operator: 'GreaterThanOrEqual'
                threshold: 90
              }
            }
          }
        ]
      }
    }
  }
}]
