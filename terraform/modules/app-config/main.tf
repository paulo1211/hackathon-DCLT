resource "kubernetes_namespace_v1" "app" {
  metadata {
    name = var.namespace
    labels = {
      "app.kubernetes.io/part-of"                  = "solidarytech"
      "pod-security.kubernetes.io/enforce"         = "restricted"
      "pod-security.kubernetes.io/enforce-version" = "latest"
      "pod-security.kubernetes.io/warn"            = "restricted"
    }
  }
}

resource "kubernetes_config_map_v1" "aws" {
  metadata {
    name      = "aws-resources"
    namespace = kubernetes_namespace_v1.app.metadata[0].name
  }

  data = merge({ AWS_REGION = var.region }, var.aws_settings)
}

resource "random_password" "db" {
  for_each = var.databases
  length   = 32
  special  = false
}

locals {
  database_urls = {
    for svc, db in var.databases :
    svc => "postgres://${db.user}:${random_password.db[svc].result}@${var.db_host}:${var.db_port}/${db.database}?sslmode=require"
  }
}

resource "aws_secretsmanager_secret" "db" {
  for_each                = var.databases
  name                    = "${var.name_prefix}/${each.key}/database-url"
  recovery_window_in_days = 0
  tags                    = { Service = each.key }
}

resource "aws_secretsmanager_secret_version" "db" {
  for_each      = var.databases
  secret_id     = aws_secretsmanager_secret.db[each.key].id
  secret_string = local.database_urls[each.key]
}

resource "kubernetes_secret_v1" "db" {
  for_each = var.databases

  metadata {
    name      = "${each.key}-db"
    namespace = kubernetes_namespace_v1.app.metadata[0].name
  }

  data = { DATABASE_URL = local.database_urls[each.key] }
}

# Cria usuário e banco de cada serviço com o usuário administrador. Roda num
# namespace próprio, para a senha de administrador nunca chegar ao namespace
# das aplicações; as tabelas continuam sendo criadas pelas migrações.
resource "kubernetes_namespace_v1" "bootstrap" {
  metadata {
    name = "${var.namespace}-db-bootstrap"
    labels = {
      "pod-security.kubernetes.io/enforce" = "restricted"
    }
  }
}

resource "kubernetes_secret_v1" "bootstrap" {
  metadata {
    name      = "db-bootstrap"
    namespace = kubernetes_namespace_v1.bootstrap.metadata[0].name
  }

  data = merge(
    {
      PGHOST     = var.db_host
      PGPORT     = tostring(var.db_port)
      PGUSER     = var.db_master_username
      PGPASSWORD = var.db_master_password
      PGDATABASE = "postgres"
      PGSSLMODE  = "require"
    },
    { for svc, db in var.databases : "PASSWORD_${upper(replace(svc, "-", "_"))}" => random_password.db[svc].result },
  )
}

resource "kubernetes_config_map_v1" "bootstrap" {
  metadata {
    name      = "db-bootstrap"
    namespace = kubernetes_namespace_v1.bootstrap.metadata[0].name
  }

  data = {
    "bootstrap.sh" = join("\n", concat(["set -eu"], [
      for svc, db in var.databases : <<-EOT
        psql -v ON_ERROR_STOP=1 -v role='${db.user}' -v db='${db.database}' -v pass="$PASSWORD_${upper(replace(svc, "-", "_"))}" <<'SQL'
        SELECT format('CREATE ROLE %I LOGIN', :'role') WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = :'role') \gexec
        ALTER ROLE :"role" WITH LOGIN PASSWORD :'pass';
        GRANT :"role" TO CURRENT_USER;
        SELECT format('CREATE DATABASE %I OWNER %I', :'db', :'role') WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = :'db') \gexec
        REVOKE ALL ON DATABASE :"db" FROM PUBLIC;
        SQL
      EOT
    ]))
  }
}

resource "kubernetes_job_v1" "bootstrap" {
  metadata {
    # o nome muda quando a configuração muda, para o Job rodar de novo
    name      = "db-bootstrap-${substr(sha1(jsonencode([var.databases, var.db_host])), 0, 8)}"
    namespace = kubernetes_namespace_v1.bootstrap.metadata[0].name
  }

  spec {
    # Sem ttl_seconds_after_finished: se o Kubernetes apagasse o Job concluído, todo plan pediria
    # para recriá-lo.
    backoff_limit = 6

    template {
      metadata {}
      spec {
        restart_policy                  = "OnFailure"
        automount_service_account_token = false

        security_context {
          run_as_non_root = true
          run_as_user     = 70
          run_as_group    = 70
          seccomp_profile {
            type = "RuntimeDefault"
          }
        }

        container {
          name    = "psql"
          image   = "public.ecr.aws/docker/library/postgres:16-alpine"
          command = ["sh", "/scripts/bootstrap.sh"]

          env_from {
            secret_ref {
              name = kubernetes_secret_v1.bootstrap.metadata[0].name
            }
          }

          volume_mount {
            name       = "scripts"
            mount_path = "/scripts"
          }

          resources {
            requests = { cpu = "50m", memory = "32Mi" }
            limits   = { memory = "64Mi" }
          }

          # Sem declarar, o provider envia runAsNonRoot=false no contêiner e o PSA restricted recusa o pod.
          security_context {
            run_as_non_root            = true
            allow_privilege_escalation = false
            read_only_root_filesystem  = true
            capabilities {
              drop = ["ALL"]
            }
          }
        }

        volume {
          name = "scripts"
          config_map {
            name = kubernetes_config_map_v1.bootstrap.metadata[0].name
          }
        }
      }
    }
  }

  wait_for_completion = true

  timeouts {
    create = "10m"
    update = "10m"
  }
}
