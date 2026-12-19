targetScope = 'resourceGroup'

@minLength(4)
param workspaceName string
@minLength(1)
param authenticationSetting string
@allowed([
  'restore'
  'simulate'
])
param phase string = 'restore'
param started string = utcNow('yyyy-MM-ddTHH:mm:ssZ')

var exercise = phase == 'simulate'
var fixture = replace(trim(loadTextContent('rehearsal.kql')), '__START__', started)
var live = loadTextContent('business.kql')
var query = exercise ? replace(live, 'AarmCatalog_CL', fixture) : live
var original = string(loadJsonContent('grafana.business.v2.json').spec)
var demo = replace(replace(original, 'AarmCatalog_CL', fixture), 'Santé du catalogue', 'SIMULATION · Catalogue')


resource workspace 'Microsoft.OperationalInsights/workspaces@2023-09-01' existing = {
  name: workspaceName
}
resource model 'Microsoft.CloudHealth/healthmodels@2026-11-01' existing = {
  name: 'hm-aarm-m03-weu-lab01'
}

resource business 'Microsoft.CloudHealth/healthmodels/entities@2026-11-01' = {
  parent: model
  name: 'aarm-catalog-synthetic'
  properties: {
    displayName: exercise ? 'SIMULATION · prix catalogue' : 'Catalogue · produit et prix'
    impact: exercise ? 'Standard' : 'Suppressed'
    canvasPosition: {
      x: 320
      y: 0
    }
    signalGroups: {
      azureLogAnalytics: {
        logAnalyticsWorkspaceResourceId: workspace.id
        authenticationSetting: authenticationSetting
        signals: [
          {
            name: 'aarm-catalog-experience'
            displayName: 'Résultat des cinq visites'
            signalKind: 'LogAnalyticsQuery'
            refreshInterval: 'PT5M'
            dataUnit: 'Count'
            queryText: '${query}| project Score'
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
}

var content = replace(replace(exercise ? demo : original, '\${SUBSCRIPTION}', subscription().subscriptionId), '\${WORKSPACE_ID}', workspace.id)

resource dashboard 'Microsoft.Dashboard/dashboards@2025-09-01-preview' existing = {
  name: 'aarm-m03-eshop-business-lab01'
}
resource definition 'Microsoft.Dashboard/dashboards/dashboardDefinitions@2025-09-01-preview' = {
  parent: dashboard
  name: 'default'
  properties: {
    serializedData: content
  }
}
