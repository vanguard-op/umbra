# ADR-007: AWS is the provisioned cloud, with S3 state and Secrets Manager

- Status: Accepted
- Date: 2026-12-06

## Context

`docs/Umbra/architecture.md` requires two production regions, an S3-compatible object store, a
relational store with a vector index, a session cache, and a token vault separate from other secrets.
`docs/Umbra/nfr.md` NFR-015 through NFR-017 and NFR-020 require TLS 1.3 ingress, per-region
encryption keys, a managed secret store with rotation, and signed builds with an SBOM.
`infra/AGENTS.md` requires the provider, state backend, and secret store to be recorded before the
first provider block is written; ADR-001 selected Terraform and S3-compatible storage but left the
provider open. The repository's storage client already signs AWS Signature Version 4 and speaks the S3
API, and the organisation's existing infrastructure project targets AWS.

## Decision

The provisioned environments run on AWS.

- Development and Staging run in `us-east-1`; Production US runs in `us-east-1`; Production EU runs
  in `eu-central-1`. Each production region owns its own relational store, vector index, object store
  bucket, audit store, and KMS keys. Nothing is replicated across the regional boundary.
- Terraform state lives in the S3 bucket `umbra-terraform-state-vanguard`, encrypted with SSE and
  locked with the DynamoDB table `umbra-terraform-state-lock`. The bucket and table are bootstrapped
  once from `infra/global/bootstrap`.
- Secrets live in AWS Secrets Manager. A dedicated KMS key protects service secrets, and a second KMS
  key protects the connector token vault. Both keys rotate annually (NFR-016). Secrets that the
  platform generates rotate every 90 days (NFR-017); provider-issued credentials are rotated through
  the provider's own credential lifecycle.
- The connector token vault is a DynamoDB table with a dedicated KMS key, point-in-time recovery, and
  deletion protection. Token material is never stored in the relational store or in a Terraform
  output.
- Ingress is CloudFront in front of an Application Load Balancer. The ALB listener accepts only
  `ELBSecurityPolicy-TLS13-1-3-2021-06`; CloudFront serves TLS 1.3 to capable viewers and adds a
  one-year HSTS policy. The ALB accepts only requests carrying the CloudFront origin header.
- Builds are signed with Sigstore keyless signing through GitHub Actions OIDC, carry a Syft SPDX
  SBOM, and publish SLSA provenance. The dependency scan remains the critical-vulnerability gate.

## Consequences

- The provider-specific Terraform lives under `infra/modules`; the four environment roots compose it.
- A new cloud region, provider, or secret store is a new decision, not a local edit.
- The `S3_*` environment names the application already uses map directly to AWS S3; no application
  code changes are needed for the object store.
- The token vault's DynamoDB table is provisioned here, while the connector service owns the vault
  client, token envelope format, and per-connection records.
