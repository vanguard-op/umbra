variable "region" {
  description = "Region that holds the Terraform state bucket and lock table."
  type        = string
}

variable "state_bucket_name" {
  description = "Globally unique S3 bucket name for Terraform state."
  type        = string
}

variable "lock_table_name" {
  description = "DynamoDB table name used for Terraform state locking."
  type        = string
}

variable "state_kms_alias" {
  description = "Alias for the KMS key that encrypts Terraform state."
  type        = string
}

variable "offline_plan" {
  description = "CI-only switch that disables AWS credential discovery so a plan can run without an account."
  type        = bool
  default     = false
}

variable "tags" {
  description = "Tags applied to every bootstrap resource."
  type        = map(string)
  default     = {}
}
