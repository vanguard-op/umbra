locals {
  name = "${var.name_prefix}-${var.environment}"
  tags = merge(
    {
      Project     = "umbra"
      Environment = var.environment
      Region      = var.region
      ManagedBy   = "terraform"
    },
    var.tags,
  )
}

module "network" {
  source = "../../modules/network"

  name                 = local.name
  cidr_block           = var.vpc_cidr
  availability_zones   = var.availability_zones
  public_subnet_cidrs  = var.public_subnet_cidrs
  private_subnet_cidrs = var.private_subnet_cidrs
  tags                 = local.tags
}

module "secrets" {
  source = "../../modules/secrets"

  name                        = local.name
  environment                 = var.environment
  secret_recovery_window_days = var.secret_recovery_window_days
  rotation_webhook_url        = var.rotation_webhook_url
  redis_auth_token_length     = 64
  rotation_days               = 90
  tags                        = local.tags
}

module "data" {
  source = "../../modules/data"

  name                           = local.name
  environment                    = var.environment
  vpc_id                         = module.network.vpc_id
  private_subnet_ids             = module.network.private_subnet_ids
  database_security_group_id     = module.network.database_security_group_id
  cache_security_group_id        = module.network.cache_security_group_id
  database_instance_class        = var.database_instance_class
  database_engine_version        = var.database_engine_version
  database_allocated_storage     = var.database_allocated_storage
  database_max_allocated_storage = var.database_max_allocated_storage
  database_multi_az              = var.database_multi_az
  database_backup_retention_days = var.database_backup_retention_days
  database_deletion_protection   = var.database_deletion_protection
  database_name                  = "umbra"
  redis_node_type                = var.redis_node_type
  redis_engine_version           = var.redis_engine_version
  redis_num_cache_clusters       = var.redis_num_cache_clusters
  redis_snapshot_retention_days  = var.redis_snapshot_retention_days
  redis_auth_token               = module.secrets.redis_auth_token
  bucket_force_destroy           = var.bucket_force_destroy
  log_retention_days             = var.log_retention_days
  tags                           = local.tags
}

module "ingress" {
  source = "../../modules/ingress"

  providers = {
    aws        = aws
    aws.global = aws.global
  }

  name                      = local.name
  domain_name               = var.domain_name
  hosted_zone_id            = var.hosted_zone_id
  subject_alternative_names = var.subject_alternative_names
  vpc_id                    = module.network.vpc_id
  public_subnet_ids         = module.network.public_subnet_ids
  alb_security_group_id     = module.network.alb_security_group_id
  target_port               = 8000
  health_check_path         = "/health"
  cloudfront_price_class    = var.cloudfront_price_class
  deletion_protection       = var.database_deletion_protection
  tags                      = local.tags
}
