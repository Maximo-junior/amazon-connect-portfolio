variable "aws_region" {
  description = "Regiao da conta Ares (mesma da instancia ares-saude-v2)."
  type        = string
  default     = "us-east-1"
}

variable "sufixo_bucket" {
  description = "Sufixo curto para deixar o nome do bucket unico no mundo."
  type        = string

  validation {
    condition     = can(regex("^[a-z0-9]{3,8}$", var.sufixo_bucket))
    error_message = "Use de 3 a 8 caracteres, so letras minusculas e numeros."
  }
}

variable "ttl" {
  description = "Tag TTL. O bucket de estado e permanente."
  type        = string
  default     = "permanente"
}
