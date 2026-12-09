resource "aws_glue_catalog_database" "lake" {
  count = var.enable_glue ? 1 : 0
  name  = replace("${local.name_prefix}_orders", "-", "_")

  description = "Catalog for the tiny orders ETL (${var.environment})"
}

resource "aws_glue_catalog_table" "orders" {
  count         = var.enable_glue ? 1 : 0
  name          = "orders"
  database_name = aws_glue_catalog_database.lake[0].name
  table_type    = "EXTERNAL_TABLE"

  parameters = {
    classification = "json"
    EXTERNAL       = "TRUE"
  }

  storage_descriptor {
    location      = var.enable_s3 ? "s3://${aws_s3_bucket.lake[0].id}/curated/orders/" : "s3://mock-lake/curated/orders/"
    input_format  = "org.apache.hadoop.mapred.TextInputFormat"
    output_format = "org.apache.hadoop.hive.ql.io.HiveIgnoreKeyTextOutputFormat"

    ser_de_info {
      name                  = "json"
      serialization_library = "org.openx.data.jsonserde.JsonSerDe"
    }

    columns {
      name = "order_id"
      type = "string"
    }
    columns {
      name = "customer_id"
      type = "string"
    }
    columns {
      name = "sku"
      type = "string"
    }
    columns {
      name = "qty"
      type = "int"
    }
    columns {
      name = "unit_price"
      type = "double"
    }
    columns {
      name = "line_total"
      type = "double"
    }
    columns {
      name = "ts"
      type = "string"
    }
    columns {
      name = "region"
      type = "string"
    }
    columns {
      name = "currency"
      type = "string"
    }
  }

  partition_keys {
    name = "dt"
    type = "string"
  }
}

resource "aws_glue_crawler" "orders" {
  count         = var.enable_glue && var.enable_glue_crawler && var.enable_s3 && var.enable_iam_deploy_role ? 1 : 0
  name          = "${local.name_prefix}-orders"
  role          = aws_iam_role.deploy[0].arn
  database_name = aws_glue_catalog_database.lake[0].name
  tags          = local.common_tags

  s3_target {
    path = "s3://${aws_s3_bucket.lake[0].id}/curated/orders/"
  }
}
