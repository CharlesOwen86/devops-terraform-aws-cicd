output "environment" {
  value = var.environment
}

output "s3_enabled" {
  value = var.enable_s3
}

output "glue_enabled" {
  value = var.enable_glue
}

output "github_oidc_enabled" {
  value = var.enable_github_oidc
}

output "lake_bucket" {
  value       = var.enable_s3 ? aws_s3_bucket.lake[0].id : null
  description = "Lake bucket when enable_s3 is true; otherwise null (local mock under data/)."
}

output "lake_prefixes" {
  value = var.lake_prefixes
}

output "glue_database" {
  value = var.enable_glue ? aws_glue_catalog_database.lake[0].name : null
}

output "deploy_role_arn" {
  value = var.enable_iam_deploy_role ? aws_iam_role.deploy[0].arn : null
}

output "github_oidc_provider_arn" {
  value = var.enable_github_oidc ? aws_iam_openid_connect_provider.github[0].arn : null
}
