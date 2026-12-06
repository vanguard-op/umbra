# Managed secret store and token vault (NFR-016, NFR-017). Service secrets
# and connector token material use separate KMS keys so a compromise of one
# does not widen the other. Both keys rotate annually; generated and
# provider-issued secrets rotate every 90 days.
locals {
  tags = merge(var.tags, { Name = var.name })
  external_secrets = {
    connectors    = aws_secretsmanager_secret.connectors
    notifications = aws_secretsmanager_secret.notifications
    model_gateway = aws_secretsmanager_secret.model_gateway
    identity      = aws_secretsmanager_secret.identity
  }
}

resource "aws_kms_key" "secrets" {
  description             = "${var.name} service secrets"
  enable_key_rotation     = true
  rotation_period_in_days = 365
  deletion_window_in_days = 30

  tags = merge(local.tags, { Name = "${var.name}-secrets" })
}

resource "aws_kms_alias" "secrets" {
  name          = "alias/${var.name}-secrets"
  target_key_id = aws_kms_key.secrets.key_id
}

resource "aws_kms_key" "token_vault" {
  description             = "${var.name} connector token vault"
  enable_key_rotation     = true
  rotation_period_in_days = 365
  deletion_window_in_days = 30

  tags = merge(local.tags, { Name = "${var.name}-token-vault" })
}

resource "aws_kms_alias" "token_vault" {
  name          = "alias/${var.name}-token-vault"
  target_key_id = aws_kms_key.token_vault.key_id
}

resource "random_password" "redis_auth_token" {
  length  = var.redis_auth_token_length
  special = false
  upper   = true
  lower   = true
  numeric = true
}

resource "random_password" "jwt_signing_key" {
  length  = 64
  special = false
}

resource "aws_secretsmanager_secret" "jwt" {
  name                    = "${var.name}/jwt-signing-key"
  description             = "HMAC key for owner access tokens. Rotated every 90 days by the platform rotation function."
  kms_key_id              = aws_kms_key.secrets.arn
  recovery_window_in_days = var.secret_recovery_window_days

  tags = merge(local.tags, {
    Name              = "${var.name}-jwt-signing-key"
    UmbraRotationMode = "generated"
  })
}

resource "aws_secretsmanager_secret_version" "jwt" {
  secret_id     = aws_secretsmanager_secret.jwt.id
  secret_string = random_password.jwt_signing_key.result

  lifecycle {
    # Rotation owns later values; an apply must not restore the bootstrap value.
    ignore_changes = [secret_string]
  }
}

resource "aws_secretsmanager_secret" "redis" {
  name                    = "${var.name}/redis"
  description             = "Authentication token for the session cache, generated per environment. Rotate it together with the cache's auth-token update, not through the generic rotation function."
  kms_key_id              = aws_kms_key.secrets.arn
  recovery_window_in_days = var.secret_recovery_window_days

  tags = merge(local.tags, {
    Name = "${var.name}-redis"
  })
}

resource "aws_secretsmanager_secret_version" "redis" {
  secret_id     = aws_secretsmanager_secret.redis.id
  secret_string = random_password.redis_auth_token.result

  lifecycle {
    ignore_changes = [secret_string]
  }
}

resource "aws_secretsmanager_secret" "connectors" {
  name                    = "${var.name}/connectors"
  description             = "Google, Microsoft, and Stripe client credentials for the connector service."
  kms_key_id              = aws_kms_key.secrets.arn
  recovery_window_in_days = var.secret_recovery_window_days

  tags = merge(local.tags, {
    Name              = "${var.name}-connectors"
    UmbraRotationMode = "webhook"
  })
}

resource "aws_secretsmanager_secret" "notifications" {
  name                    = "${var.name}/notifications"
  description             = "SMTP and FCM credentials for the worker notification adapters."
  kms_key_id              = aws_kms_key.secrets.arn
  recovery_window_in_days = var.secret_recovery_window_days

  tags = merge(local.tags, {
    Name              = "${var.name}-notifications"
    UmbraRotationMode = "webhook"
  })
}

resource "aws_secretsmanager_secret" "model_gateway" {
  name                    = "${var.name}/model-gateway"
  description             = "Foundation-model provider credentials consumed by the Model Gateway."
  kms_key_id              = aws_kms_key.secrets.arn
  recovery_window_in_days = var.secret_recovery_window_days

  tags = merge(local.tags, {
    Name              = "${var.name}-model-gateway"
    UmbraRotationMode = "webhook"
  })
}

resource "aws_secretsmanager_secret" "identity" {
  name                    = "${var.name}/identity"
  description             = "Age-assurance provider credential consumed by the identity service."
  kms_key_id              = aws_kms_key.secrets.arn
  recovery_window_in_days = var.secret_recovery_window_days

  tags = merge(local.tags, {
    Name              = "${var.name}-identity"
    UmbraRotationMode = "webhook"
  })
}

