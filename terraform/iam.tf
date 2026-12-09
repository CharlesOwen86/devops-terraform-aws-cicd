data "aws_iam_policy_document" "deploy_assume" {
  count = var.enable_iam_deploy_role ? 1 : 0

  dynamic "statement" {
    for_each = var.enable_github_oidc ? [1] : []
    content {
      sid     = "GitHubOidc"
      actions = ["sts:AssumeRoleWithWebIdentity"]
      effect  = "Allow"

      principals {
        type        = "Federated"
        identifiers = [aws_iam_openid_connect_provider.github[0].arn]
      }

      condition {
        test     = "StringEquals"
        variable = "token.actions.githubusercontent.com:aud"
        values   = ["sts.amazonaws.com"]
      }

      condition {
        test     = "StringLike"
        variable = "token.actions.githubusercontent.com:sub"
        values   = [local.github_sub]
      }
    }
  }

  dynamic "statement" {
    for_each = length(var.deploy_trusted_principals) > 0 ? [1] : []
    content {
      sid     = "ExtraPrincipals"
      actions = ["sts:AssumeRole"]
      effect  = "Allow"

      principals {
        type        = "AWS"
        identifiers = var.deploy_trusted_principals
      }
    }
  }
}

resource "aws_iam_role" "deploy" {
  count              = var.enable_iam_deploy_role ? 1 : 0
  name               = "${local.name_prefix}-deploy"
  assume_role_policy = data.aws_iam_policy_document.deploy_assume[0].json
  tags               = local.common_tags
}

data "aws_iam_policy_document" "deploy_permissions" {
  count = var.enable_iam_deploy_role ? 1 : 0

  statement {
    sid     = "ListLake"
    effect  = "Allow"
    actions = ["s3:ListBucket"]
    resources = [
      var.enable_s3 ? aws_s3_bucket.lake[0].arn : "arn:aws:s3:::mock-disabled-lake"
    ]
  }

  statement {
    sid     = "ReadWriteLakePrefixes"
    effect  = "Allow"
    actions = ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"]
    resources = [
      var.enable_s3 ? "${aws_s3_bucket.lake[0].arn}/*" : "arn:aws:s3:::mock-disabled-lake/*"
    ]
  }

  statement {
    sid    = "GlueCatalog"
    effect = "Allow"
    actions = [
      "glue:GetDatabase",
      "glue:GetTable",
      "glue:CreateTable",
      "glue:UpdateTable",
      "glue:GetPartitions"
    ]
    resources = ["*"]
  }
}

resource "aws_iam_role_policy" "deploy" {
  count  = var.enable_iam_deploy_role ? 1 : 0
  name   = "${local.name_prefix}-deploy"
  role   = aws_iam_role.deploy[0].id
  policy = data.aws_iam_policy_document.deploy_permissions[0].json
}
