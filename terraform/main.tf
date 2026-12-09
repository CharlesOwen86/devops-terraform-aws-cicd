locals {
  name_prefix = "${var.project_name}-${var.environment}"
  common_tags = merge(
    {
      Project     = var.project_name
      Environment = var.environment
      ManagedBy   = "terraform"
      Playlist    = "codewithyu-aws-data-eng"
    },
    var.tags
  )
  github_sub = var.github_org != "" && var.github_repo != "" ? "repo:${var.github_org}/${var.github_repo}:*" : ""
}

resource "terraform_data" "deploy_role_guard" {
  count = var.enable_iam_deploy_role ? 1 : 0

  lifecycle {
    precondition {
      condition     = var.enable_github_oidc || length(var.deploy_trusted_principals) > 0
      error_message = "enable_iam_deploy_role needs enable_github_oidc or deploy_trusted_principals."
    }
  }
}

resource "terraform_data" "oidc_guard" {
  count = var.enable_github_oidc ? 1 : 0

  lifecycle {
    precondition {
      condition     = var.github_org != "" && var.github_repo != ""
      error_message = "enable_github_oidc needs github_org and github_repo."
    }
  }
}
