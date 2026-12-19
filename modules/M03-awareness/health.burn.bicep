targetScope = 'resourceGroup'

@minLength(4)
param workspaceName string
@minLength(1)
param authenticationSetting string
@description('Temporary payment exercise. Restore false after the lab.')
param exercise bool = false
param anchor string = utcNow()
var rehearsal = replace(loadTextContent('burn.replay.kql'), 'ANCHOR', string(dateTimeToEpoch(anchor)))
var marker = '| summarize arg_max'
var prefix = exercise ? '${rehearsal} ${marker}' : marker
var rules = loadJsonContent('burn.alerts.json')
var journeys = loadJsonContent('burn.signals.json')

resource workspace 'Microsoft.OperationalInsights/workspaces@2023-09-01' existing = {
  name: workspaceName
}
resource model 'Microsoft.CloudHealth/healthmodels@2026-11-01' existing = {
  name: 'hm-aarm-m03-weu-lab01'
}

resource business 'Microsoft.CloudHealth/healthmodels/entities@2026-11-01' = [for (j, i) in journeys: {
  parent: model
  name: 'aarm-${j.id}-burn'
  properties: {
    displayName: j.title
    impact: 'Suppressed'
    canvasPosition: {
      x: 320 + 320 * i
      y: 2400
    }
    signalGroups: {
      azureLogAnalytics: {
        logAnalyticsWorkspaceResourceId: workspace.id
        authenticationSetting: authenticationSetting
        signals: [
          {
            name: 'aarm-${j.id}-rate'
            displayName: j.check
            signalKind: 'LogAnalyticsQuery'
            refreshInterval: 'PT5M'
            dataUnit: 'Count'
            queryText: replace(j.query, marker, prefix)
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

var source = string(loadJsonContent('grafana.burn.v2.json').spec)
var content = replace(replace(source, '\${SUBSCRIPTION}', subscription().subscriptionId), '\${WORKSPACE_ID}', workspace.id)

resource dashboard 'Microsoft.Dashboard/dashboards@2025-09-01-preview' = {
  name: 'aarm-m03-eshop-burn-lab01'
  location: 'westeurope'
  properties: {}
}
resource definition 'Microsoft.Dashboard/dashboards/dashboardDefinitions@2025-09-01-preview' = {
  parent: dashboard
  name: 'default'
  properties: {
    serializedData: replace(content, marker, prefix)
  }
}

resource alerts 'Microsoft.Insights/scheduledQueryRules@2023-12-01' = [for r in rules: {
  name: 'aarm-m03-burn-${r.id}-lab01'
  location: 'westeurope'
  kind: 'LogAlert'
  properties: {
    displayName: 'AARM lab01 · ${exercise ? 'SIMULATION' : 'Burn rate'} · ${r.id}'
    description: 'M03.12 lab01 · ${exercise ? 'SIMULATION KQL temporaire' : 'Mesures du registre'} · sans notification'
    enabled: true
    severity: r.level
    evaluationFrequency: 'PT5M'
    windowSize: 'PT15M'
    scopes: [ workspace.id ]
    autoMitigate: true
    resolveConfiguration: {
      autoResolved: true
      timeToResolve: 'PT5M'
    }
    criteria: {
      allOf: [
        {
          query: replace(r.query, marker, prefix)
          timeAggregation: 'Count'
          operator: 'GreaterThan'
          threshold: 0
          dimensions: [for field in ['Journey', 'Objective']: {
            name: field
            operator: 'Include'
            values: [ '*' ]
          }]
          failingPeriods: {
            numberOfEvaluationPeriods: 1
            minFailingPeriodsToAlert: 1
          }
        }
      ]
    }
  }
}]
