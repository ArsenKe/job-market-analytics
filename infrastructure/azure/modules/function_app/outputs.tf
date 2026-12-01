output "function_app_name" {
  value       = azurerm_linux_function_app.main.name
  description = "Name der Function App"
}

output "default_hostname" {
  value       = azurerm_linux_function_app.main.default_hostname
  description = "Default Hostname"
}

output "function_app_id" {
  value       = azurerm_linux_function_app.main.id
  description = "Function App ID"
}
