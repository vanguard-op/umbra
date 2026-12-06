variable "name" {
  description = "Name prefix for the data stores."
  type        = string
}

variable "environment" {
  description = "Environment name used for tagging and log retention decisions."
  type        = string
}

variable "vpc_id" {
  description = "VPC that hosts the data stores."
  type        = string
}

variable "private_subnet_ids" {
  description = "Private subnets the relational store and cache span."
  type        = list(string)
}

variable "database_security_group_id" {
  description = "Security group attached to the relational store."
  type        = string
}

variable "cache_security_group_id" {
  description = "Security group attached to the session cache."
  type        = string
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

variable "database_name" {
  description = "Initial database name created in the relational store."
  type        = string
  default     = "umbra"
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

variable "redis_auth_token" {
  description = "Authentication token the application presents to Redis; supplied by the secrets module."
  type        = string
  sensitive   = true
}

variable "bucket_force_destroy" {
  description = "Whether Terraform may delete a non-empty object-store bucket."
  type        = bool
}

variable "log_retention_days" {
  description = "CloudWatch retention in days for database and cache logs."
  type        = number
}

variable "tags" {
  description = "Tags applied to every resource in the module."
  type        = map(string)
  default     = {}
}
