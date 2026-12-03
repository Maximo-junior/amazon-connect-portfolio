# Flow module do Amazon Connect usado como ferramenta pela IA:
# Lambda -> Return Sucesso (repassa a resposta) | Return Falha Segura (valores fixos).
# Estrutura copiada do AR_MOD_VerificarEmergencia exportado do console (passo 9a).

locals {
  # A Lambda recebe cada entrada com o mesmo nome: texto <- $.Modules.Input.texto
  parametros_lambda = { for nome, _ in var.entradas : nome => "$.Modules.Input.${nome}" }

  # Return Sucesso repassa cada campo da resposta da Lambda
  resultado_sucesso = { for nome, _ in var.saidas : nome => "$.External.${nome}" }

  content = {
    Version     = "2019-10-30"
    StartAction = "Lambda"
    Metadata = {
      entryPointPosition = { x = 40, y = 40 }
      Annotations        = []
      ActionMetadata = {
        "Lambda"              = { isFriendlyName = true, position = { x = 160, y = 40 } }
        "Return Sucesso"      = { isFriendlyName = true, position = { x = 420, y = 40 } }
        "Return Falha Segura" = { isFriendlyName = true, position = { x = 420, y = 200 } }
      }
    }
    Actions = [
      {
        Identifier = "Lambda"
        Type       = "InvokeLambdaFunction"
        Parameters = {
          LambdaFunctionARN          = var.lambda_arn
          InvocationTimeLimitSeconds = tostring(var.timeout_segundos)
          InvocationType             = "SYNCHRONOUS"
          LambdaInvocationAttributes = local.parametros_lambda
          ResponseValidation         = { ResponseType = "STRING_MAP" }
        }
        Transitions = {
          NextAction = "Return Sucesso"
          Errors     = [{ ErrorType = "NoMatchingError", NextAction = "Return Falha Segura" }]
        }
      },
      {
        Identifier  = "Return Sucesso"
        Type        = "EndFlowModuleExecution"
        Parameters  = { ResultData = local.resultado_sucesso }
        Transitions = {}
      },
      {
        Identifier  = "Return Falha Segura"
        Type        = "EndFlowModuleExecution"
        Parameters  = { ResultData = var.saida_falha }
        Transitions = {}
      },
    ]
    Settings = {
      InputParameters  = []
      OutputParameters = []
      Transitions = [
        { Description = "", DisplayName = "Success", ReferenceName = "Success" },
        { Description = "", DisplayName = "Error", ReferenceName = "Error" },
      ]
    }
  }

  # JSON Schema v4 nao aceita "required": [] vazio; so entra quando ha entradas.
  schema_entrada = merge(
    {
      type       = "object"
      properties = { for nome, desc in var.entradas : nome => { type = "string", description = desc } }
    },
    { for k, v in { required = keys(var.entradas) } : k => v if length(var.entradas) > 0 }
  )

  settings = {
    input = {
      schema = local.schema_entrada
    }
    resultData = {
      schema = {
        type       = "object"
        properties = { for nome, desc in var.saidas : nome => { type = "string", description = desc } }
        required   = keys(var.saidas)
      }
    }
    transitions = { results = [] }
  }
}

resource "awscc_connect_contact_flow_module" "this" {
  instance_arn = var.instance_arn
  name         = var.nome
  description  = var.descricao
  content      = jsonencode(local.content)
  settings     = jsonencode(local.settings)

  external_invocation_configuration = {
    enabled = true
  }

  tags = length(var.tags) > 0 ? [for k, v in var.tags : { key = k, value = v }] : null

  lifecycle {
    precondition {
      condition     = toset(keys(var.saida_falha)) == toset(keys(var.saidas))
      error_message = "saida_falha precisa ter exatamente as mesmas chaves de saidas."
    }
  }
}

# Versao publicada (snapshot imutavel). E o que a aplicacao do designer referencia.
resource "awscc_connect_contact_flow_module_version" "this" {
  contact_flow_module_id = awscc_connect_contact_flow_module.this.contact_flow_module_arn
  description            = var.descricao_versao
}
