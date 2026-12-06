# One-time remote-state bootstrap inputs. No value here is a credential.
region            = "us-east-1"
state_bucket_name = "umbra-terraform-state-vanguard"
lock_table_name   = "umbra-terraform-state-lock"
state_kms_alias   = "alias/umbra-terraform-state"
