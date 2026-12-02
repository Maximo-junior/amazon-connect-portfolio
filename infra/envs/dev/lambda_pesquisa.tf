# AR_LF_Pesquisa_Registrar: criada no console no P10 e trazida para o
# Terraform por import. Fase 1: mesmo codigo, mesmo runtime e arquitetura.

data "aws_iam_policy_document" "pesquisa" {
  statement {
    effect    = "Allow"
    actions   = ["dynamodb:PutItem"]
    resources = [aws_dynamodb_table.pesquisas.arn]
  }
}

module "lambda_pesquisa" {
  source = "../../modules/lambda-function"

  nome                = "AR_LF_Pesquisa_Registrar"
  source_dir          = "${path.module}/../../../lambda/AR_LF_Pesquisa_Registrar"
  role_name           = "AR_ROLE_Lambda_Pesquisa"
  log_policy_name     = "AR_POL_LogsPesquisa"
  politica_extra_name = "AR_POL_PesquisasPut"
  politica_extra_json = data.aws_iam_policy_document.pesquisa.json
  connect_instance_id = data.aws_connect_instance.ares.id
  runtime             = "python3.13"
  arquitetura         = "x86_64"
  tags = {
    Projeto = "P10"
    TTL     = "permanente"
  }

  variaveis_ambiente = {
    TABLE_NAME = aws_dynamodb_table.pesquisas.name
  }
}

# Politica gerenciada ampla, herdada do P10. Importada agora para ser
# removida (desanexada) de forma controlada na fase 2.
resource "aws_iam_role_policy_attachment" "pesquisa_basic_execution" {
  role       = "AR_ROLE_Lambda_Pesquisa"
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

import {
  to = module.lambda_pesquisa.aws_iam_role.this
  id = "AR_ROLE_Lambda_Pesquisa"
}

import {
  to = module.lambda_pesquisa.aws_iam_role_policy.extra[0]
  id = "AR_ROLE_Lambda_Pesquisa:AR_POL_PesquisasPut"
}

import {
  to = module.lambda_pesquisa.aws_cloudwatch_log_group.this
  id = "/aws/lambda/AR_LF_Pesquisa_Registrar"
}

import {
  to = module.lambda_pesquisa.aws_lambda_function.this
  id = "AR_LF_Pesquisa_Registrar"
}

import {
  to = module.lambda_pesquisa.aws_connect_lambda_function_association.this[0]
  id = "${data.aws_connect_instance.ares.id},arn:aws:lambda:${var.aws_region}:${data.aws_caller_identity.atual.account_id}:function:AR_LF_Pesquisa_Registrar"
}

import {
  to = aws_iam_role_policy_attachment.pesquisa_basic_execution
  id = "AR_ROLE_Lambda_Pesquisa/arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}
