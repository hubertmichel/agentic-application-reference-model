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

resource mobileBff 'Microsoft.CloudHealth/healthmodels/entities@2026-11-01' = {
  parent: model
  name: 'aarm-mobile-bff'
  properties: {
    displayName: 'mobile-bff'
    impact: 'Suppressed'
    canvasPosition: {
      x: 320
      y: 340
    }
  }
}

resource webhooksclient 'Microsoft.CloudHealth/healthmodels/entities@2026-11-01' = {
  parent: model
  name: 'aarm-webhooksclient'
  properties: {
    displayName: 'webhooksclient'
    impact: 'Suppressed'
    canvasPosition: {
      x: 320
      y: 560
    }
  }
}

resource orderProcessor 'Microsoft.CloudHealth/healthmodels/entities@2026-11-01' = {
  parent: model
  name: 'aarm-order-processor'
  properties: {
    displayName: 'order-processor'
    impact: 'Suppressed'
    canvasPosition: {
      x: 320
      y: 780
    }
  }
}

resource paymentProcessor 'Microsoft.CloudHealth/healthmodels/entities@2026-11-01' = {
  parent: model
  name: 'aarm-payment-processor'
  properties: {
    displayName: 'payment-processor'
    impact: 'Suppressed'
    canvasPosition: {
      x: 320
      y: 1000
    }
  }
}

resource orderingApi 'Microsoft.CloudHealth/healthmodels/entities@2026-11-01' = {
  parent: model
  name: 'aarm-ordering-api'
  properties: {
    displayName: 'ordering-api'
    impact: 'Suppressed'
    canvasPosition: {
      x: 640
      y: 340
    }
  }
}

resource webhooksApi 'Microsoft.CloudHealth/healthmodels/entities@2026-11-01' = {
  parent: model
  name: 'aarm-webhooks-api'
  properties: {
    displayName: 'webhooks-api'
    impact: 'Suppressed'
    canvasPosition: {
      x: 640
      y: 560
    }
  }
}

resource basketApi 'Microsoft.CloudHealth/healthmodels/entities@2026-11-01' = {
  parent: model
  name: 'aarm-basket-api'
  properties: {
    displayName: 'basket-api'
    impact: 'Suppressed'
    canvasPosition: {
      x: 640
      y: 780
    }
  }
}

resource identityApi 'Microsoft.CloudHealth/healthmodels/entities@2026-11-01' = {
  parent: model
  name: 'aarm-identity-api'
  properties: {
    displayName: 'identity-api'
    impact: 'Suppressed'
    canvasPosition: {
      x: 960
      y: 440
    }
  }
}

resource redis 'Microsoft.CloudHealth/healthmodels/entities@2026-11-01' = {
  parent: model
  name: 'aarm-redis'
  properties: {
    displayName: 'redis'
    impact: 'Suppressed'
    canvasPosition: {
      x: 1280
      y: 780
    }
  }
}

resource eventbus 'Microsoft.CloudHealth/healthmodels/entities@2026-11-01' = {
  parent: model
  name: 'aarm-eventbus'
  properties: {
    displayName: 'eventbus'
    impact: 'Suppressed'
    canvasPosition: {
      x: 1280
      y: 1000
    }
  }
}

resource linkRootMobileBff 'Microsoft.CloudHealth/healthmodels/relationships@2026-11-01' = {
  parent: model
  name: 'aarm-link-root-mobile-bff'
  properties: {
    parentEntityName: rootEntityName
    childEntityName: mobileBff.name
  }
}

resource linkRootOrderProcessor 'Microsoft.CloudHealth/healthmodels/relationships@2026-11-01' = {
  parent: model
  name: 'aarm-link-root-order-processor'
  properties: {
    parentEntityName: rootEntityName
    childEntityName: orderProcessor.name
  }
}

resource linkRootPaymentProcessor 'Microsoft.CloudHealth/healthmodels/relationships@2026-11-01' = {
  parent: model
  name: 'aarm-link-root-payment-processor'
  properties: {
    parentEntityName: rootEntityName
    childEntityName: paymentProcessor.name
  }
}

resource linkRootWebhooksclient 'Microsoft.CloudHealth/healthmodels/relationships@2026-11-01' = {
  parent: model
  name: 'aarm-link-root-webhooksclient'
  properties: {
    parentEntityName: rootEntityName
    childEntityName: webhooksclient.name
  }
}

resource linkBasketApiToEventbus 'Microsoft.CloudHealth/healthmodels/relationships@2026-11-01' = {
  parent: model
  name: 'aarm-link-basket-api-to-eventbus'
  properties: {
    parentEntityName: basketApi.name
    childEntityName: eventbus.name
  }
}

resource linkBasketApiToIdentityApi 'Microsoft.CloudHealth/healthmodels/relationships@2026-11-01' = {
  parent: model
  name: 'aarm-link-basket-api-to-identity-api'
  properties: {
    parentEntityName: basketApi.name
    childEntityName: identityApi.name
  }
}

resource linkBasketApiToRedis 'Microsoft.CloudHealth/healthmodels/relationships@2026-11-01' = {
  parent: model
  name: 'aarm-link-basket-api-to-redis'
  properties: {
    parentEntityName: basketApi.name
    childEntityName: redis.name
  }
}

resource linkCatalogApiToEventbus 'Microsoft.CloudHealth/healthmodels/relationships@2026-11-01' = {
  parent: model
  name: 'aarm-link-catalog-api-to-eventbus'
  properties: {
    parentEntityName: catalogApi.name
    childEntityName: eventbus.name
  }
}

