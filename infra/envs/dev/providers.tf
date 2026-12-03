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

# awscc: provider gerado a partir do CloudFormation. Usado so onde o provider
# aws nao tem suporte (flow modules com invocacao externa, schema e versoes).
# Nao tem default_tags como o aws: tags vao em cada recurso.
provider "awscc" {
  region = var.aws_region
}
