# Tabelas criadas no console nos Projetos 9 e 10.
# Entram no Terraform por import, sem recriar e sem perder dados.
import {
  to = aws_dynamodb_table.pacientes
  id = "AR_TB_Pacientes"
}

import {
  to = aws_dynamodb_table.pesquisas
  id = "AR_TB_Pesquisas"
}
