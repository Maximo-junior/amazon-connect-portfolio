variable "instance_arn" {
  description = "ARN da instancia do Amazon Connect."
  type        = string
}

variable "nome" {
  description = "Nome do flow module (padrao AR_MOD_<Nome>)."
  type        = string
}

variable "descricao" {
  description = "Descricao do modulo (sem acentos, ate 500 caracteres)."
  type        = string
}

variable "lambda_arn" {
  description = "ARN da Lambda chamada pelo modulo (associada a instancia)."
  type        = string
}

variable "entradas" {
  description = "Campos de entrada (nome => descricao para a IA). Cada um vira parametro da Lambda com o mesmo nome. Pode ser vazio."
  type        = map(string)
  default     = {}

  validation {
    condition     = alltrue([for d in values(var.entradas) : length(d) <= 128])
    error_message = "O Connect aceita no maximo 128 caracteres na descricao de cada campo."
  }
}

variable "entradas_obrigatorias" {
  description = "Quais entradas sao obrigatorias. null = todas."
  type        = list(string)
  default     = null
}

variable "saidas" {
  description = "Campos de saida (nome => descricao para a IA). Devem ter o mesmo nome das chaves que a Lambda devolve."
  type        = map(string)

  validation {
    condition     = alltrue([for d in values(var.saidas) : length(d) <= 128])
    error_message = "O Connect aceita no maximo 128 caracteres na descricao de cada campo."
  }
}

variable "saida_falha" {
  description = "Valores fixos devolvidos quando a Lambda falha (falha segura). Mesmas chaves de saidas."
  type        = map(string)

  validation {
    condition     = length(var.saida_falha) > 0
    error_message = "Defina os valores de falha segura."
  }
}

variable "timeout_segundos" {
  description = "Timeout da Lambda dentro do modulo (o console aceita de 1 a 8)."
  type        = number
  default     = 3

  validation {
    condition     = var.timeout_segundos >= 1 && var.timeout_segundos <= 8
    error_message = "O timeout da Lambda num flow module vai de 1 a 8 segundos."
  }
}

variable "descricao_versao" {
  description = "Descricao da versao publicada."
  type        = string
}

variable "tags" {
  description = "Tags do modulo (o awscc nao tem default_tags)."
  type        = map(string)
  default     = {}
}

variable "gravar_atributos" {
  description = "Opcional: quando a Lambda devolver status = quando_status, grava atributos no contato (atributo => campo da resposta). Em qualquer outro status, nada e gravado."
  type = object({
    quando_status = string
    atributos     = map(string)
  })
  default = null
}
