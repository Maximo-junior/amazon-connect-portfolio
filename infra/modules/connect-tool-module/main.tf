# Flow module do Amazon Connect usado como ferramenta pela IA:
# Lambda -> Return Sucesso (repassa a resposta) | Return Falha Segura (valores fixos).
# Opcional (gravar_atributos): Lambda -> Compare status -> UpdateContactAttributes -> Return.
# Estrutura copiada dos modulos exportados do console (passos 9a e 9d).

locals {
  # A Lambda recebe cada entrada com o mesmo nome: texto <- $.Modules.Input.texto
  parametros_lambda = { for nome, _ in var.entradas : nome => "$.Modules.Input.${nome}" }

  # Return Sucesso repassa cada campo da resposta da Lambda
  resultado_sucesso = { for nome, _ in var.saidas : nome => "$.External.${nome}" }

  grava = var.gravar_atributos != null

  # Depois da Lambda: direto para o Return, ou primeiro confere o status
  apos_lambda = local.grava ? "Verificar Status" : "Return Sucesso"

  # try(): o Terraform avalia a lista inteira antes de filtrar; sem gravar_atributos,
  # var.gravar_atributos e null e acessar .quando_status daria erro.
  quando_status = try(var.gravar_atributos.quando_status, "")
  atributos     = try(var.gravar_atributos.atributos, {})

  acoes_gravacao = [
    {
      Identifier = "Verificar Status"
      Type       = "Compare"
      Parameters = { ComparisonValue = "$.External.status" }
      Transitions = {
        NextAction = "Return Sucesso"
        Conditions = [{
          NextAction = "Gravar Atributos"
          Condition  = { Operator = "Equals", Operands = [local.quando_status] }
        }]
        Errors = [{ ErrorType = "NoMatchingCondition", NextAction = "Return Sucesso" }]
      }
    },
    {
      Identifier = "Gravar Atributos"
      Type       = "UpdateContactAttributes"
      Parameters = {
        TargetContact = "Current"
        Attributes    = { for atributo, campo in local.atributos : atributo => "$.External.${campo}" }
      }
      Transitions = {
        NextAction = "Return Sucesso"
        Errors     = [{ ErrorType = "NoMatchingError", NextAction = "Return Falha Segura" }]
      }
    },
  ]

  metadados_gravacao = { for nome, meta in {
    "Verificar Status" = { isFriendlyName = true, position = { x = 400, y = 40 } }
    "Gravar Atributos" = { isFriendlyName = true, position = { x = 640, y = 40 } }
  } : nome => meta if local.grava }

  # Sem gravacao, as posicoes ficam iguais as da versao anterior do modulo
  # (mudar so a posicao ja alteraria o conteudo dos modulos existentes).
  x_returns = local.grava ? 880 : 420

  content = {
    Version     = "2019-10-30"
    StartAction = "Lambda"
    Metadata = {
      entryPointPosition = { x = 40, y = 40 }
      Annotations        = []
      ActionMetadata = merge({
        "Lambda"              = { isFriendlyName = true, position = { x = 160, y = 40 } }
        "Return Sucesso"      = { isFriendlyName = true, position = { x = local.x_returns, y = 40 } }
        "Return Falha Segura" = { isFriendlyName = true, position = { x = local.x_returns, y = 200 } }
      }, local.metadados_gravacao)
    }
    # "for ... if" em vez de concat/ternario: os blocos tem formatos diferentes.
    # Sem gravar_atributos, Verificar Status e Gravar Atributos ficam de fora.
    Actions = [for acao in [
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
          NextAction = local.apos_lambda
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
      local.acoes_gravacao[0],
      local.acoes_gravacao[1],
    ] : acao if local.grava || !contains(["Verificar Status", "Gravar Atributos"], acao.Identifier)]
    Settings = {
      InputParameters  = []
      OutputParameters = []
      Transitions = [
        { Description = "", DisplayName = "Success", ReferenceName = "Success" },
        { Description = "", DisplayName = "Error", ReferenceName = "Error" },
      ]
    }
  }

  obrigatorias = var.entradas_obrigatorias != null ? var.entradas_obrigatorias : keys(var.entradas)

  # JSON Schema v4 nao aceita "required": [] vazio; so entra quando ha obrigatorias.
  schema_entrada = merge(
    {
      type       = "object"
      properties = { for nome, desc in var.entradas : nome => { type = "string", description = desc } }
    },
    { for k, v in { required = local.obrigatorias } : k => v if length(local.obrigatorias) > 0 }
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
    precondition {
      condition     = alltrue([for campo in values(local.atributos) : contains(keys(var.saidas), campo)])
      error_message = "gravar_atributos so pode usar campos que existem em saidas."
    }
    precondition {
      condition     = !local.grava || contains(keys(var.saidas), "status")
      error_message = "gravar_atributos exige um campo status nas saidas."
    }
  }
}

# Versao publicada (snapshot imutavel). E o que a aplicacao do designer referencia.
resource "awscc_connect_contact_flow_module_version" "this" {
  contact_flow_module_id = awscc_connect_contact_flow_module.this.contact_flow_module_arn
  description            = var.descricao_versao
}
