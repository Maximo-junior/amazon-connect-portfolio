# AR_LF_Idioma_Detectar: idioma do paciente pela mensagem (ADR-P11-03).
# Menor privilegio: uma unica acao do Comprehend. A DetectDominantLanguage nao
# aceita recurso especifico nem condition key (Service Authorization Reference),
# por isso Resource "*" limitado a essa acao.

data "aws_iam_policy_document" "idioma" {
  statement {
    sid       = "DetectarIdioma"
    actions   = ["comprehend:DetectDominantLanguage"]
    resources = ["*"]
  }
}

module "lambda_idioma" {
  source = "../../modules/lambda-function"

  nome                = "AR_LF_Idioma_Detectar"
  source_dir          = "${path.module}/../../../lambda/AR_LF_Idioma_Detectar"
  role_name           = "AR_ROLE_Lambda_IdiomaDetectar"
  log_policy_name     = "AR_POL_LogsIdiomaDetectar"
  politica_extra_name = "AR_POL_IdiomaDetectar"
  politica_extra_json = data.aws_iam_policy_document.idioma.json
  connect_instance_id = data.aws_connect_instance.ares.id
  layers              = [aws_lambda_layer_version.idiomas.arn]

  variaveis_ambiente = {
    IDIOMA_PADRAO    = local.idioma_padrao
    LIMIAR_CONFIANCA = "0.80"
  }
}
