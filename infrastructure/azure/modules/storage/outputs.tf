output "storage_account" {
  value       = azurerm_storage_account.main
  description = "Das komplette Storage Account Objekt"
  sensitive   = true
}

output "storage_account_name" {
  value       = azurerm_storage_account.main.name
  description = "Name des Storage Accounts"
}

output "storage_account_primary_connection_string" {
  value       = azurerm_storage_account.main.primary_connection_string
  description = "Primärer Connection String"
  sensitive   = true
}

output "raw_container_name" {
  value       = azurerm_storage_container.raw.name
  description = "Name des raw Containers"
}

output "raw_container_url" {
  value       = "https://${azurerm_storage_account.main.name}.blob.core.windows.net/${azurerm_storage_container.raw.name}"
  description = "Base URL of the private raw container"
}

output "code_container_name" {
  value       = azurerm_storage_container.code.name
  description = "Name des code Containers"
}
