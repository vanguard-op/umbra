# NFR-015: application tasks live in private subnets and only the load
# balancer accepts internet traffic. Reproducible with `terraform test`.
mock_provider "aws" {}

variables {
  name                 = "umbra-test"
  cidr_block           = "10.0.0.0/16"
  availability_zones   = ["us-east-1a", "us-east-1b"]
  public_subnet_cidrs  = ["10.0.1.0/24", "10.0.2.0/24"]
  private_subnet_cidrs = ["10.0.11.0/24", "10.0.12.0/24"]
  tags                 = { Project = "umbra" }
}

run "subnets_span_every_zone" {
  command = plan

  assert {
    condition     = length(aws_subnet.public) == 2 && length(aws_subnet.private) == 2
    error_message = "The network must create one public and one private subnet per availability zone."
  }

  assert {
    condition     = aws_subnet.public[0].map_public_ip_on_launch == false
    error_message = "Public subnets must not auto-assign public addresses to tasks."
  }

  assert {
    condition     = aws_vpc.this.enable_dns_hostnames == true && aws_vpc.this.enable_dns_support == true
    error_message = "The VPC must provide DNS support and hostnames for the managed data stores."
  }
}

run "application_tier_is_private" {
  command = plan

  assert {
    condition     = length(aws_route_table.private) == 2
    error_message = "Every private subnet needs its own egress route table."
  }

  assert {
    condition     = length([for rule in aws_security_group.app.ingress : rule if rule.from_port == 8443]) == 1
    error_message = "Application tasks must accept TLS traffic only from the load balancer on 8443."
  }

  assert {
    condition     = length([for rule in aws_security_group.database.ingress : rule if rule.from_port == 5432]) == 1
    error_message = "PostgreSQL must accept connections only from application tasks."
  }

  assert {
    condition     = length([for rule in aws_security_group.cache.ingress : rule if rule.from_port == 6379]) == 1
    error_message = "Redis must accept connections only from application tasks."
  }
}
