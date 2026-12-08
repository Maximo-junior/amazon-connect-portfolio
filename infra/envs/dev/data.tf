# Teste de fumaca: so LE a instancia pelo alias. Nao cria nada.
data "aws_connect_instance" "ares" {
  instance_alias = var.connect_instance_alias
}
