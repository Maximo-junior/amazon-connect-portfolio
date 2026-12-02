provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Project = "Ares"
      Env     = "dev"
      Owner   = "maximo"
      Projeto = "P11"
      TTL     = var.ttl
    }
  }
}
