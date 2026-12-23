variable "region" {
  type    = string
  default = "us-east-1"
}

variable "project_name" {
  type    = string
  default = "uptime-monitor"
}

variable "sites" {
  type        = list(string)
  description = "Websites to check"
  default     = ["https://example.com", "https://github.com"]
}

variable "schedule" {
  type        = string
  description = "How often to run the checks"
  default     = "rate(5 minutes)"
}
variable "alert_email" {
  type        = string
  description = "Where down-alerts are sent"
}
