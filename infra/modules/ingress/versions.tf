terraform {
  required_version = "~> 1.17.3"

  required_providers {
    aws = {
      source                = "hashicorp/aws"
      version               = "~> 6.75.0"
      configuration_aliases = [aws.global]
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.9.1"
    }
  }
}
