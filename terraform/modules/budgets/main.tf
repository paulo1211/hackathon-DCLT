resource "aws_budgets_budget" "monthly" {
  name         = var.name
  budget_type  = "COST"
  limit_amount = tostring(var.monthly_limit_usd)
  limit_unit   = "USD"
  time_unit    = "MONTHLY"

  # A tag só entra no filtro depois de ativada como cost allocation tag no Billing.
  cost_filter {
    name   = "TagKeyValue"
    values = ["user:${var.cost_filter_tag.key}$${var.cost_filter_tag.value}"]
  }

  dynamic "notification" {
    for_each = [50, 80, 100]
    content {
      comparison_operator        = "GREATER_THAN"
      threshold                  = notification.value
      threshold_type             = "PERCENTAGE"
      notification_type          = "ACTUAL"
      subscriber_email_addresses = var.notification_emails
    }
  }

  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 100
    threshold_type             = "PERCENTAGE"
    notification_type          = "FORECASTED"
    subscriber_email_addresses = var.notification_emails
  }
}

# A AWS só aceita ativar uma tag depois que ela aparece nos dados de custo,
# o que leva até 24 h após o primeiro apply.
resource "aws_ce_cost_allocation_tag" "this" {
  for_each = var.activate_cost_allocation_tags ? toset(["Project", "Environment", "CostCenter", "Service"]) : toset([])
  tag_key  = each.key
  status   = "Active"
}
