# Registro de idiomas (ADR-P11-03). Fonte unica: config/idiomas/*.json.
# Acrescentar um idioma = criar um arquivo novo nessa pasta e rodar terraform apply.

locals {
  pasta_idiomas    = "${path.module}/../../../config/idiomas"
  arquivos_idiomas = fileset(local.pasta_idiomas, "*.json")

  # Mapa codigo -> conteudo, ex.: { pt_BR = {...}, en_US = {...} }
  idiomas = {
    for arquivo in local.arquivos_idiomas :
    trimsuffix(arquivo, ".json") => jsondecode(file("${local.pasta_idiomas}/${arquivo}"))
  }
}

# Pacote da layer: os JSON vao para /opt/idiomas/ dentro do ambiente da Lambda.
data "archive_file" "layer_idiomas" {
  type        = "zip"
  output_path = "${path.root}/build/AR_LAYER_Idiomas.zip"

  dynamic "source" {
    for_each = local.arquivos_idiomas
    content {
      content  = file("${local.pasta_idiomas}/${source.value}")
      filename = "idiomas/${source.value}"
    }
  }
}

resource "aws_lambda_layer_version" "idiomas" {
  layer_name               = "AR_LAYER_Idiomas"
  description              = "Registro de idiomas da Ares (mensagens, sinais de alerta, preparo)"
  filename                 = data.archive_file.layer_idiomas.output_path
  source_code_hash         = data.archive_file.layer_idiomas.output_base64sha256
  compatible_runtimes      = ["python3.12", "python3.13"]
  compatible_architectures = ["arm64", "x86_64"]
}

output "idiomas_registrados" {
  value = sort(keys(local.idiomas))
}


# Toda Lambda que le /opt/idiomas precisa da layer. Sem ela, a emergencia entra em
# falha segura e trata qualquer mensagem como emergencia. Acrescente aqui cada
# Lambda nova que passar a usar o registro.
check "lambdas_com_registro_de_idiomas" {
  assert {
    condition = alltrue([
      for camadas in [module.lambda_emergencia.layers, module.lambda_idioma.layers] :
      contains(camadas, aws_lambda_layer_version.idiomas.arn)
    ])
    error_message = "Toda Lambda que le /opt/idiomas precisa da AR_LAYER_Idiomas anexada (emergencia, idioma)."
  }
}

# Idioma padrao vem do registro (o unico com "padrao": true).
# one() falha no plan se houver zero ou mais de um padrao.
locals {
  idioma_padrao = one([for codigo, cfg in local.idiomas : codigo if cfg.padrao])
}
