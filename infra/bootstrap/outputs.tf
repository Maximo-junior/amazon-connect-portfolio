output "bucket_estado" {
  description = "Nome do bucket do estado remoto."
  value       = aws_s3_bucket.tfstate.bucket
}
