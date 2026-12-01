variable "resource_group_name" {
  type = string
}

variable "location" {
  type = string
}

variable "prefix" {
  type = string
}

variable "storage_account" {
  type = object({
    id                        = string
    name                      = string
    primary_access_key        = string
    primary_connection_string = string
  })
  sensitive = true
}

variable "raw_container_name" {
  type = string
}

variable "application_insights_connection_string" {
  type      = string
  sensitive = true
}

variable "tags" {
  type    = map(string)
  default = {}
}
