variable "name" {
  description = "Name prefix for the ingress resources."
  type        = string
}

variable "domain_name" {
  description = "Base domain that serves the API, for example umbra.app."
  type        = string
}

variable "hosted_zone_id" {
  description = "Route 53 hosted zone that serves the domain. Empty skips managed DNS records and certificate validation."
  type        = string
  default     = ""
}

variable "subject_alternative_names" {
  description = "Additional names on the public API certificate."
  type        = list(string)
  default     = []
}

variable "vpc_id" {
  description = "VPC that hosts the load balancer."
  type        = string
}

variable "public_subnet_ids" {
  description = "Public subnets the internet-facing load balancer spans."
  type        = list(string)
}

variable "alb_security_group_id" {
  description = "Security group attached to the load balancer."
  type        = string
}

variable "target_port" {
  description = "Port the application target group forwards to."
  type        = number
  default     = 8000
}

variable "health_check_path" {
  description = "HTTP path the target group health check requests."
  type        = string
  default     = "/health"
}

variable "cloudfront_price_class" {
  description = "CloudFront price class for the API distribution."
  type        = string
  default     = "PriceClass_100"
}

variable "deletion_protection" {
  description = "Whether the load balancer refuses deletion."
  type        = bool
}

variable "tags" {
  description = "Tags applied to every resource in the module."
  type        = map(string)
  default     = {}
}
