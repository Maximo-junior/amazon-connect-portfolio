# AR_LF_Historico_Registrar: grava o fim do contato (chamada pelo flow).
# Menor privilegio: so PutItem na AR_TB_HistoricoContatos (sem Update/Delete).

data "aws_iam_policy_document" "historico_registrar" {
  statement {
    sid       = "GravarHistorico"
    actions   = ["dynamodb:PutItem"]
    resources = [aws_dynamodb_table.historico_contatos.arn]
  }
}

module "lambda_historico_registrar" {
  source = "../../modules/lambda-function"

  nome                = "AR_LF_Historico_Registrar"
  source_dir          = "${path.module}/../../../lambda/AR_LF_Historico_Registrar"
  role_name           = "AR_ROLE_Lambda_HistoricoRegistrar"
  log_policy_name     = "AR_POL_LogsHistoricoRegistrar"
  politica_extra_name = "AR_POL_HistoricoRegistrar"
  politica_extra_json = data.aws_iam_policy_document.historico_registrar.json
  connect_instance_id = data.aws_connect_instance.ares.id

  variaveis_ambiente = {
    TABELA_HISTORICO = aws_dynamodb_table.historico_contatos.name
  }
}
