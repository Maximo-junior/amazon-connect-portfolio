# Fluxo de guia da atendente (P11 passo 13). Disparado pelo evento
# DefaultAgentUI (Set event flow) do AR_CF_Inbound_RecepcaoDigitalIA: abre a
# AR_VW_Ficha_RecepcaoIA v1 no workspace com os atributos gravados pelo fluxo
# principal. Mesmo formato do AR_FL_Guia_Atendente do P10 (ShowView ->
# Disconnect), que continua ligado ao fluxo antigo para o rollback do passo 14.
# Os nomes da esquerda (ViewData) sao os campos $.<nome> do template da view.

locals {
  guia_show_view_id  = "a1f00001-0000-4000-8000-000000000001"
  guia_disconnect_id = "a1f00001-0000-4000-8000-000000000002"

  guia_recepcao_ia = {
    Version     = "2019-10-30"
    StartAction = local.guia_show_view_id
    Metadata    = {}
    Actions = [
      {
        Identifier = local.guia_show_view_id
        Type       = "ShowView"
        Parameters = {
          ViewResource = {
            Id = awscc_connect_view_version.ficha_recepcao_ia_v1.view_version_arn
          }
          InvocationTimeLimitSeconds = "300"
          ViewData = {
            paciente_nome       = "$.Attributes.primeiroNome"
            paciente_id         = "$.Attributes.pacienteId"
            canal               = "$.Attributes.canal"
            idioma              = "$.Attributes.idioma"
            motivo              = "$.Attributes.motivoContato"
            emergencia          = "$.Attributes.emergencia"
            categoria_seguranca = "$.Attributes.categoriaSeguranca"
            resumo_ia           = "$.Attributes.resumoIA"
          }
        }
        Transitions = {
          NextAction = local.guia_disconnect_id
          Errors = [
            { NextAction = local.guia_disconnect_id, ErrorType = "NoMatchingCondition" },
            { NextAction = local.guia_disconnect_id, ErrorType = "NoMatchingError" },
            { NextAction = local.guia_disconnect_id, ErrorType = "TimeLimitExceeded" },
          ]
        }
      },
      {
        Identifier  = local.guia_disconnect_id
        Type        = "DisconnectParticipant"
        Parameters  = {}
        Transitions = {}
      },
    ]
  }
}

resource "aws_connect_contact_flow" "guia_recepcao_ia" {
  instance_id = data.aws_connect_instance.ares.id
  name        = "AR_CF_Guia_RecepcaoIA"
  description = "Guia da atendente: abre a AR_VW_Ficha_RecepcaoIA v1 (evento DefaultAgentUI do AR_CF_Inbound_RecepcaoDigitalIA). P11."
  type        = "CONTACT_FLOW"
  content     = jsonencode(local.guia_recepcao_ia)
}

output "fluxo_guia_recepcao_ia_id" {
  description = "Id do fluxo de guia (para o Set event flow no console)."
  value       = aws_connect_contact_flow.guia_recepcao_ia.contact_flow_id
}
