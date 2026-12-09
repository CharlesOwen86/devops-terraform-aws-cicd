variable "project_name" {
  type        = string
  description = "Name prefix for AWS resources"
  default     = "de-devops"
}

variable "environment" {
  type        = string
  description = "Workspace-style environment name (dev or prod)"
  default     = "dev"

  validation {
    condition     = contains(["dev", "prod"], var.environment)
    error_message = "environment must be dev or prod."
  }
}

variable "aws_region" {
  type    = string
  default = "us-east-1"
}

variable "bucket_name" {
  type        = string
  description = "Optional S3 bucket name. Leave empty to generate one when enable_s3 is true."
  default     = ""
}

variable "lake_prefixes" {
  type        = list(string)
  description = "S3 key prefixes that mimic a small data-eng lake."
  default     = ["raw/orders/", "curated/orders/", "artifacts/etl/", "athena-results/"]
}

variable "enable_s3" {
  type        = bool
  description = "Create the lake bucket and prefixes. Default off."
  default     = false
}

variable "enable_glue" {
  type        = bool
  description = "Create a Glue catalog database + orders table. Default off."
  default     = false
}

variable "enable_glue_crawler" {
  type        = bool
  description = "Create a Glue crawler (charges when run). Default off."
  default     = false
}

variable "enable_iam_deploy_role" {
  type        = bool
  description = "Create the pipeline deploy role. Default off."
  default     = false
}

variable "enable_github_oidc" {
  type        = bool
  description = "Create a GitHub Actions OIDC provider and bind the deploy role to it. Default off."
  default     = false
}

variable "github_org" {
  type        = string
  description = "GitHub org or user that may assume the OIDC role."
  default     = ""
}

variable "github_repo" {
  type        = string
  description = "Repository name (without org) allowed to assume the OIDC role."
  default     = ""
}

variable "github_oidc_thumbprints" {
  type        = list(string)
  description = "GitHub Actions OIDC CA thumbprints (AWS still requires the argument)."
  default = [
    "6938fd4d98bab03faadb97b34396831e3780aea1",
    "1c58a3a8518e8759bf075b76b750d4f2df264fcd"
  ]
}

variable "deploy_trusted_principals" {
  type        = list(string)
  description = "Extra IAM principal ARNs that may assume the deploy role (unused when OIDC is on)."
  default     = []
}

variable "tags" {
  type    = map(string)
  default = {}
}
