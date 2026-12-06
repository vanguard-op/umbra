output "state_bucket_name" {
  description = "S3 bucket that holds Terraform state."
  value       = aws_s3_bucket.state.bucket
}

output "state_bucket_arn" {
  description = "ARN of the state bucket."
  value       = aws_s3_bucket.state.arn
}

output "lock_table_name" {
  description = "DynamoDB table used for state locking."
  value       = aws_dynamodb_table.lock.name
}

output "lock_table_arn" {
  description = "ARN of the state lock table."
  value       = aws_dynamodb_table.lock.arn
}

output "state_kms_alias" {
  description = "Alias of the KMS key that encrypts state."
  value       = aws_kms_alias.state.name
}
