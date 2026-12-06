# Production EU environment inputs. No value here is a credential.
# Owner data stays in eu-central-1; nothing replicates to Production US.
region      = "eu-central-1"
environment = "production-eu"
name_prefix = "umbra"

# The API is api.eu.umbra.app; the ALB origin is origin.eu.umbra.app. Supply
# the Route 53 zone ID to create the records and validate the certificates.
domain_name    = "eu.umbra.app"
hosted_zone_id = ""

vpc_cidr             = "10.50.0.0/16"
availability_zones   = ["eu-central-1a", "eu-central-1b", "eu-central-1c"]
public_subnet_cidrs  = ["10.50.0.0/24", "10.50.1.0/24", "10.50.2.0/24"]
private_subnet_cidrs = ["10.50.10.0/24", "10.50.11.0/24", "10.50.12.0/24"]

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
rotation_webhook_url        = "https://api.eu.umbra.app/internal/secret-rotation"
cloudfront_price_class      = "PriceClass_All"
log_retention_days          = 400