# The token vault is a separate encrypted store for connector grants. The
# connector service writes only envelope-encrypted material here; the table is
# never readable by the gateway, workers, or the model gateway.
resource "aws_dynamodb_table" "token_vault" {
  name         = "${var.name}-token-vault"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "connectionId"

  attribute {
    name = "connectionId"
    type = "S"
  }

  point_in_time_recovery {
    enabled = true
  }

  server_side_encryption {
    enabled     = true
    kms_key_arn = aws_kms_key.token_vault.arn
  }

  deletion_protection_enabled = true

  tags = merge(local.tags, { Name = "${var.name}-token-vault" })
}

# The rotation Lambda handles platform-generated secrets and forwards provider
# credentials to the service-owned rotation webhook. It never logs a value.
data "archive_file" "rotation" {
  type        = "zip"
  source_file = "${path.module}/rotation/rotate.py"
  output_path = "${path.module}/.build/rotation.zip"
}

resource "aws_cloudwatch_log_group" "rotation" {
  name              = "/aws/lambda/${var.name}-secret-rotation"
  retention_in_days = 30

  tags = merge(local.tags, { Name = "${var.name}-secret-rotation-logs" })
}

data "aws_iam_policy_document" "lambda_assume" {
  statement {
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "rotation" {
  name               = "${var.name}-secret-rotation"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume.json

  tags = merge(local.tags, { Name = "${var.name}-secret-rotation" })
}

data "aws_iam_policy_document" "rotation" {
  statement {
    sid    = "ReadWriteManagedSecrets"
    effect = "Allow"

    actions = [
      "secretsmanager:DescribeSecret",
      "secretsmanager:GetSecretValue",
      "secretsmanager:PutSecretValue",
      "secretsmanager:UpdateSecretVersionStage",
    ]

    resources = concat(
      [aws_secretsmanager_secret.jwt.arn],
      [for secret in values(local.external_secrets) : secret.arn],
    )
  }

  statement {
    sid    = "DecryptSecretMaterial"
    effect = "Allow"

    actions = [
      "kms:Decrypt",
      "kms:GenerateDataKey",
    ]

    resources = [aws_kms_key.secrets.arn]
  }

  statement {
    sid    = "WriteRotationLogs"
    effect = "Allow"

    actions = [
      "logs:CreateLogStream",
      "logs:PutLogEvents",
    ]

    resources = ["${aws_cloudwatch_log_group.rotation.arn}:*"]
  }
}

resource "aws_iam_role_policy" "rotation" {
  name   = "${var.name}-secret-rotation"
  role   = aws_iam_role.rotation.id
  policy = data.aws_iam_policy_document.rotation.json
}

resource "aws_lambda_function" "rotation" {
  function_name = "${var.name}-secret-rotation"
  description   = "Rotates Umbra managed secrets on the NFR-017 schedule."

  filename         = data.archive_file.rotation.output_path
  source_code_hash = data.archive_file.rotation.output_base64sha256
  handler          = "rotate.handler"
  runtime          = "python3.13"
  timeout          = 30
  role             = aws_iam_role.rotation.arn

  environment {
    variables = {
      LOG_LEVEL            = "INFO"
      ROTATION_WEBHOOK_URL = var.rotation_webhook_url
    }
  }

  tags = merge(local.tags, { Name = "${var.name}-secret-rotation" })

  depends_on = [
    aws_cloudwatch_log_group.rotation,
    aws_iam_role_policy.rotation,
  ]
}

resource "aws_lambda_permission" "rotation" {
  for_each = merge(
    { jwt = aws_secretsmanager_secret.jwt },
    local.external_secrets,
  )

  statement_id  = "AllowSecretsManagerRotation-${each.key}"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.rotation.function_name
  principal     = "secretsmanager.amazonaws.com"
  source_arn    = each.value.arn
}

resource "aws_secretsmanager_secret_rotation" "jwt" {
  secret_id           = aws_secretsmanager_secret.jwt.id
  rotation_lambda_arn = aws_lambda_function.rotation.arn

  rotation_rules {
    automatically_after_days = var.rotation_days
  }

  depends_on = [aws_lambda_permission.rotation]
}

# Provider-issued credentials rotate through the service-owned webhook when an
# environment supplies one. Without a webhook the secret is still managed, but
# the provider's own credential lifecycle governs rotation.
resource "aws_secretsmanager_secret_rotation" "external" {
  for_each = var.rotation_webhook_url == "" ? {} : local.external_secrets

  secret_id           = each.value.id
  rotation_lambda_arn = aws_lambda_function.rotation.arn

  rotation_rules {
    automatically_after_days = var.rotation_days
  }

  depends_on = [aws_lambda_permission.rotation]
}

locals {
  ecs_assume_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRole"
      Principal = { Service = "ecs-tasks.amazonaws.com" }
    }]
  })
}

