provider "aws" {
  region = var.region

  # The bootstrap root is applied once by an operator with a real role. CI
  # validates and plans it offline with this switch.
  skip_credentials_validation = var.offline_plan
  skip_requesting_account_id  = var.offline_plan
  skip_metadata_api_check     = var.offline_plan
}
