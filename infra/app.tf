# Stage two requires an already pushed manifest and independently reviewed access.
resource "azurerm_container_app" "lab" {
  count                        = var.stage == "app" ? 1 : 0
  name                         = "app-${var.lab_code}-lab"
  resource_group_name          = azurerm_resource_group.lab.name
  container_app_environment_id = azurerm_container_app_environment.lab.id
  revision_mode                = "Single"
  workload_profile_name        = "Consumption"

  timeouts {
    update = "6m"
  }

  identity {
    type         = "UserAssigned"
    identity_ids = [azurerm_user_assigned_identity.pull.id]
  }

  registry {
    server   = azurerm_container_registry.lab.login_server
    identity = azurerm_user_assigned_identity.pull.id
  }

  ingress {
    external_enabled           = false
    allow_insecure_connections = false
    target_port                = 8000
    transport                  = "http"
    traffic_weight {
      latest_revision = true
      percentage      = 100
    }
  }

  template {
    min_replicas = 1
    max_replicas = 1
    container {
      name   = "api"
      image  = "${azurerm_container_registry.lab.login_server}/readiness-lab@${var.image_digest}"
      cpu    = 0.25
      memory = "0.5Gi"

      env {
        name  = "LAB_READY"
        value = var.simulate_failure ? "0" : "1"
      }

      readiness_probe {
        transport               = "HTTP"
        port                    = 8000
        path                    = "/health"
        initial_delay           = 5
        interval_seconds        = 10
        timeout                 = 2
        failure_count_threshold = 3
        success_count_threshold = 1
      }
    }
  }
}
