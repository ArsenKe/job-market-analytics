resource "azurerm_service_plan" "main" {
  name                = "${var.prefix}-asp"
  resource_group_name = var.resource_group_name
  location            = var.location
  os_type             = "Linux"
  sku_name            = "Y1"
  tags                = var.tags
}

resource "azurerm_linux_function_app" "main" {
  name                = "${var.prefix}-func"
  resource_group_name = var.resource_group_name
  location            = var.location
  service_plan_id     = azurerm_service_plan.main.id

  storage_account_name       = var.storage_account.name
  storage_account_access_key = var.storage_account.primary_access_key
  https_only                 = true

  identity {
    type = "SystemAssigned"
  }

  site_config {
    application_stack {
      python_version = "3.11"
    }
  }

  app_settings = {
    FUNCTIONS_EXTENSION_VERSION           = "~4"
    FUNCTIONS_WORKER_RUNTIME               = "python"
    AzureWebJobsStorage                    = var.storage_account.primary_connection_string
    APPLICATIONINSIGHTS_CONNECTION_STRING = var.application_insights_connection_string
    SCM_DO_BUILD_DURING_DEPLOYMENT        = "true"
    STORAGE_ACCOUNT_NAME                   = var.storage_account.name
    RAW_CONTAINER_NAME                     = var.raw_container_name
    AMS_JOBS_URL                           = ""
    STATISTIK_POPULATION_URL               = "https://data.statistik.gv.at/data/OGD_f1197_Bev_Jahresdurchschn_1_BevKernach_Geschl_Bundeslaender.csv"
    STATISTIK_IT_EMPLOYMENT_URL            = ""
    STATISTIK_INCOME_URL                   = ""
  }

  tags = var.tags
}

resource "azurerm_role_assignment" "raw_blob_contributor" {
  scope                = "${var.storage_account.id}/blobServices/default/containers/${var.raw_container_name}"
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = azurerm_linux_function_app.main.identity[0].principal_id
}
