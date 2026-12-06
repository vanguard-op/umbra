# Remote state is private, versioned, encrypted, and locked. `terraform test`
# is the reproducible check.
mock_provider "aws" {}

override_data {
  target = data.aws_iam_policy_document.state
  values = { json = jsonencode({ Version = "2012-10-17", Statement = [] }) }
}

variables {
  region            = "us-east-1"
  state_bucket_name = "umbra-terraform-state-test"
  lock_table_name   = "umbra-terraform-state-lock-test"
  state_kms_alias   = "alias/umbra-terraform-state-test"
  offline_plan      = true
  tags              = { Project = "umbra" }
}

run "state_bucket_is_private" {
  command = plan

  assert {
    condition     = aws_s3_bucket_public_access_block.state.block_public_acls == true && aws_s3_bucket_public_access_block.state.block_public_policy == true && aws_s3_bucket_public_access_block.state.ignore_public_acls == true && aws_s3_bucket_public_access_block.state.restrict_public_buckets == true
    error_message = "The state bucket must block every public access path."
  }

  assert {
    condition = length([
      for rule in aws_s3_bucket_server_side_encryption_configuration.state.rule : rule
      if length([
        for default in rule.apply_server_side_encryption_by_default : default
        if default.sse_algorithm == "aws:kms"
      ]) > 0
    ]) == 1
    error_message = "The state bucket must default to SSE-KMS."
  }
}

run "state_is_versioned_and_locked" {
  command = plan

  assert {
    condition     = aws_s3_bucket_versioning.state.versioning_configuration[0].status == "Enabled"
    error_message = "The state bucket must version objects."
  }

  assert {
    condition     = aws_dynamodb_table.lock.hash_key == "LockID"
    error_message = "The lock table must use the Terraform LockID hash key."
  }

  assert {
    condition     = aws_dynamodb_table.lock.point_in_time_recovery[0].enabled == true
    error_message = "The lock table must have point-in-time recovery."
  }
}
