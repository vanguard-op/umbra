output "api_endpoint" {
  description = "Public HTTPS endpoint served by CloudFront."
  value       = "https://${local.api_domain}"
}

output "origin_domain" {
  description = "Origin hostname the load balancer certificate covers."
  value       = local.origin_domain
}

output "alb_dns_name" {
  description = "DNS name of the origin load balancer."
  value       = aws_lb.this.dns_name
}

output "cloudfront_distribution_id" {
  description = "Identifier of the public CloudFront distribution."
  value       = aws_cloudfront_distribution.this.id
}

output "cloudfront_domain_name" {
  description = "CloudFront-assigned hostname."
  value       = aws_cloudfront_distribution.this.domain_name
}

output "target_group_arn" {
  description = "Target group the application service registers with."
  value       = aws_lb_target_group.app.arn
}

output "certificate_arn" {
  description = "Validated regional certificate on the load balancer listener."
  value       = local.origin_certificate_arn
}
