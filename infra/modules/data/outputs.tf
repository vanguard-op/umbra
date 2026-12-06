output "kms_key_arn" {
  description = "KMS key that protects the data stores."
  value       = aws_kms_key.data.arn
}

output "database_endpoint" {
  description = "Hostname of the relational store."
  value       = aws_db_instance.this.address
}

output "database_port" {
  description = "Port of the relational store."
  value       = aws_db_instance.this.port
}

output "database_name" {
  description = "Initial database name."
  value       = aws_db_instance.this.db_name
}

output "database_master_user_secret_arn" {
  description = "Secrets Manager secret that holds the RDS-managed master credentials."
  value       = aws_db_instance.this.master_user_secret[0].secret_arn
  sensitive   = true
}

output "redis_primary_endpoint" {
  description = "Primary endpoint of the session cache."
  value       = aws_elasticache_replication_group.this.primary_endpoint_address
}

output "redis_port" {
  description = "Port of the session cache."
  value       = aws_elasticache_replication_group.this.port
}

output "object_bucket_name" {
  description = "Object-store bucket name."
  value       = aws_s3_bucket.objects.bucket
}

output "object_bucket_arn" {
  description = "Object-store bucket ARN."
  value       = aws_s3_bucket.objects.arn
}
