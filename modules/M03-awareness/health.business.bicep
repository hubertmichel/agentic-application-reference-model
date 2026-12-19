targetScope = 'resourceGroup'

@minLength(4)
param workspaceName string
@minLength(1)
param authenticationSetting string
param propagateToRoot bool = false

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
    displayName: 'Catalogue · produit et prix'
    impact: propagateToRoot ? 'Standard' : 'Suppressed'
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
            queryText: '${loadTextContent('business.kql')}| project Score'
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

resource link 'Microsoft.CloudHealth/healthmodels/relationships@2026-11-01' = {
  parent: model
  name: 'aarm-link-catalog-synthetic'
  properties: {
    parentEntityName: model.name
    childEntityName: business.name
  }
}
