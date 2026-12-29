variable "lab_code" {
  description = "Fictional example: cedarpond84. Select a unique disposable code before use."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9]{5,12}$", var.lab_code))
    error_message = "Choose 6 to 13 lower-case letters and digits, starting with a letter."
  }
}

variable "region" {
  description = "Approved sandbox region."
  validation {
    condition     = var.region == "francecentral"
    error_message = "This exercise is scoped to France Central."
  }
  type     = string
  nullable = false
}

variable "stage" {
  type     = string
  nullable = false
  validation {
    condition     = contains(["foundation", "app"], var.stage)
    error_message = "Select foundation or app explicitly."
  }
}

variable "image_digest" {
  type        = string
  default     = null
  description = "Registry manifest digest for readiness-lab. Omit in foundation."
  validation {
    condition     = var.stage == "foundation" ? var.image_digest == null : can(regex("^sha256:[0-9a-f]{64}$", var.image_digest))
    error_message = "Supply a lowercase SHA-256 digest only in the app stage."
  }
}

variable "simulate_failure" {
  type     = bool
  default  = false
  nullable = false
  validation {
    condition     = !var.simulate_failure || var.stage == "app"
    error_message = "The exercise requires the app stage."
  }
}

resource "azurerm_resource_group" "lab" {
  name     = "rg-${var.lab_code}-lab"
  location = var.region
}

resource "azurerm_container_registry" "lab" {
  name                                         = "cr${var.lab_code}lab"
  resource_group_name                          = azurerm_resource_group.lab.name
  location                                     = azurerm_resource_group.lab.location
  sku                                          = "Basic"
  admin_enabled                                = false
  anonymous_pull_enabled                       = false
  azuread_authentication_as_arm_policy_enabled = true
  role_assignment_mode                         = "LegacyRegistryPermissions"
}

resource "azurerm_user_assigned_identity" "pull" {
  name                = "id-${var.lab_code}-pull"
  resource_group_name = azurerm_resource_group.lab.name
  location            = azurerm_resource_group.lab.location
}

resource "azurerm_log_analytics_workspace" "lab" {
  name                = "logs-${var.lab_code}-lab"
  resource_group_name = azurerm_resource_group.lab.name
  location            = azurerm_resource_group.lab.location
  sku                 = "PerGB2018"
  retention_in_days   = 30
}

# The locked AzureRM environment resource does not expose environmentMode.
resource "azapi_resource" "environment" {
  type      = "Microsoft.App/managedEnvironments@2026-07-01"
  name      = "env-${var.lab_code}-lab"
  parent_id = azurerm_resource_group.lab.id
  location  = azurerm_resource_group.lab.location
  body = {
    properties = {
      environmentMode = "WorkloadProfiles"
      workloadProfiles = [{
        name                = "Consumption"
        workloadProfileType = "Consumption"
      }]
      appLogsConfiguration = {
        destination = "log-analytics"
        logAnalyticsConfiguration = {
          customerId = azurerm_log_analytics_workspace.lab.workspace_id
        }
      }
    }
  }
  sensitive_body = {
    properties = {
      appLogsConfiguration = {
        logAnalyticsConfiguration = {
          sharedKey = azurerm_log_analytics_workspace.lab.primary_shared_key
        }
      }
    }
  }
  response_export_values = ["properties.defaultDomain", "properties.environmentMode"]
  timeouts {
    create = "12m"
    delete = "30m"
  }
}

output "login_server" {
  value = azurerm_container_registry.lab.login_server
}
