# Production US environment inputs. No value here is a credential.
# Owner data stays in us-east-1; nothing replicates to Production EU.
region      = "us-east-1"
environment = "production-us"
name_prefix = "umbra"

# The API is api.umbra.app; the ALB origin is origin.umbra.app. Supply the
# Route 53 zone ID to create the records and validate the certificates.
domain_name    = "umbra.app"
hosted_zone_id = ""

vpc_cidr             = "10.40.0.0/16"
availability_zones   = ["us-east-1a", "us-east-1b", "us-east-1c"]
public_subnet_cidrs  = ["10.40.0.0/24", "10.40.1.0/24", "10.40.2.0/24"]
private_subnet_cidrs = ["10.40.10.0/24", "10.40.11.0/24", "10.40.12.0/24"]

database_instance_class        = "db.r6g.large"
database_engine_version        = "16"
database_allocated_storage     = 500
database_max_allocated_storage = 2000
database_multi_az              = true
database_backup_retention_days = 35
database_deletion_protection   = true

redis_node_type               = "cache.r6g.large"
redis_engine_version          = "7.1"
redis_num_cache_clusters      = 3
redis_snapshot_retention_days = 7

bucket_force_destroy        = false
secret_recovery_window_days = 30
rotation_webhook_url        = "https://api.umbra.app/internal/secret-rotation"
cloudfront_price_class      = "PriceClass_All"
log_retention_days          = 400
