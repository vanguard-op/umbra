variable "name" {
  description = "Name prefix for the secret store and token vault."
  type        = string
}

variable "environment" {
  description = "Environment name used in secret descriptions and tags."
  type        = string
}

variable "secret_recovery_window_days" {
  description = "Recovery window in days before Secrets Manager deletes a removed secret."
  type        = number
}

variable "rotation_days" {
  description = "Days between automatic rotations for platform-generated and provider-issued secrets (NFR-017)."
  type        = number
  default     = 90
}

variable "rotation_webhook_url" {
  description = "HTTPS endpoint the rotation Lambda calls for provider-issued secrets. Empty leaves those secrets on provider-managed rotation."
  type        = string
  default     = ""
}

variable "redis_auth_token_length" {
  description = "Length of the generated Redis authentication token."
  type        = number
  default     = 64
}

variable "tags" {
  description = "Tags applied to every resource in the module."
  type        = map(string)
  default     = {}
}
