# Staging environment inputs. No value here is a credential.
# Staging mirrors production topology on synthetic data.
region      = "us-east-1"
environment = "staging"
name_prefix = "umbra"

# The API is api.staging.umbra.app; the ALB origin is
# origin.staging.umbra.app. Supply the Route 53 zone ID to create the records
# and validate the certificates, or leave it empty to manage DNS outside
# Terraform.
domain_name    = "staging.umbra.app"
hosted_zone_id = ""

vpc_cidr             = "10.30.0.0/16"
availability_zones   = ["us-east-1a", "us-east-1b", "us-east-1c"]
public_subnet_cidrs  = ["10.30.0.0/24", "10.30.1.0/24", "10.30.2.0/24"]
private_subnet_cidrs = ["10.30.10.0/24", "10.30.11.0/24", "10.30.12.0/24"]

database_instance_class        = "db.t4g.medium"
database_engine_version        = "16"
database_allocated_storage     = 200
database_max_allocated_storage = 1000
database_multi_az              = true
database_backup_retention_days = 14
database_deletion_protection   = true

redis_node_type               = "cache.t4g.medium"
redis_engine_version          = "7.1"
redis_num_cache_clusters      = 2
redis_snapshot_retention_days = 3

bucket_force_destroy        = false
secret_recovery_window_days = 30
rotation_webhook_url        = "https://api.staging.umbra.app/internal/secret-rotation"
cloudfront_price_class      = "PriceClass_100"
log_retention_days          = 90
