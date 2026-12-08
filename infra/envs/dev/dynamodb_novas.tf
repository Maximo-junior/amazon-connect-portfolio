# Tabelas novas do P11.

# Recontato em 48 horas (RF05).
# O TTL so economiza armazenamento: a regra das 48 h e conferida no codigo,
# porque o DynamoDB pode levar dias para apagar um item vencido.
resource "aws_dynamodb_table" "historico_contatos" {
  name         = "AR_TB_HistoricoContatos"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "paciente_id"
  range_key    = "registrado_em"

  attribute {
    name = "paciente_id"
    type = "S"
  }

  attribute {
    name = "registrado_em"
    type = "S"
  }

  ttl {
    attribute_name = "expira_em"
    enabled        = true
  }
}

# Textos de preparo aprovados (RF06).
resource "aws_dynamodb_table" "preparo_exames" {
  name         = "AR_TB_PreparoExames"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "exame_codigo"

  attribute {
    name = "exame_codigo"
    type = "S"
  }
}

# Itens de AR_TB_PreparoExames gerados do registro config/idiomas (ADR-P11-03).
# Os textos (ficticios, genericos e revisados) ficam SO no registro: nada de
# copia aqui. A lista de exames e a do idioma padrao.
# Cada item ganha o mapa `textos` com uma entrada por idioma que tenha texto
# aprovado para o exame. Novo idioma = novo JSON em config/idiomas; este
# arquivo nao muda.
locals {
  preparos = {
    for exame, base in local.idiomas[local.idioma_padrao].preparo : exame => {
      for idioma, cfg in local.idiomas : idioma => {
        M = {
          nome_exame    = { S = cfg.preparo[exame].nome }
          texto_preparo = { S = cfg.preparo[exame].texto }
          versao        = { N = tostring(cfg.preparo[exame].versao) }
          aprovado_por  = { S = cfg.preparo[exame].aprovado_por }
        }
      } if contains(keys(cfg.preparo), exame)
    }
  }
}

# As chaves do for_each (GLICEMIA_JEJUM, HEMOGRAMA...) sao as mesmas de antes,
# por isso o Terraform atualiza os itens em vez de apagar e recriar.
resource "aws_dynamodb_table_item" "preparo" {
  for_each = local.preparos

  table_name = aws_dynamodb_table.preparo_exames.name
  hash_key   = aws_dynamodb_table.preparo_exames.hash_key

  item = jsonencode({
    exame_codigo  = { S = each.key }
    textos        = { M = each.value }
    atualizado_em = { S = "2026-12-03" }
  })
}
