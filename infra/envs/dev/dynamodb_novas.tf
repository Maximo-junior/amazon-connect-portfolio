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

# Conteudo ficticio e generico. Cada texto termina pedindo confirmacao com a equipe.
locals {
  preparos = {
    GLICEMIA_JEJUM = {
      nome  = "Glicemia de jejum"
      texto = "Este exame normalmente pede jejum. Agua costuma ser liberada. O tempo exato de jejum e informado no agendamento. Em caso de duvida, confirme com a equipe da Ares."
    }
    HEMOGRAMA = {
      nome  = "Hemograma"
      texto = "Na maioria dos casos nao exige jejum, mas pode haver orientacao especifica no seu pedido. Em caso de duvida, confirme com a equipe da Ares."
    }
    COLESTEROL_TOTAL = {
      nome  = "Colesterol total"
      texto = "A necessidade de jejum depende da orientacao do seu medico e do laboratorio. Traga o pedido medico no dia. Em caso de duvida, confirme com a equipe da Ares."
    }
    URINA_TIPO1 = {
      nome  = "Urina tipo 1"
      texto = "Use o frasco fornecido pela Ares e siga as instrucoes de coleta entregues no agendamento. Em caso de duvida, confirme com a equipe da Ares."
    }
    TSH = {
      nome  = "TSH"
      texto = "Informe a equipe sobre medicamentos de uso continuo antes da coleta. A necessidade de jejum e informada no agendamento. Em caso de duvida, confirme com a equipe da Ares."
    }
  }
}

resource "aws_dynamodb_table_item" "preparo" {
  for_each = local.preparos

  table_name = aws_dynamodb_table.preparo_exames.name
  hash_key   = aws_dynamodb_table.preparo_exames.hash_key

  item = jsonencode({
    exame_codigo  = { S = each.key }
    nome_exame    = { S = each.value.nome }
    texto_preparo = { S = each.value.texto }
    versao        = { N = "1" }
    aprovado_por  = { S = "Equipe de enfermagem Ares (ficticia)" }
    atualizado_em = { S = "2026-12-02" }
  })
}
