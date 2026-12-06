# NFR-015: TLS 1.3-only origin listener, a one-year HSTS policy, and an origin
# that rejects requests which bypass CloudFront. `terraform test` is the
# reproducible check; no prose assertion stands in for it.
mock_provider "aws" {}
mock_provider "aws" {
  alias = "global"
}

variables {
  name                      = "umbra-test"
  domain_name               = "umbra.test"
  hosted_zone_id            = ""
  vpc_id                    = "vpc-0123456789abcdef0"
  public_subnet_ids         = ["subnet-0123456789abcdef0", "subnet-0123456789abcdef1"]
  alb_security_group_id     = "sg-0123456789abcdef0"
  deletion_protection       = false
  cloudfront_price_class    = "PriceClass_100"
  target_port               = 8000
  health_check_path         = "/health"
  subject_alternative_names = []
  tags                      = { Project = "umbra" }
}

run "origin_listener_accepts_tls13_only" {
  command = plan

  assert {
    condition     = aws_lb_listener.https.ssl_policy == "ELBSecurityPolicy-TLS13-1-3-2021-06"
    error_message = "The origin listener must use the TLS 1.3-only ELB security policy."
  }

  assert {
    condition     = aws_lb_listener.http.default_action[0].redirect[0].protocol == "HTTPS"
    error_message = "Port 80 must redirect to HTTPS."
  }
}

run "edge_sets_hsts_for_one_year" {
  command = plan

  assert {
    condition     = aws_cloudfront_response_headers_policy.security.security_headers_config[0].strict_transport_security[0].access_control_max_age_sec == 31536000
    error_message = "HSTS max-age must be one year (31536000 seconds)."
  }

  assert {
    condition     = aws_cloudfront_response_headers_policy.security.security_headers_config[0].strict_transport_security[0].include_subdomains == true
    error_message = "HSTS must include subdomains."
  }

  assert {
    condition     = aws_cloudfront_distribution.this.default_cache_behavior[0].viewer_protocol_policy == "redirect-to-https"
    error_message = "CloudFront must redirect viewers to HTTPS."
  }

  assert {
    condition     = aws_cloudfront_distribution.this.viewer_certificate[0].minimum_protocol_version == "TLSv1.3_2025"
    error_message = "CloudFront viewers must negotiate TLS 1.3 only."
  }
}

run "origin_rejects_bypass_traffic" {
  command = plan

  assert {
    condition     = aws_lb_listener.https.default_action[0].type == "fixed-response"
    error_message = "The ALB default action must reject requests that bypass CloudFront."
  }

  assert {
    condition = length([
      for condition in aws_lb_listener_rule.cloudfront.condition : condition
      if length([
        for header in condition.http_header : header
        if header.http_header_name == "X-Umbra-Origin-Verify"
      ]) > 0
    ]) == 1
    error_message = "The ALB must forward only requests carrying the CloudFront origin header."
  }
}
