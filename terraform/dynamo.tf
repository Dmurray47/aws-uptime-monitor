# The notebook: one line per website, remembering its last status
resource "aws_dynamodb_table" "status" {
  name         = "${var.project_name}-status"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "url"

  attribute {
    name = "url"
    type = "S"
  }

  server_side_encryption {
    enabled = true
  }
}

# Least privilege: the checker may read and write THIS table only
resource "aws_iam_role_policy" "checker_table" {
  name = "use-status-table"
  role = aws_iam_role.checker.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["dynamodb:GetItem", "dynamodb:PutItem"]
      Resource = aws_dynamodb_table.status.arn
    }]
  })
}
