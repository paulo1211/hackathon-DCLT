provider "aws" {
  region              = var.region
  allowed_account_ids = var.allowed_account_ids

  default_tags {
    tags = {
      Project     = "SolidaryTech"
      Environment = "Production"
      CostCenter  = "NGO-Core"
      ManagedBy   = "Terraform"
      Service     = "terraform-state"
    }
  }
}

data "aws_caller_identity" "current" {}

locals {
  bucket     = "solidarytech-tfstate-${data.aws_caller_identity.current.account_id}"
  bucket_arn = "arn:aws:s3:::${local.bucket}"
  bucket_id  = var.use_lab_role ? terraform_data.academy_bucket[0].output : aws_s3_bucket.state[0].id
}

# Bloqueio de acesso público e criptografia com CMK estão nos recursos abaixo, que apontam para o
# bucket por local.bucket_id. O Trivy não acompanha essa referência condicional e acusaria falta deles.
#trivy:ignore:AWS-0086
#trivy:ignore:AWS-0087
#trivy:ignore:AWS-0091
#trivy:ignore:AWS-0093
#trivy:ignore:AWS-0132
resource "aws_s3_bucket" "state" {
  count  = var.use_lab_role ? 0 : 1
  bucket = local.bucket
}

# No AWS Academy a SCP da organização nega s3:GetBucketObjectLockConfiguration,
# que o aws_s3_bucket lê a cada refresh. Lá o bucket é criado pela CLI e o
# Terraform gerencia só as configurações dele. O bucket não é apagado no destroy.
resource "terraform_data" "academy_bucket" {
  count = var.use_lab_role ? 1 : 0
  input = local.bucket

  provisioner "local-exec" {
    command = <<-EOT
      aws s3api head-bucket --bucket "$BUCKET" 2>/dev/null || {
        if [ "$REGION" = us-east-1 ]; then
          aws s3api create-bucket --bucket "$BUCKET" --region "$REGION"
        else
          aws s3api create-bucket --bucket "$BUCKET" --region "$REGION" \
            --create-bucket-configuration LocationConstraint="$REGION"
        fi
      }
      aws s3api put-bucket-tagging --bucket "$BUCKET" --region "$REGION" --tagging \
        'TagSet=[{Key=Project,Value=SolidaryTech},{Key=Environment,Value=Production},{Key=CostCenter,Value=NGO-Core},{Key=ManagedBy,Value=Terraform},{Key=Service,Value=terraform-state}]'
    EOT
    environment = {
      BUCKET = local.bucket
      REGION = var.region
    }
  }
}

resource "aws_s3_bucket_versioning" "state" {
  bucket = local.bucket_id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_kms_key" "state" {
  description             = "Criptografia do state do Terraform da SolidaryTech"
  deletion_window_in_days = 7
  enable_key_rotation     = true
}

resource "aws_kms_alias" "state" {
  name          = "alias/solidarytech-tfstate"
  target_key_id = aws_kms_key.state.key_id
}

resource "aws_s3_bucket_server_side_encryption_configuration" "state" {
  bucket = local.bucket_id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm     = "aws:kms"
      kms_master_key_id = aws_kms_key.state.arn
    }
    bucket_key_enabled = true
  }
}

resource "aws_s3_bucket_public_access_block" "state" {
  bucket                  = local.bucket_id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_ownership_controls" "state" {
  bucket = local.bucket_id
  rule {
    object_ownership = "BucketOwnerEnforced"
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "state" {
  bucket = local.bucket_id

  rule {
    id     = "expira-versoes-antigas"
    status = "Enabled"
    filter {}

    noncurrent_version_expiration {
      noncurrent_days = var.noncurrent_version_days
    }

    abort_incomplete_multipart_upload {
      days_after_initiation = 7
    }
  }
}

data "aws_iam_policy_document" "state" {
  statement {
    sid       = "DenyInsecureTransport"
    effect    = "Deny"
    actions   = ["s3:*"]
    resources = [local.bucket_arn, "${local.bucket_arn}/*"]

    principals {
      type        = "*"
      identifiers = ["*"]
    }

    condition {
      test     = "Bool"
      variable = "aws:SecureTransport"
      values   = ["false"]
    }
  }
}

resource "aws_s3_bucket_policy" "state" {
  bucket = local.bucket_id
  policy = data.aws_iam_policy_document.state.json

  depends_on = [aws_s3_bucket_public_access_block.state]
}
