# O bloco backend nao aceita variaveis: os valores ficam escritos aqui.
terraform {
  backend "s3" {
    bucket       = "ares-dev-tfstate-mmsj26"
    key          = "envs/dev/terraform.tfstate"
    region       = "us-east-1"
    encrypt      = true
    use_lockfile = true
  }
}
