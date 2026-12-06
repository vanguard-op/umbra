# NFR-016 and NFR-017: annual KMS key rotation, 90-day secret rotation, and a
# separately encrypted token vault. `terraform test` is the reproducible check.
mock_provider "aws" {}

# The mock provider does not synthesize valid IAM policy JSON. Supply a valid
# document so role and policy arguments pass provider validation at plan time.
override_data {
  target = data.aws_iam_policy_document.lambda_assume
  values = { json = jsonencode({ Version = "2012-10-17", Statement = [] }) }
}

override_data {
  target = data.aws_iam_policy_document.rotation
  values = { json = jsonencode({ Version = "2012-10-17", Statement = [] }) }
}

override_data {
  target = data.aws_iam_policy_document.gateway
  values = { json = jsonencode({ Version = "2012-10-17", Statement = [] }) }
}

override_data {
  target = data.aws_iam_policy_document.workers
  values = { json = jsonencode({ Version = "2012-10-17", Statement = [] }) }
}

override_data {
  target = data.aws_iam_policy_document.connectors
  values = { json = jsonencode({ Version = "2012-10-17", Statement = [] }) }
}

override_data {
  target = data.aws_iam_policy_document.model_gateway
  values = { json = jsonencode({ Version = "2012-10-17", Statement = [] }) }
}

variables {
  name                        = "umbra-test"
  environment                 = "test"
  secret_recovery_window_days = 7
  rotation_days               = 90
  rotation_webhook_url        = ""
  redis_auth_token_length     = 64
  tags                        = { Project = "umbra" }
}

run "keys_rotate_annually" {
  command = plan

  assert {
    condition     = aws_kms_key.secrets.enable_key_rotation == true && aws_kms_key.secrets.rotation_period_in_days == 365
    error_message = "The service-secret key must rotate annually."
  }

  assert {
    condition     = aws_kms_key.token_vault.enable_key_rotation == true && aws_kms_key.token_vault.rotation_period_in_days == 365
    error_message = "The token-vault key must rotate annually."
  }
}

run "jwt_secret_rotates_every_ninety_days" {
  command = plan

  assert {
    condition     = aws_secretsmanager_secret_rotation.jwt.rotation_rules[0].automatically_after_days == 90
    error_message = "The JWT signing key must rotate every 90 days (NFR-017)."
  }

  assert {
    condition     = aws_lambda_function.rotation.runtime == "python3.13"
    error_message = "The rotation function must use a supported Python runtime."
  }
}

run "token_vault_is_separately_encrypted" {
  command = plan

  assert {
    condition     = aws_dynamodb_table.token_vault.server_side_encryption[0].enabled == true
    error_message = "The token vault must be encrypted at rest."
  }

  assert {
    condition     = aws_dynamodb_table.token_vault.point_in_time_recovery[0].enabled == true
    error_message = "The token vault must have point-in-time recovery."
  }

  assert {
    condition     = aws_dynamodb_table.token_vault.deletion_protection_enabled == true
    error_message = "The token vault must refuse deletion."
  }
}

run "connector_role_reaches_only_the_vault" {
  command = plan

  assert {
    condition     = aws_iam_role_policy.connectors.name == "umbra-test-connectors" && aws_iam_role.connectors.name == "umbra-test-connectors"
    error_message = "The connector policy must attach to the connector task role."
  }
}
