variable "aws_region" {
  description = "Regiao da instancia ares-saude-v2."
  type        = string
  default     = "us-east-1"
}

variable "connect_instance_alias" {
  description = "Alias da instancia do Connect (diverge da convencao ares-saude-dev; ver ADR)."
  type        = string
  default     = "ares-saude-v2"
}

variable "ttl" {
  description = "Data de revisao dos recursos de teste do P11."
  type        = string
  default     = "2027-01-31"
}
