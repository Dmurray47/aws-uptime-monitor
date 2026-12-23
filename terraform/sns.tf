# The mailbox that sends alert emails
resource "aws_sns_topic" "alerts" {
  name = "${var.project_name}-alerts"
}

# Your email address, subscribed to the mailbox
resource "aws_sns_topic_subscription" "email" {
  topic_arn = aws_sns_topic.alerts.arn
  protocol  = "email"
  endpoint  = var.alert_email
}

# Least privilege: the checker may publish to THIS topic only
resource "aws_iam_role_policy" "checker_publish" {
  name = "publish-alerts"
  role = aws_iam_role.checker.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = "sns:Publish"
      Resource = aws_sns_topic.alerts.arn
    }]
  })
}
