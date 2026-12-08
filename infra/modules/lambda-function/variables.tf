variable "nome" {
  description = "Nome da funcao (padrao AR_LF_<Dominio>_<Acao>)."
  type        = string
}

variable "source_dir" {
  description = "Pasta com o codigo da Lambda. A subpasta tests/ fica fora do pacote."
  type        = string
}

variable "role_name" {
  description = "Nome da role IAM (padrao AR_ROLE_Lambda_<Nome>)."
  type        = string
}

variable "log_policy_name" {
  description = "Nome da politica inline de logs (padrao AR_POL_Logs<Nome>)."
  type        = string
}

variable "runtime" {
  type    = string
  default = "python3.12"
}

variable "handler" {
  type    = string
  default = "lambda_function.lambda_handler"
}

variable "timeout" {
  description = "Segundos. O Connect espera no maximo 8; a Ares usa 3."
  type        = number
  default     = 3
}

variable "memory_size" {
  type    = number
  default = 128
}

variable "log_retention_days" {
  type    = number
  default = 14
}

variable "variaveis_ambiente" {
  description = "Variaveis de ambiente da funcao. Nunca coloque segredos aqui."
  type        = map(string)
  default     = {}
}

variable "politica_extra_json" {
  description = "Politica IAM adicional (JSON), so com o que esta funcao precisa. null = nenhuma."
  type        = string
  default     = null
}

variable "politica_extra_name" {
  description = "Nome da politica adicional (padrao AR_POL_<Nome>)."
  type        = string
  default     = null
}

variable "connect_instance_id" {
  description = "Se informado, associa a funcao a instancia do Connect."
  type        = string
  default     = null
}


variable "arquitetura" {
  description = "arm64 (padrao do P11) ou x86_64 (Lambdas herdadas do P10)."
  type        = string
  default     = "arm64"
}


variable "tags" {
  description = "Tags proprias do recurso; sobrescrevem as default_tags (ex.: Projeto e TTL de recursos herdados)."
  type        = map(string)
  default     = {}
}


variable "layers" {
  description = "ARNs de Lambda layers (ex.: AR_LAYER_Idiomas). Vazio = nenhuma."
  type        = list(string)
  default     = []
}
