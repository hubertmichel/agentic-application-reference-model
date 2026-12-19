targetScope = 'resourceGroup'

@description('Existing dedicated Azure Monitor health model in this resource group.')
@minLength(3)
param modelName string

@description('Technical name of its existing root entity, not its display label.')
@minLength(3)
param rootEntityName string

resource model 'Microsoft.CloudHealth/healthmodels@2026-11-01' existing = {
  name: modelName
}

// Suppress propagation to the root until catalog signals have been validated.
resource journey 'Microsoft.CloudHealth/healthmodels/entities@2026-11-01' = {
  parent: model
  name: 'aarm-catalog-journey'
  properties: {
    displayName: 'Catalogue eShop'
    impact: 'Suppressed'
    canvasPosition: {
      x: 320
      y: 120
    }
  }
}

resource webapp 'Microsoft.CloudHealth/healthmodels/entities@2026-11-01' = {
  parent: model
  name: 'aarm-webapp'
  properties: {
    displayName: 'webapp'
    impact: 'Standard'
    canvasPosition: {
      x: 640
      y: 120
    }
  }
}

resource catalogApi 'Microsoft.CloudHealth/healthmodels/entities@2026-11-01' = {
  parent: model
  name: 'aarm-catalog-api'
  properties: {
    displayName: 'catalog-api'
    impact: 'Standard'
    canvasPosition: {
      x: 960
      y: 120
    }
  }
}

resource postgres 'Microsoft.CloudHealth/healthmodels/entities@2026-11-01' = {
  parent: model
  name: 'aarm-postgres'
  properties: {
    displayName: 'postgres'
    impact: 'Standard'
    canvasPosition: {
      x: 1280
      y: 120
    }
  }
}

// Referencing entity names makes each relationship depend on its endpoints.
resource linkJourney 'Microsoft.CloudHealth/healthmodels/relationships@2026-11-01' = {
  parent: model
  name: 'aarm-link-catalog-journey'
  properties: {
    parentEntityName: rootEntityName
    childEntityName: journey.name
  }
}

resource linkWebapp 'Microsoft.CloudHealth/healthmodels/relationships@2026-11-01' = {
  parent: model
  name: 'aarm-link-webapp'
  properties: {
    parentEntityName: journey.name
    childEntityName: webapp.name
  }
}

resource linkCatalogApi 'Microsoft.CloudHealth/healthmodels/relationships@2026-11-01' = {
  parent: model
  name: 'aarm-link-catalog-api'
  properties: {
    parentEntityName: webapp.name
    childEntityName: catalogApi.name
  }
}

resource linkPostgres 'Microsoft.CloudHealth/healthmodels/relationships@2026-11-01' = {
  parent: model
  name: 'aarm-link-postgres'
  properties: {
    parentEntityName: catalogApi.name
    childEntityName: postgres.name
  }
}
