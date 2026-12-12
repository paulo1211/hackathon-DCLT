output "address" {
  value = aws_db_instance.this.address
}

output "port" {
  value = aws_db_instance.this.port
}

output "master_username" {
  value = aws_db_instance.this.username
}

output "master_password" {
  value     = random_password.master.result
  sensitive = true
}

output "master_secret_arn" {
  value = aws_secretsmanager_secret.master.arn
}

output "instance_arn" {
  value = aws_db_instance.this.arn
}
