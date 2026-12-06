output "vpc_id" {
  description = "Identifier of the environment VPC."
  value       = aws_vpc.this.id
}

output "public_subnet_ids" {
  description = "Public subnet identifiers, one per availability zone."
  value       = aws_subnet.public[*].id
}

output "private_subnet_ids" {
  description = "Private subnet identifiers, one per availability zone."
  value       = aws_subnet.private[*].id
}

output "alb_security_group_id" {
  description = "Security group attached to the load balancer."
  value       = aws_security_group.alb.id
}

output "app_security_group_id" {
  description = "Security group attached to application tasks."
  value       = aws_security_group.app.id
}

output "database_security_group_id" {
  description = "Security group attached to the relational store."
  value       = aws_security_group.database.id
}

output "cache_security_group_id" {
  description = "Security group attached to the session cache."
  value       = aws_security_group.cache.id
}
