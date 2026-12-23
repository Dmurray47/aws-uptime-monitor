# Pack the Python script into a zip file for AWS
data "archive_file" "checker" {
  type        = "zip"
  source_file = "${path.module}/../src/check.py"
  output_path = "${path.module}/checker.zip"
}

# Where the logs go (kept for 7 days to limit cost)
resource "aws_cloudwatch_log_group" "checker" {
  name              = "/aws/lambda/${var.project_name}-checker"
  retention_in_days = 7
}

# The permission slip: lets Lambda run, and nothing else
resource "aws_iam_role" "checker" {
  name = "${var.project_name}-checker-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRole"
      Principal = { Service = "lambda.amazonaws.com" }
    }]
  })
}

# Least privilege: it can only write to its own log group
resource "aws_iam_role_policy" "checker_logs" {
  name = "write-own-logs"
  role = aws_iam_role.checker.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["logs:CreateLogStream", "logs:PutLogEvents"]
      Resource = "${aws_cloudwatch_log_group.checker.arn}:*"
    }]
  })
}

# The checker itself
resource "aws_lambda_function" "checker" {
  function_name    = "${var.project_name}-checker"
  role             = aws_iam_role.checker.arn
  runtime          = "python3.12"
  handler          = "check.lambda_handler"
  filename         = data.archive_file.checker.output_path
  source_code_hash = data.archive_file.checker.output_base64sha256
  timeout          = 30

  environment {
    variables = {
      SITES         = join(",", var.sites)
      SNS_TOPIC_ARN = aws_sns_topic.alerts.arn
      TABLE_NAME    = aws_dynamodb_table.status.name
      TABLE_NAME    = aws_dynamodb_table.status.name
    }
  }

  depends_on = [aws_cloudwatch_log_group.checker]
}

# The alarm clock: wakes the checker on a schedule
resource "aws_cloudwatch_event_rule" "schedule" {
  name                = "${var.project_name}-schedule"
  schedule_expression = var.schedule
}

resource "aws_cloudwatch_event_target" "checker" {
  rule = aws_cloudwatch_event_rule.schedule.name
  arn  = aws_lambda_function.checker.arn
}

# Lets the alarm clock actually wake the checker
resource "aws_lambda_permission" "allow_schedule" {
  statement_id  = "AllowEventBridgeInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.checker.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.schedule.arn
}
