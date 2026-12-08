
# --- Modulos gerados pelo modulo reutilizavel connect-tool-module (passo 9c) ---

# As tags do provider aws (default_tags) sao reaproveitadas no awscc,
# que nao tem default_tags: uma unica fonte de verdade.
data "aws_default_tags" "atual" {}

locals {
  tags_modulos = data.aws_default_tags.atual.tags
}

module "mod_consultar_preparo" {
  source = "../../modules/connect-tool-module"

  instance_arn     = data.aws_connect_instance.ares.arn
  nome             = "AR_MOD_ConsultarPreparo"
  descricao        = "Ferramenta: texto de preparo aprovado de um exame, no idioma do contato. Chama AR_LF_Preparo_Consultar. ADR-P11-03."
  lambda_arn       = module.lambda_preparo.function_arn
  descricao_versao = "v1 - criado pelo Terraform (connect-tool-module)"
  tags             = local.tags_modulos

  entradas = {
    exameCodigo = "Codigo do exame, de uma lista fechada: GLICEMIA_JEJUM, HEMOGRAMA, COLESTEROL_TOTAL, URINA_TIPO1 ou TSH. Nunca o nome livre."
  }
  saidas = {
    status       = "Valores: ENCONTRADO, NAO_ENCONTRADO ou ERRO. Fora de ENCONTRADO, ofereca um atendente; nunca improvise preparo."
    nomeExame    = "Nome do exame no idioma do contato."
    textoPreparo = "Texto aprovado. Repasse ao paciente sem reescrever."
    versao       = "Versao do texto, para rastrear o que o paciente recebeu."
  }
  saida_falha = {
    status       = "ERRO"
    nomeExame    = ""
    textoPreparo = ""
    versao       = ""
  }
}

module "mod_registrar_pesquisa" {
  source = "../../modules/connect-tool-module"

  instance_arn     = data.aws_connect_instance.ares.arn
  nome             = "AR_MOD_RegistrarPesquisa"
  descricao        = "Ferramenta: grava a nota CSAT ou NPS do contato atual, de forma idempotente. Chama AR_LF_Pesquisa_Registrar."
  lambda_arn       = module.lambda_pesquisa.function_arn
  descricao_versao = "v1 - criado pelo Terraform (connect-tool-module)"
  tags             = local.tags_modulos

  entradas = {
    tipo = "Valores: CSAT ou NPS."
    nota = "Nota informada pelo paciente: 1 a 5 para CSAT, 0 a 10 para NPS. Envie so o numero."
  }
  saidas = {
    status = "Valores: REGISTRADO, JA_REGISTRADO, INVALIDO ou ERRO. Em INVALIDO, peca a nota de novo uma vez."
  }
  saida_falha = {
    status = "ERRO"
  }
}

module "mod_consultar_recontato" {
  source = "../../modules/connect-tool-module"

  instance_arn     = data.aws_connect_instance.ares.arn
  nome             = "AR_MOD_ConsultarRecontato"
  descricao        = "Ferramenta: diz se o paciente identificado falou com a Ares nas ultimas 48 horas. Le o pacienteId do contato. Chama AR_LF_Historico_Consultar."
  lambda_arn       = module.lambda_historico_consultar.function_arn
  descricao_versao = "v1 - criado pelo Terraform (connect-tool-module)"
  tags             = local.tags_modulos

  entradas = {}
  saidas = {
    status         = "Valores: COM_RECONTATO, SEM_RECONTATO ou ERRO."
    motivoAnterior = "Motivo do contato anterior: AGENDAMENTO, RESULTADOS, FINANCEIRO, PREPARO, PRIORITARIO ou OUTRO."
    canalAnterior  = "Canal do contato anterior: CHAT ou WHATSAPP."
    horasDesde     = "Horas desde o contato anterior (numero inteiro)."
  }
  saida_falha = {
    status         = "ERRO"
    motivoAnterior = ""
    canalAnterior  = ""
    horasDesde     = ""
  }
}


module "mod_identificar_paciente" {
  source = "../../modules/connect-tool-module"

  instance_arn     = data.aws_connect_instance.ares.arn
  nome             = "AR_MOD_IdentificarPaciente"
  descricao        = "Ferramenta: identifica o paciente pelo telefone do WhatsApp ou pelo codigo do chat web e grava pacienteId no contato. Chama AR_LF_Paciente_IdentificarV2."
  lambda_arn       = module.lambda_paciente.function_arn
  descricao_versao = "v1 - criado pelo Terraform (connect-tool-module com gravar_atributos)"
  tags             = local.tags_modulos

  entradas = {
    codigoPaciente = "Codigo de 4 a 10 digitos que o paciente informou no chat web. No WhatsApp, envie vazio: o telefone vem do contato."
  }
  entradas_obrigatorias = []

  saidas = {
    status       = "ENCONTRADO, NAO_ENCONTRADO ou ERRO. Fora de ENCONTRADO, nao invente dados: peca o codigo uma vez ou ofereca um atendente."
    pacienteId   = "Identificador interno. Ja gravado no contato quando ENCONTRADO; nao repita ao paciente."
    primeiroNome = "Primeiro nome do paciente, para cumprimentar. Vazio quando nao encontrado."
  }
  saida_falha = {
    status       = "ERRO"
    pacienteId   = ""
    primeiroNome = ""
  }

  # Vao para o contato so o que alguem usa (principio da necessidade):
  # pacienteId para as outras ferramentas (recontato, pesquisa, historico) e
  # primeiroNome para a ficha da atendente (AR_VW_Ficha_RecepcaoIA), que antes
  # mostrava "-" quando a identificacao era feita pela IA (achado 95). O
  # caminho do WhatsApp ja gravava o primeiroNome pelo fluxo principal.
  gravar_atributos = {
    quando_status = "ENCONTRADO"
    atributos = {
      pacienteId   = "pacienteId"
      primeiroNome = "primeiroNome"
    }
  }
}
