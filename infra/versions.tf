# Cloud decision: AWS. Development and Staging run in us-east-1, Production
# US in us-east-1, and Production EU in eu-central-1. Terraform state lives in
# the S3 bucket umbra-terraform-state-vanguard with the DynamoDB table
# umbra-terraform-state-lock. Secrets live in AWS Secrets Manager; connector
# token material lives in a separate KMS-encrypted DynamoDB vault. The choice
# follows ADR-001's S3-compatible object store and the repository's existing
# AWS Signature Version 4 storage client; a different provider or region model
# is a new decision, not a local edit.
# Area-wide Terraform and provider pins (NFR-015, NFR-016, NFR-017, NFR-020).
# Every module repeats the constraints it needs in its own versions.tf; the root
# modules repeat them too so a plan is resolved from a single committed pin.
terraform {
  required_version = "~> 1.17.3"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.75.0"
    }
    archive = {
      source  = "hashicorp/archive"
      version = "~> 2.8.1"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.9.1"
    }
  }
}