resource linkIdentityApiToPostgres 'Microsoft.CloudHealth/healthmodels/relationships@2026-11-01' = {
  parent: model
  name: 'aarm-link-identity-api-to-postgres'
  properties: {
    parentEntityName: identityApi.name
    childEntityName: postgres.name
  }
}

resource linkMobileBffToCatalogApi 'Microsoft.CloudHealth/healthmodels/relationships@2026-11-01' = {
  parent: model
  name: 'aarm-link-mobile-bff-to-catalog-api'
  properties: {
    parentEntityName: mobileBff.name
    childEntityName: catalogApi.name
  }
}

resource linkMobileBffToIdentityApi 'Microsoft.CloudHealth/healthmodels/relationships@2026-11-01' = {
  parent: model
  name: 'aarm-link-mobile-bff-to-identity-api'
  properties: {
    parentEntityName: mobileBff.name
    childEntityName: identityApi.name
  }
}

resource linkMobileBffToOrderingApi 'Microsoft.CloudHealth/healthmodels/relationships@2026-11-01' = {
  parent: model
  name: 'aarm-link-mobile-bff-to-ordering-api'
  properties: {
    parentEntityName: mobileBff.name
    childEntityName: orderingApi.name
  }
}

resource linkOrderProcessorToEventbus 'Microsoft.CloudHealth/healthmodels/relationships@2026-11-01' = {
  parent: model
  name: 'aarm-link-order-processor-to-eventbus'
  properties: {
    parentEntityName: orderProcessor.name
    childEntityName: eventbus.name
  }
}

resource linkOrderProcessorToPostgres 'Microsoft.CloudHealth/healthmodels/relationships@2026-11-01' = {
  parent: model
  name: 'aarm-link-order-processor-to-postgres'
  properties: {
    parentEntityName: orderProcessor.name
    childEntityName: postgres.name
  }
}

resource linkOrderingApiToEventbus 'Microsoft.CloudHealth/healthmodels/relationships@2026-11-01' = {
  parent: model
  name: 'aarm-link-ordering-api-to-eventbus'
  properties: {
    parentEntityName: orderingApi.name
    childEntityName: eventbus.name
  }
}

resource linkOrderingApiToIdentityApi 'Microsoft.CloudHealth/healthmodels/relationships@2026-11-01' = {
  parent: model
  name: 'aarm-link-ordering-api-to-identity-api'
  properties: {
    parentEntityName: orderingApi.name
    childEntityName: identityApi.name
  }
}

resource linkOrderingApiToPostgres 'Microsoft.CloudHealth/healthmodels/relationships@2026-11-01' = {
  parent: model
  name: 'aarm-link-ordering-api-to-postgres'
  properties: {
    parentEntityName: orderingApi.name
    childEntityName: postgres.name
  }
}

resource linkPaymentProcessorToEventbus 'Microsoft.CloudHealth/healthmodels/relationships@2026-11-01' = {
  parent: model
  name: 'aarm-link-payment-processor-to-eventbus'
  properties: {
    parentEntityName: paymentProcessor.name
    childEntityName: eventbus.name
  }
}

resource linkWebappToBasketApi 'Microsoft.CloudHealth/healthmodels/relationships@2026-11-01' = {
  parent: model
  name: 'aarm-link-webapp-to-basket-api'
  properties: {
    parentEntityName: webapp.name
    childEntityName: basketApi.name
  }
}

resource linkWebappToEventbus 'Microsoft.CloudHealth/healthmodels/relationships@2026-11-01' = {
  parent: model
  name: 'aarm-link-webapp-to-eventbus'
  properties: {
    parentEntityName: webapp.name
    childEntityName: eventbus.name
  }
}

resource linkWebappToIdentityApi 'Microsoft.CloudHealth/healthmodels/relationships@2026-11-01' = {
  parent: model
  name: 'aarm-link-webapp-to-identity-api'
  properties: {
    parentEntityName: webapp.name
    childEntityName: identityApi.name
  }
}

resource linkWebappToOrderingApi 'Microsoft.CloudHealth/healthmodels/relationships@2026-11-01' = {
  parent: model
  name: 'aarm-link-webapp-to-ordering-api'
  properties: {
    parentEntityName: webapp.name
    childEntityName: orderingApi.name
  }
}

resource linkWebhooksApiToEventbus 'Microsoft.CloudHealth/healthmodels/relationships@2026-11-01' = {
  parent: model
  name: 'aarm-link-webhooks-api-to-eventbus'
  properties: {
    parentEntityName: webhooksApi.name
    childEntityName: eventbus.name
  }
}

resource linkWebhooksApiToIdentityApi 'Microsoft.CloudHealth/healthmodels/relationships@2026-11-01' = {
  parent: model
  name: 'aarm-link-webhooks-api-to-identity-api'
  properties: {
    parentEntityName: webhooksApi.name
    childEntityName: identityApi.name
  }
}

resource linkWebhooksApiToPostgres 'Microsoft.CloudHealth/healthmodels/relationships@2026-11-01' = {
  parent: model
  name: 'aarm-link-webhooks-api-to-postgres'
  properties: {
    parentEntityName: webhooksApi.name
    childEntityName: postgres.name
  }
}

resource linkWebhooksclientToIdentityApi 'Microsoft.CloudHealth/healthmodels/relationships@2026-11-01' = {
  parent: model
  name: 'aarm-link-webhooksclient-to-identity-api'
  properties: {
    parentEntityName: webhooksclient.name
    childEntityName: identityApi.name
  }
}

resource linkWebhooksclientToWebhooksApi 'Microsoft.CloudHealth/healthmodels/relationships@2026-11-01' = {
  parent: model
  name: 'aarm-link-webhooksclient-to-webhooks-api'
  properties: {
    parentEntityName: webhooksclient.name
    childEntityName: webhooksApi.name
  }
}
