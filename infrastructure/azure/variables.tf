variable "resource_group_name" {
  description = "Name der Azure Resource Group"
  type        = string
  default     = "rg-market-intelligence-austria"
}

variable "location" {
  description = "Azure Region"
  type        = string
  default     = "westeurope"
}

variable "project_name" {
  description = "Projektpräfix für alle Ressourcen"
  type        = string
  default     = "mktintat"
}

variable "environment" {
  description = "Umgebung: dev, staging, prod"
  type        = string
  default     = "dev"
}

variable "storage_account_name" {
  description = "Global eindeutiger Name des Storage Accounts (nur Kleinbuchstaben und Zahlen, 3-24 Zeichen)"
  type        = string
}
