variable "region" {
  description = "AWS region that hosts the environment."
  type        = string
}

variable "environment" {
  description = "Environment name: dev, staging, production-us, or production-eu."
  type        = string
}

variable "name_prefix" {
  description = "Name prefix for every resource in the environment."
  type        = string
}

variable "domain_name" {
  description = "Base domain that serves the environment API."
  type        = string
}

variable "hosted_zone_id" {
  description = "Route 53 hosted zone for the domain. Empty skips managed DNS records and certificate validation."
  type        = string
  default     = ""
}

variable "subject_alternative_names" {
  description = "Additional names on the public API certificate."
  type        = list(string)
  default     = []
}

variable "vpc_cidr" {
  description = "CIDR block for the environment VPC."
  type        = string
}

variable "availability_zones" {
  description = "Availability zones the environment spans."
  type        = list(string)
}

variable "public_subnet_cidrs" {
  description = "CIDR blocks for the public subnets, one per availability zone."
  type        = list(string)
}

variable "private_subnet_cidrs" {
  description = "CIDR blocks for the private subnets, one per availability zone."
  type        = list(string)
}

variable "database_instance_class" {
  description = "RDS instance class for the primary relational store."
  type        = string
}

variable "database_engine_version" {
  description = "PostgreSQL engine version for the primary relational store."
  type        = string
}

variable "database_allocated_storage" {
  description = "Initial storage in gigabytes for the relational store."
  type        = number
}

variable "database_max_allocated_storage" {
  description = "Maximum autoscaled storage in gigabytes for the relational store."
  type        = number
}

variable "database_multi_az" {
  description = "Whether the relational store runs a synchronous standby."
  type        = bool
}

variable "database_backup_retention_days" {
  description = "Point-in-time recovery window in days for the relational store."
  type        = number
}

variable "database_deletion_protection" {
  description = "Whether the relational store refuses deletion."
  type        = bool
}

variable "redis_node_type" {
  description = "ElastiCache node type for the session cache."
  type        = string
}

variable "redis_engine_version" {
  description = "Redis engine version for the session cache."
  type        = string
}

variable "redis_num_cache_clusters" {
  description = "Number of cache clusters in the Redis replication group."
  type        = number
}

variable "redis_snapshot_retention_days" {
  description = "Snapshot retention window in days for the session cache."
  type        = number
}

variable "bucket_force_destroy" {
  description = "Whether Terraform may delete a non-empty object-store bucket."
  type        = bool
}

variable "secret_recovery_window_days" {
  description = "Recovery window in days before Secrets Manager deletes a removed secret."
  type        = number
}

variable "rotation_webhook_url" {
  description = "Service-owned HTTPS endpoint for provider-issued secret rotation. Empty leaves those secrets on provider-managed rotation."
  type        = string
  default     = ""
}

variable "cloudfront_price_class" {
  description = "CloudFront price class for the API distribution."
  type        = string
}

variable "log_retention_days" {
  description = "CloudWatch retention in days for database and cache logs."
  type        = number
}

variable "offline_plan" {
  description = "CI-only switch that disables AWS credential discovery so a plan can run without an account."
  type        = bool
  default     = false
}

variable "tags" {
  description = "Additional tags applied to every resource."
  type        = map(string)
  default     = {}
}
