# Tabelas criadas no console (P9 e P10), importadas pelo imports.tf.
# Configuracao minima escrita a mao a partir do rascunho gerado pelo Terraform.

resource "aws_dynamodb_table" "pacientes" {
  name         = "AR_TB_Pacientes"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "paciente_id"

  attribute {
    name = "paciente_id"
    type = "S"
  }

  # Atributo usado pelo indice de telefone (HMAC do numero, nunca o numero em texto).
  attribute {
    name = "telefone_hmac"
    type = "S"
  }

  # Indice para achar o paciente pelo WhatsApp sem varrer a tabela.
  # Projecao minima (LGPD): so o nome, alem das chaves.
  global_secondary_index {
    name = "GSI_TelefoneHmac"

    key_schema {
      attribute_name = "telefone_hmac"
      key_type       = "HASH"
    }

    projection_type    = "INCLUDE"
    non_key_attributes = ["nome"]
  }

  # A AWS recusa apagar a tabela enquanto isto estiver ligado.
  deletion_protection_enabled = true

  # Sobrescreve o default_tags: a tabela e do P9 e e permanente.
  tags = {
    Projeto = "P09"
    TTL     = "permanente"
  }

  # O Terraform recusa qualquer plano que destrua esta tabela.
  lifecycle {
    prevent_destroy = true
  }
}

resource "aws_dynamodb_table" "pesquisas" {
  name         = "AR_TB_Pesquisas"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "contact_id"
  range_key    = "tipo"

  attribute {
    name = "contact_id"
    type = "S"
  }

  attribute {
    name = "tipo"
    type = "S"
  }

  deletion_protection_enabled = true

  tags = {
    Projeto = "P10"
    TTL     = "permanente"
  }

  lifecycle {
    prevent_destroy = true
  }
}
