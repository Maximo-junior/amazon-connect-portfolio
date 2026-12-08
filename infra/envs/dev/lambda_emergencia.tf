# AR_LF_Emergencia_Verificar: regra deterministica de seguranca clinica.
# Agora usa o modulo lambda-function. Os blocos "moved" avisam o Terraform
# que os recursos so mudaram de endereco no codigo: nada e recriado.

data "aws_caller_identity" "atual" {}

module "lambda_emergencia" {
  source = "../../modules/lambda-function"

  nome                = "AR_LF_Emergencia_Verificar"
  source_dir          = "${path.module}/../../../lambda/AR_LF_Emergencia_Verificar"
  role_name           = "AR_ROLE_Lambda_Emergencia"
  log_policy_name     = "AR_POL_LogsEmergencia"
  connect_instance_id = data.aws_connect_instance.ares.id
  layers              = [aws_lambda_layer_version.idiomas.arn]
}

moved {
  from = aws_iam_role.lambda_emergencia
  to   = module.lambda_emergencia.aws_iam_role.this
}

moved {
  from = aws_cloudwatch_log_group.emergencia
  to   = module.lambda_emergencia.aws_cloudwatch_log_group.this
}

moved {
  from = aws_iam_role_policy.logs_emergencia
  to   = module.lambda_emergencia.aws_iam_role_policy.logs
}

moved {
  from = aws_lambda_function.emergencia
  to   = module.lambda_emergencia.aws_lambda_function.this
}

moved {
  from = aws_connect_lambda_function_association.emergencia
  to   = module.lambda_emergencia.aws_connect_lambda_function_association.this[0]
}
