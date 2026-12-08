output "instancia_encontrada" {
  description = "Alias da instancia lida pelo Terraform (o ID nao e exibido de proposito)."
  value       = data.aws_connect_instance.ares.instance_alias
}
