output "state_bucket" {
  value = local.bucket_id
}

output "backend_hcl" {
  description = "Conteúdo do backend.hcl dos ambientes."
  value       = "bucket = \"${local.bucket_id}\"\nregion = \"${var.region}\"\n"
}
