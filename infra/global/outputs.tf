output "plan_role_arn" {
  description = "Read-only role GitHub Actions assumes for a real Terraform plan."
  value       = aws_iam_role.plan.arn
}

output "oidc_provider_arn" {
  description = "GitHub Actions OIDC provider ARN."
  value       = aws_iam_openid_connect_provider.github.arn
}