resource "aws_iam_role" "gateway" {
  name               = "${var.name}-gateway"
  assume_role_policy = local.ecs_assume_policy

  tags = merge(local.tags, { Name = "${var.name}-gateway" })
}

data "aws_iam_policy_document" "gateway" {
  statement {
    sid       = "ReadGatewaySecrets"
    effect    = "Allow"
    actions   = ["secretsmanager:GetSecretValue"]
    resources = [aws_secretsmanager_secret.jwt.arn, aws_secretsmanager_secret.identity.arn, aws_secretsmanager_secret.redis.arn]
  }

  statement {
    sid       = "DecryptGatewaySecrets"
    effect    = "Allow"
    actions   = ["kms:Decrypt"]
    resources = [aws_kms_key.secrets.arn]
  }
}

resource "aws_iam_role_policy" "gateway" {
  name   = "${var.name}-gateway"
  role   = aws_iam_role.gateway.id
  policy = data.aws_iam_policy_document.gateway.json
}

resource "aws_iam_role" "workers" {
  name               = "${var.name}-workers"
  assume_role_policy = local.ecs_assume_policy

  tags = merge(local.tags, { Name = "${var.name}-workers" })
}

data "aws_iam_policy_document" "workers" {
  statement {
    sid       = "ReadWorkerSecrets"
    effect    = "Allow"
    actions   = ["secretsmanager:GetSecretValue"]
    resources = [aws_secretsmanager_secret.notifications.arn, aws_secretsmanager_secret.redis.arn]
  }

  statement {
    sid       = "DecryptWorkerSecrets"
    effect    = "Allow"
    actions   = ["kms:Decrypt"]
    resources = [aws_kms_key.secrets.arn]
  }
}

resource "aws_iam_role_policy" "workers" {
  name   = "${var.name}-workers"
  role   = aws_iam_role.workers.id
  policy = data.aws_iam_policy_document.workers.json
}

resource "aws_iam_role" "connectors" {
  name               = "${var.name}-connectors"
  assume_role_policy = local.ecs_assume_policy

  tags = merge(local.tags, { Name = "${var.name}-connectors" })
}

data "aws_iam_policy_document" "connectors" {
  statement {
    sid       = "ReadConnectorSecret"
    effect    = "Allow"
    actions   = ["secretsmanager:GetSecretValue"]
    resources = [aws_secretsmanager_secret.connectors.arn]
  }

  statement {
    sid       = "DecryptConnectorSecret"
    effect    = "Allow"
    actions   = ["kms:Decrypt"]
    resources = [aws_kms_key.secrets.arn]
  }

  statement {
    sid    = "ReadWriteTokenVault"
    effect = "Allow"

    actions = [
      "dynamodb:GetItem",
      "dynamodb:PutItem",
      "dynamodb:UpdateItem",
      "dynamodb:DeleteItem",
      "dynamodb:Query",
    ]

    resources = [aws_dynamodb_table.token_vault.arn]
  }

  statement {
    sid    = "UseTokenVaultKey"
    effect = "Allow"

    actions = [
      "kms:Decrypt",
      "kms:Encrypt",
      "kms:GenerateDataKey",
    ]

    resources = [aws_kms_key.token_vault.arn]
  }
}

resource "aws_iam_role_policy" "connectors" {
  name   = "${var.name}-connectors"
  role   = aws_iam_role.connectors.id
  policy = data.aws_iam_policy_document.connectors.json
}

resource "aws_iam_role" "model_gateway" {
  name               = "${var.name}-model-gateway"
  assume_role_policy = local.ecs_assume_policy

  tags = merge(local.tags, { Name = "${var.name}-model-gateway" })
}

data "aws_iam_policy_document" "model_gateway" {
  statement {
    sid       = "ReadModelGatewaySecret"
    effect    = "Allow"
    actions   = ["secretsmanager:GetSecretValue"]
    resources = [aws_secretsmanager_secret.model_gateway.arn]
  }

  statement {
    sid       = "DecryptModelGatewaySecret"
    effect    = "Allow"
    actions   = ["kms:Decrypt"]
    resources = [aws_kms_key.secrets.arn]
  }
}

resource "aws_iam_role_policy" "model_gateway" {
  name   = "${var.name}-model-gateway"
  role   = aws_iam_role.model_gateway.id
  policy = data.aws_iam_policy_document.model_gateway.json
}
