output "resource_group_name" {
  description = "Name der Resource Group"
  value       = azurerm_resource_group.main.name
}

output "storage_account_name" {
  description = "Name des Storage Accounts"
  value       = module.storage.storage_account_name
}

output "raw_container_url" {
  description = "URL of the private raw container"
  value       = module.storage.raw_container_url
}

output "function_app_name" {
  description = "Name der Function App"
  value       = module.function_app.function_app_name
}

output "function_app_default_hostname" {
  description = "Default Hostname der Function App"
  value       = module.function_app.default_hostname
}

output "application_insights_name" {
  description = "Name von Application Insights"
  value       = module.monitoring.application_insights_name
}
