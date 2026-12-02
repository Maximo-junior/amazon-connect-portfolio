# AR_LF_Paciente_IdentificarV2: identifica o paciente pelo telefone do WhatsApp
# (HMAC no GSI_TelefoneHmac) ou pelo codigo informado no chat web.
# Menor privilegio: GetItem na tabela, Query so no indice, leitura de um
# unico parametro SSM e Decrypt da chave aws/ssm apenas via SSM.

data "aws_kms_alias" "ssm" {
  name = "alias/aws/ssm"
}

locals {
  param_chave_hmac = "/ares/dev/pacientes/hmac-telefone"
}

data "aws_iam_policy_document" "paciente" {
  statement {
    sid       = "LerPacientePorCodigo"
    actions   = ["dynamodb:GetItem"]
    resources = [aws_dynamodb_table.pacientes.arn]
  }

  statement {
    sid       = "BuscarPorTelefoneHmac"
    actions   = ["dynamodb:Query"]
    resources = ["${aws_dynamodb_table.pacientes.arn}/index/GSI_TelefoneHmac"]
  }

  statement {
    sid       = "LerChaveHmac"
    actions   = ["ssm:GetParameter"]
    resources = ["arn:aws:ssm:${var.aws_region}:${data.aws_caller_identity.atual.account_id}:parameter${local.param_chave_hmac}"]
  }

  statement {
    sid       = "DecifrarChaveViaSsm"
    actions   = ["kms:Decrypt"]
    resources = [data.aws_kms_alias.ssm.target_key_arn]
    condition {
      test     = "StringEquals"
      variable = "kms:ViaService"
      values   = ["ssm.${var.aws_region}.amazonaws.com"]
    }
  }
}

module "lambda_paciente" {
  source = "../../modules/lambda-function"

  nome                = "AR_LF_Paciente_IdentificarV2"
  source_dir          = "${path.module}/../../../lambda/AR_LF_Paciente_IdentificarV2"
  role_name           = "AR_ROLE_Lambda_Paciente"
  log_policy_name     = "AR_POL_LogsPaciente"
  politica_extra_name = "AR_POL_PacienteIdentificar"
  politica_extra_json = data.aws_iam_policy_document.paciente.json
  connect_instance_id = data.aws_connect_instance.ares.id

  variaveis_ambiente = {
    TABELA_PACIENTES = aws_dynamodb_table.pacientes.name
    INDICE_TELEFONE  = "GSI_TelefoneHmac"
    PARAM_CHAVE_HMAC = local.param_chave_hmac
  }
}
