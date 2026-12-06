variable "region" {
  description = "Region for account-level identity resources."
  type        = string
}

variable "github_repository" {
  description = "GitHub repository allowed to assume the CI plan role, as owner/name."
  type        = string
}

variable "plan_role_name" {
  description = "Name of the read-only role GitHub Actions assumes for a real Terraform plan."
  type        = string
}

variable "state_bucket_name" {
  description = "S3 bucket that holds Terraform state."
  type        = string
}

variable "lock_table_name" {
  description = "DynamoDB table used for Terraform state locking."
  type        = string
}

variable "state_kms_alias" {
  description = "Alias of the KMS key that encrypts Terraform state."
  type        = string
}

variable "tags" {
  description = "Tags applied to every account-level resource."
  type        = map(string)
  default     = {}
}
