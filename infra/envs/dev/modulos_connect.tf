# Flow modules do P11 usados como ferramentas pela IA (passo 9).
# Provider awscc: o provider aws nao suporta invocacao externa, schema (settings)
# nem versoes de modulo. Conteudo e schema ficam em connect/modules/<nome>/,
# exportados do console; o ARN da Lambda entra pelo templatefile.

locals {
  pasta_modulos = "${path.module}/../../../connect/modules"
}

resource "awscc_connect_contact_flow_module" "verificar_emergencia" {
  instance_arn = data.aws_connect_instance.ares.arn
  name         = "AR_MOD_VerificarEmergencia"
  description  = "Ferramenta de seguranca clinica (camada 2). Chama AR_LF_Emergencia_Verificar e devolve status, categoria e mensagemOrientacao no idioma do contato. ADR-P11-03."
  content = templatefile("${local.pasta_modulos}/AR_MOD_VerificarEmergencia/content.json.tftpl", {
    lambda_arn = module.lambda_emergencia.function_arn
  })
  settings = file("${local.pasta_modulos}/AR_MOD_VerificarEmergencia/settings.json")
  external_invocation_configuration = {
    enabled = true
  }
}

resource "awscc_connect_contact_flow_module_version" "verificar_emergencia_v1" {
  contact_flow_module_id = awscc_connect_contact_flow_module.verificar_emergencia.contact_flow_module_arn
  description            = "v1 - criado no console para aprendizado; sera substituido pela versao do Terraform (awscc)"
}
