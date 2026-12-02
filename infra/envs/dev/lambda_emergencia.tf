# AR_LF_Emergencia_Verificar: regra deterministica de seguranca clinica.
# Usada no flow (camada 1) e como ferramenta do agente (camada 2).

data "aws_caller_identity" "atual" {}

# Empacota so o codigo, sem a pasta de testes.
data "archive_file" "emergencia" {
  type        = "zip"
  source_dir  = "${path.module}/../../../lambda/AR_LF_Emergencia_Verificar"
  output_path = "${path.module}/build/AR_LF_Emergencia_Verificar.zip"
  excludes    = ["tests", "tests/test_emergencia.py", "__pycache__", ".pytest_cache"]
}

# Quem pode assumir a role: so o servico Lambda.
data "aws_iam_policy_document" "assume_lambda" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "lambda_emergencia" {
  name               = "AR_ROLE_Lambda_Emergencia"
  assume_role_policy = data.aws_iam_policy_document.assume_lambda.json
}

# Log com retencao definida. Criado antes da funcao para a Lambda nao criar um sem retencao.
resource "aws_cloudwatch_log_group" "emergencia" {
  name              = "/aws/lambda/AR_LF_Emergencia_Verificar"
  retention_in_days = 14
}

# Menor privilegio: so escrever no proprio log group. Nenhum acesso a banco.
data "aws_iam_policy_document" "logs_emergencia" {
  statement {
    actions   = ["logs:CreateLogStream", "logs:PutLogEvents"]
    resources = ["${aws_cloudwatch_log_group.emergencia.arn}:*"]
  }
}

resource "aws_iam_role_policy" "logs_emergencia" {
  name   = "AR_POL_LogsEmergencia"
  role   = aws_iam_role.lambda_emergencia.id
  policy = data.aws_iam_policy_document.logs_emergencia.json
}

resource "aws_lambda_function" "emergencia" {
  function_name    = "AR_LF_Emergencia_Verificar"
  role             = aws_iam_role.lambda_emergencia.arn
  runtime          = "python3.12"
  architectures    = ["arm64"]
  handler          = "lambda_function.lambda_handler"
  filename         = data.archive_file.emergencia.output_path
  source_code_hash = data.archive_file.emergencia.output_base64sha256
  memory_size      = 128
  timeout          = 3

  depends_on = [
    aws_cloudwatch_log_group.emergencia,
    aws_iam_role_policy.logs_emergencia,
  ]
}

# Libera a instancia do Connect para chamar a Lambda nos flows.
resource "aws_connect_lambda_function_association" "emergencia" {
  instance_id  = data.aws_connect_instance.ares.id
  function_arn = aws_lambda_function.emergencia.arn
}
