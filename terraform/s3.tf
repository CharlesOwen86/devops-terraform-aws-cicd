resource "random_id" "bucket" {
  count       = var.enable_s3 && var.bucket_name == "" ? 1 : 0
  byte_length = 4
}

locals {
  lake_bucket_name = var.bucket_name != "" ? var.bucket_name : (
    var.enable_s3 ? "${local.name_prefix}-${random_id.bucket[0].hex}" : ""
  )
}

resource "aws_s3_bucket" "lake" {
  count  = var.enable_s3 ? 1 : 0
  bucket = local.lake_bucket_name
  tags   = local.common_tags
}

resource "aws_s3_bucket_public_access_block" "lake" {
  count                   = var.enable_s3 ? 1 : 0
  bucket                  = aws_s3_bucket.lake[0].id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "lake" {
  count  = var.enable_s3 ? 1 : 0
  bucket = aws_s3_bucket.lake[0].id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_versioning" "lake" {
  count  = var.enable_s3 ? 1 : 0
  bucket = aws_s3_bucket.lake[0].id

  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_object" "prefix" {
  for_each     = var.enable_s3 ? toset(var.lake_prefixes) : toset([])
  bucket       = aws_s3_bucket.lake[0].id
  key          = each.value
  content_type = "application/x-directory"
  tags         = local.common_tags
}
