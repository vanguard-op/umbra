# The bucket and lock table are created once by global/bootstrap.
terraform {
  backend "s3" {
    bucket         = "umbra-terraform-state-vanguard"
    key            = "global/terraform.tfstate"
    region         = "us-east-1"
    dynamodb_table = "umbra-terraform-state-lock"
    # The bootstrap bucket default is SSE-KMS with the state key; the backend
    # leaves encryption unset so every object inherits that default.
  }
}
