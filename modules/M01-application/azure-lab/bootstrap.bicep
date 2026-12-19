// Candidate only; no automatic Azure execution. Existing resource-group scope.
targetScope = 'resourceGroup'

@minLength(5)
@maxLength(50)
@description('Globally available, lowercase alphanumeric registry name, verified by the maintainer.')
param acrName string

var location = 'westeurope'
var labTags = {
  project: 'AARM-M01'
  purpose: 'short-lived-demo'
}
resource registry 'Microsoft.ContainerRegistry/registries@2025-11-01' = {
  name: acrName
  location: location
  tags: labTags
  sku: {
    name: 'Basic'
  }
  properties: {
    adminUserEnabled: false
    publicNetworkAccess: 'Enabled'
    roleAssignmentMode: 'LegacyRegistryPermissions'
  }
}
resource pullIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: 'id-aarm-m01-acrpull'
  location: location
  tags: labTags
}
resource logs 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: 'log-aarm-m01-weu-lab01'
  location: location
  tags: labTags
  properties: {
    sku: {
      name: 'PerGB2018'
    }
    retentionInDays: 30
    workspaceCapping: {
      dailyQuotaGb: 1
    }
  }
}
resource environment 'Microsoft.App/managedEnvironments@2024-03-01' = {
  name: 'cae-aarm-m01-weu-lab01'
  location: location
  tags: labTags
  properties: {
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: logs.properties.customerId
        sharedKey: logs.listKeys().primarySharedKey
      }
    }
    workloadProfiles: [
      {
        name: 'Consumption'
        workloadProfileType: 'Consumption'
      }
    ]
  }
}
// No role assignment, new resource group, admin password, or secret output.
// The owner wires AcrPull for pullIdentity at registry scope separately.
output registryName string = registry.name
output environmentName string = environment.name
output pullIdentityName string = pullIdentity.name
