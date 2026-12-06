# NFR-016: AES-256 at rest with annual key rotation for the relational store,
# the session cache, and the object store. `terraform test` proves the
# arguments; a prose statement is not the check.
mock_provider "aws" {}

variables {
  name                           = "umbra-test"
  environment                    = "test"
  vpc_id                         = "vpc-0123456789abcdef0"
  private_subnet_ids             = ["subnet-0123456789abcdef0", "subnet-0123456789abcdef1"]
  database_security_group_id     = "sg-0123456789abcdef0"
  cache_security_group_id        = "sg-0123456789abcdef1"
  database_instance_class        = "db.t4g.medium"
  database_engine_version        = "16"
  database_allocated_storage     = 100
  database_max_allocated_storage = 500
  database_multi_az              = false
  database_backup_retention_days = 7
  database_deletion_protection   = false
  database_name                  = "umbra"
  redis_node_type                = "cache.t4g.medium"
  redis_engine_version           = "7.1"
  redis_num_cache_clusters       = 1
  redis_snapshot_retention_days  = 1
  redis_auth_token               = "0123456789abcdef0123456789abcdef"
  bucket_force_destroy           = true
  log_retention_days             = 30
  tags                           = { Project = "umbra" }
}

run "data_keys_rotate_annually" {
  command = plan

  assert {
    condition     = aws_kms_key.data.enable_key_rotation == true
    error_message = "The data-store KMS key must rotate."
  }

  assert {
    condition     = aws_kms_key.data.rotation_period_in_days == 365
    error_message = "The data-store KMS key must rotate annually (NFR-016)."
  }
}

run "relational_store_is_encrypted" {
  command = plan

  assert {
    condition     = aws_db_instance.this.storage_encrypted == true
    error_message = "The relational store must have storage encryption enabled."
  }

  assert {
    condition     = aws_db_instance.this.publicly_accessible == false
    error_message = "The relational store must not be publicly accessible."
  }

  assert {
    condition     = aws_db_instance.this.manage_master_user_password == true
    error_message = "RDS must manage the master password in Secrets Manager."
  }
}

run "cache_is_encrypted_in_transit_and_at_rest" {
  command = plan

  assert {
    condition     = aws_elasticache_replication_group.this.at_rest_encryption_enabled == "true"
    error_message = "Redis must encrypt data at rest."
  }

  assert {
    condition     = aws_elasticache_replication_group.this.transit_encryption_enabled == true
    error_message = "Redis must encrypt data in transit."
  }

  assert {
    condition     = aws_elasticache_replication_group.this.auth_token_update_strategy == "ROTATE"
    error_message = "Redis must accept a rotated auth token."
  }
}

run "object_store_is_private_and_encrypted" {
  command = plan

  assert {
    condition     = aws_s3_bucket_public_access_block.objects.block_public_acls == true && aws_s3_bucket_public_access_block.objects.block_public_policy == true && aws_s3_bucket_public_access_block.objects.ignore_public_acls == true && aws_s3_bucket_public_access_block.objects.restrict_public_buckets == true
    error_message = "The object-store bucket must block every public access path."
  }

  assert {
    condition = length([
      for rule in aws_s3_bucket_server_side_encryption_configuration.objects.rule : rule
      if length([
        for default in rule.apply_server_side_encryption_by_default : default
        if default.sse_algorithm == "aws:kms"
      ]) > 0
    ]) == 1
    error_message = "The object-store bucket must default to SSE-KMS."
  }

  assert {
    condition = length([
      for rule in aws_s3_bucket_server_side_encryption_configuration.objects.rule : rule
      if rule.bucket_key_enabled == true
    ]) == 1
    error_message = "The object-store bucket must use an S3 bucket key."
  }

  assert {
    condition     = aws_ebs_encryption_by_default.this.enabled == true
    error_message = "EBS volumes must be encrypted by default in the region."
  }
}
