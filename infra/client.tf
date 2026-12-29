variable "verify_route" {
  type        = bool
  default     = false
  description = "Include an ingress-free client for the controlled HTTPS exercise."
  validation {
    condition     = !var.verify_route || (var.stage == "app" && !var.simulate_failure)
    error_message = "Use the client only with a healthy application configuration."
  }
}

resource "azurerm_container_app" "client" {
  count                        = var.verify_route ? 1 : 0
  name                         = "check-${var.lab_code}-lab"
  resource_group_name          = azurerm_resource_group.lab.name
  container_app_environment_id = azapi_resource.environment.id
  revision_mode                = "Single"
  workload_profile_name        = "Consumption"

  identity {
    type         = "UserAssigned"
    identity_ids = [azurerm_user_assigned_identity.pull.id]
  }

  registry {
    server   = azurerm_container_registry.lab.login_server
    identity = azurerm_user_assigned_identity.pull.id
  }

  template {
    min_replicas = 1
    max_replicas = 1
    container {
      name    = "client"
      image   = "${azurerm_container_registry.lab.login_server}/readiness-lab@${var.image_digest}"
      cpu     = 0.25
      memory  = "0.5Gi"
      command = ["python", "-c", "import time; time.sleep(7200)"]
    }
  }
}
