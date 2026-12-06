output "redis_auth_token" {
  description = "Generated Redis authentication token."
  value       = random_password.redis_auth_token.result
  sensitive   = true
}

output "secrets_kms_key_arn" {
  description = "KMS key that protects service secrets."
  value       = aws_kms_key.secrets.arn
}

output "token_vault_kms_key_arn" {
  description = "KMS key that protects connector token material."
  value       = aws_kms_key.token_vault.arn
}

output "token_vault_table_name" {
  description = "DynamoDB table that holds envelope-encrypted connector tokens."
  value       = aws_dynamodb_table.token_vault.name
}

output "token_vault_table_arn" {
  description = "ARN of the connector token vault table."
  value       = aws_dynamodb_table.token_vault.arn
}

output "secret_arns" {
  description = "ARNs of the managed secrets by purpose."
  value = {
    jwt           = aws_secretsmanager_secret.jwt.arn
    identity      = aws_secretsmanager_secret.identity.arn
    redis         = aws_secretsmanager_secret.redis.arn
    connectors    = aws_secretsmanager_secret.connectors.arn
    notifications = aws_secretsmanager_secret.notifications.arn
    model_gateway = aws_secretsmanager_secret.model_gateway.arn
  }
}

output "service_role_arns" {
  description = "Task role ARNs that may read the secrets assigned to their service."
  value = {
    gateway       = aws_iam_role.gateway.arn
    workers       = aws_iam_role.workers.arn
    connectors    = aws_iam_role.connectors.arn
    model_gateway = aws_iam_role.model_gateway.arn
  }
}
