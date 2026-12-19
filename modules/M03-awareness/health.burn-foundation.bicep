targetScope = 'resourceGroup'

@minLength(4)
param workspaceName string

module store 'health.burn-store.bicep' = {
  name: 'aarm-m0312-store'
  params: {
    workspaceName: workspaceName
  }
}

module access 'health.table-access.bicep' = {
  name: 'aarm-m0312-access'
  params: {
    workspaceName: workspaceName
    profile: 'burn'
  }
  dependsOn: [ store ]
}
