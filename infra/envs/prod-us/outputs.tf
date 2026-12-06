output "api_endpoint" {
  description = "Public HTTPS endpoint for the environment API."
  value       = module.ingress.api_endpoint
}

output "origin_endpoint" {
  description = "Origin hostname the load balancer certificate covers."
  value       = module.ingress.origin_domain
}

output "alb_dns_name" {
  description = "DNS name of the origin load balancer."
  value       = module.ingress.alb_dns_name
}

output "cloudfront_distribution_id" {
  description = "Identifier of the public CloudFront distribution."
  value       = module.ingress.cloudfront_distribution_id
}

output "database_endpoint" {
  description = "Hostname of the relational store."
  value       = module.data.database_endpoint
}

output "database_port" {
  description = "Port of the relational store."
  value       = module.data.database_port
}

output "redis_primary_endpoint" {
  description = "Primary endpoint of the session cache."
  value       = module.data.redis_primary_endpoint
}

output "object_bucket_name" {
  description = "Object-store bucket name."
  value       = module.data.object_bucket_name
}

output "token_vault_table_name" {
  description = "DynamoDB table that holds connector token material."
  value       = module.secrets.token_vault_table_name
}

output "secret_arns" {
  description = "Managed secret ARNs by purpose."
  value       = module.secrets.secret_arns
}

output "service_role_arns" {
  description = "Task role ARNs for the services that read managed secrets."
  value       = module.secrets.service_role_arns
}

output "runtime_environment" {
  description = "Non-secret runtime environment variables the deployment job sets on every service."
  value = {
    ENVIRONMENT             = var.environment
    AWS_REGION              = var.region
    OBJECT_STORE_BUCKET     = module.data.object_bucket_name
    TOKEN_VAULT_TABLE       = module.secrets.token_vault_table_name
    TOKEN_VAULT_KMS_KEY_ARN = module.secrets.token_vault_kms_key_arn
    SECRETS_PREFIX          = local.name
    API_ORIGIN              = module.ingress.api_endpoint
    ROTATION_WEBHOOK_URL    = var.rotation_webhook_url
  }
}

output "secret_environment" {
  description = "Secret-manager ARNs the deployment job injects under these names. No value is a credential."
  value = {
    DATABASE_SECRET_ARN      = module.data.database_master_user_secret_arn
    REDIS_SECRET_ARN         = module.secrets.secret_arns.redis
    JWT_SIGNING_SECRET_ARN   = module.secrets.secret_arns.jwt
    CONNECTORS_SECRET_ARN    = module.secrets.secret_arns.connectors
    NOTIFICATIONS_SECRET_ARN = module.secrets.secret_arns.notifications
    MODEL_GATEWAY_SECRET_ARN = module.secrets.secret_arns.model_gateway
    IDENTITY_SECRET_ARN      = module.secrets.secret_arns.identity
  }
  sensitive = true
}
