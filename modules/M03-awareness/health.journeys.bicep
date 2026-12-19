targetScope = 'resourceGroup'

@minLength(4)
param workspaceName string
@minLength(1)
param authenticationSetting string
@allowed([
  'observe'
  'simulate'
])
param phase string = 'observe'
param started string = utcNow('yyyy-MM-ddTHH:mm:ssZ')

var demo = phase == 'simulate'
var journeys = loadJsonContent('journeys.json')
var queries = loadJsonContent('journeys.queries.json')


resource workspace 'Microsoft.OperationalInsights/workspaces@2023-09-01' existing = {
  name: workspaceName
}
resource model 'Microsoft.CloudHealth/healthmodels@2026-11-01' existing = {
  name: 'hm-aarm-m03-weu-lab01'
}

resource business 'Microsoft.CloudHealth/healthmodels/entities@2026-11-01' = [for (j, i) in journeys: {
  parent: model
  name: 'aarm-${j.id}-synthetic'
  properties: {
    displayName: demo ? 'SIM · ${j.title}' : j.title
    impact: 'Suppressed'
    canvasPosition: {
      x: 640 + 320 * i
      y: 0
    }
    signalGroups: {
      azureLogAnalytics: {
        logAnalyticsWorkspaceResourceId: workspace.id
        authenticationSetting: authenticationSetting
        signals: [
          {
            name: 'aarm-${j.id}-experience'
            displayName: j.check
            signalKind: 'LogAnalyticsQuery'
            refreshInterval: 'PT5M'
            dataUnit: 'Count'
            queryText: demo ? replace(queries[i].simulation, '__START__', started) : queries[i].live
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

resource link 'Microsoft.CloudHealth/healthmodels/relationships@2026-11-01' = [for (j, i) in journeys: {
  parent: model
  name: 'aarm-link-${j.id}-synthetic'
  properties: {
    parentEntityName: model.name
    childEntityName: business[i].name
  }
}]
 
var normal = loadJsonContent('grafana.journeys.v2.json').spec
var simulation = loadJsonContent('grafana.journeys.simulation.v2.json').spec
var source = demo ? replace(string(simulation), '__START__', started) : string(normal)
var content = replace(replace(source, '\${SUBSCRIPTION}', subscription().subscriptionId), '\${WORKSPACE_ID}', workspace.id)

resource dashboard 'Microsoft.Dashboard/dashboards@2025-09-01-preview' = {
  name: 'aarm-m03-eshop-journeys-lab01'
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
