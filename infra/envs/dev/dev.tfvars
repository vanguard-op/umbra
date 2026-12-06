# Development environment inputs. No value here is a credential.
region      = "us-east-1"
environment = "dev"
name_prefix = "umbra"

# The API is api.dev.umbra.app; the ALB origin is origin.dev.umbra.app.
# Supply the Route 53 zone ID to create the records and validate the
# certificates, or leave it empty to manage DNS outside Terraform.
domain_name    = "dev.umbra.app"
hosted_zone_id = ""

vpc_cidr             = "10.20.0.0/16"
availability_zones   = ["us-east-1a", "us-east-1b"]
public_subnet_cidrs  = ["10.20.0.0/24", "10.20.1.0/24"]
private_subnet_cidrs = ["10.20.10.0/24", "10.20.11.0/24"]

database_instance_class        = "db.t4g.medium"
database_engine_version        = "16"
database_allocated_storage     = 100
database_max_allocated_storage = 500
database_multi_az              = false
database_backup_retention_days = 7
database_deletion_protection   = false

redis_node_type               = "cache.t4g.medium"
redis_engine_version          = "7.1"
redis_num_cache_clusters      = 1
redis_snapshot_retention_days = 1

bucket_force_destroy        = true
secret_recovery_window_days = 7
rotation_webhook_url        = ""
cloudfront_price_class      = "PriceClass_100"
log_retention_days          = 30
