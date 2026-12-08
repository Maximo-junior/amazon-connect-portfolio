# AR_LF_Historico_Consultar: recontato nas ultimas 48 horas.
# Menor privilegio: so Query na AR_TB_HistoricoContatos.

data "aws_iam_policy_document" "historico_consultar" {
  statement {
    sid       = "LerHistoricoDoPaciente"
    actions   = ["dynamodb:Query"]
    resources = [aws_dynamodb_table.historico_contatos.arn]
  }
}

module "lambda_historico_consultar" {
  source = "../../modules/lambda-function"

  nome                = "AR_LF_Historico_Consultar"
  source_dir          = "${path.module}/../../../lambda/AR_LF_Historico_Consultar"
  role_name           = "AR_ROLE_Lambda_HistoricoConsultar"
  log_policy_name     = "AR_POL_LogsHistoricoConsultar"
  politica_extra_name = "AR_POL_HistoricoConsultar"
  politica_extra_json = data.aws_iam_policy_document.historico_consultar.json
  connect_instance_id = data.aws_connect_instance.ares.id

  variaveis_ambiente = {
    TABELA_HISTORICO = aws_dynamodb_table.historico_contatos.name
  }
}
