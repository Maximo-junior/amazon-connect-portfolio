# Molde de Lambda da Ares: pacote, role, log com retencao, menor privilegio
# e associacao opcional ao Amazon Connect.

data "archive_file" "this" {
  type        = "zip"
  source_dir  = var.source_dir
  output_path = "${path.root}/build/${var.nome}.zip"
  excludes = concat(
    ["tests", "__pycache__", ".pytest_cache"],
    tolist(fileset(var.source_dir, "tests/**")),
  )
}

data "aws_iam_policy_document" "assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "this" {
  name               = var.role_name
  assume_role_policy = data.aws_iam_policy_document.assume.json
  tags               = var.tags
}

resource "aws_cloudwatch_log_group" "this" {
  name              = "/aws/lambda/${var.nome}"
  retention_in_days = var.log_retention_days
  tags              = var.tags
}

data "aws_iam_policy_document" "logs" {
  statement {
    actions   = ["logs:CreateLogStream", "logs:PutLogEvents"]
    resources = ["${aws_cloudwatch_log_group.this.arn}:*"]
  }
}

resource "aws_iam_role_policy" "logs" {
  name   = var.log_policy_name
  role   = aws_iam_role.this.id
  policy = data.aws_iam_policy_document.logs.json
}

resource "aws_iam_role_policy" "extra" {
  count  = var.politica_extra_json == null ? 0 : 1
  name   = var.politica_extra_name
  role   = aws_iam_role.this.id
  policy = var.politica_extra_json
}

resource "aws_lambda_function" "this" {
  function_name    = var.nome
  role             = aws_iam_role.this.arn
  runtime          = var.runtime
  architectures    = [var.arquitetura]
  handler          = var.handler
  filename         = data.archive_file.this.output_path
  source_code_hash = data.archive_file.this.output_base64sha256
  memory_size      = var.memory_size
  timeout          = var.timeout
  tags             = var.tags
  layers           = var.layers

  dynamic "environment" {
    for_each = length(var.variaveis_ambiente) > 0 ? [1] : []
    content {
      variables = var.variaveis_ambiente
    }
  }

  depends_on = [
    aws_cloudwatch_log_group.this,
    aws_iam_role_policy.logs,
    aws_iam_role_policy.extra,
  ]
}

resource "aws_connect_lambda_function_association" "this" {
  count        = var.connect_instance_id == null ? 0 : 1
  instance_id  = var.connect_instance_id
  function_arn = aws_lambda_function.this.arn
}
