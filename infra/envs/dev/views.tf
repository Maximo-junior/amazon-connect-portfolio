# View da atendente para o fluxo AR_CF_Inbound_RecepcaoDigitalIA (passo 13).
# Provider awscc (AWS::Connect::View): o provider aws nao tem recurso de view.
# A view nao le atributos do contato: os campos $.<nome> do template sao os
# dados que o bloco Show view do fluxo de guia passa (paciente_nome,
# paciente_id, canal, idioma, motivo, emergencia, categoria_seguranca,
# resumo_ia). A AR_VW_Ficha_Paciente (P10) continua no console, ligada ao
# fluxo antigo, para o rollback do passo 14.

resource "awscc_connect_view" "ficha_recepcao_ia" {
  instance_arn = data.aws_connect_instance.ares.arn
  name         = "AR_VW_Ficha_RecepcaoIA"
  description  = "Ficha da atendente com o contexto da recepcionista de IA (motivo, emergencia, resumo). P11."
  template     = file("${path.module}/../../../connect/views/AR_VW_Ficha_RecepcaoIA/template.json")
  actions      = ["ActionSelected"]

  tags = [for k, v in local.tags_modulos : { key = k, value = v }]
}

# Versao publicada e imutavel: o fluxo de guia aponta para ela, nao para $LATEST.
resource "awscc_connect_view_version" "ficha_recepcao_ia_v1" {
  view_arn             = awscc_connect_view.ficha_recepcao_ia.view_arn
  version_description  = "v1 - criada pelo Terraform (P11 passo 13)"
  view_content_sha_256 = awscc_connect_view.ficha_recepcao_ia.view_content_sha_256

  # A API devolve o view_arn com o qualificador da versao (":1") na leitura,
  # diferente do ARN sem qualificador da configuracao. Sem isto, todo plan
  # recria a versao (destroy v1 + create v2). Achado 94 do passo 13.
  lifecycle {
    ignore_changes = [view_arn]
  }
}

output "view_ficha_recepcao_ia_id" {
  description = "Id da view (o ARN completo nao vai para evidencias)."
  value       = awscc_connect_view.ficha_recepcao_ia.view_id
}
