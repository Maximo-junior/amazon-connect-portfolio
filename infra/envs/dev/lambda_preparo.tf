# AR_LF_Preparo_Consultar: texto de preparo aprovado por codigo de exame.
# Menor privilegio: so GetItem na AR_TB_PreparoExames.

data "aws_iam_policy_document" "preparo" {
  statement {
    sid       = "LerPreparoAprovado"
    actions   = ["dynamodb:GetItem"]
    resources = [aws_dynamodb_table.preparo_exames.arn]
  }
}

module "lambda_preparo" {
  source = "../../modules/lambda-function"

  nome                = "AR_LF_Preparo_Consultar"
  source_dir          = "${path.module}/../../../lambda/AR_LF_Preparo_Consultar"
  role_name           = "AR_ROLE_Lambda_PreparoConsultar"
  log_policy_name     = "AR_POL_LogsPreparoConsultar"
  politica_extra_name = "AR_POL_PreparoConsultar"
  politica_extra_json = data.aws_iam_policy_document.preparo.json
  connect_instance_id = data.aws_connect_instance.ares.id

  variaveis_ambiente = {
    TABELA_PREPARO = aws_dynamodb_table.preparo_exames.name
    IDIOMA_PADRAO  = local.idioma_padrao
  }
}
