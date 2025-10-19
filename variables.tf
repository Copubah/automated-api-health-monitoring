# Project Configuration
variable "project_name" {
  description = "Name of the project"
  type        = string
  default     = "api-health-monitor"
}

variable "environment" {
  description = "Environment name"
  type        = string
  default     = "prod"
}

# Monitoring Configuration
variable "monitoring_schedule" {
  description = "EventBridge schedule expression for API monitoring"
  type        = string
  default     = "rate(5 minutes)"
}

variable "lambda_timeout" {
  description = "Lambda function timeout in seconds"
  type        = number
  default     = 60
}

variable "lambda_memory_size" {
  description = "Lambda function memory size in MB"
  type        = number
  default     = 256
}

# Alerting Thresholds
variable "latency_threshold_ms" {
  description = "Latency threshold in milliseconds for alerts"
  type        = number
  default     = 2000
}

variable "error_rate_threshold" {
  description = "Error rate threshold percentage for alerts"
  type        = number
  default     = 5
}

variable "availability_threshold" {
  description = "Availability threshold percentage for alerts"
  type        = number
  default     = 95
}

# Notification Configuration
variable "notification_email" {
  description = "Email address for notifications"
  type        = string
  default     = ""
}

variable "slack_webhook_url" {
  description = "Slack webhook URL for notifications"
  type        = string
  default     = ""
  sensitive   = true
}

# Multi-Region Configuration
variable "monitoring_regions" {
  description = "List of AWS regions for multi-region monitoring"
  type        = list(string)
  default     = ["us-east-1", "eu-west-1", "ap-south-1"]
}

# Data Retention
variable "cloudwatch_log_retention_days" {
  description = "CloudWatch log retention period in days"
  type        = number
  default     = 14
}

variable "dynamodb_ttl_days" {
  description = "DynamoDB TTL for monitoring records in days"
  type        = number
  default     = 90
}

# API Endpoints Configuration
variable "api_endpoints" {
  description = "List of API endpoints to monitor"
  type = list(object({
    name            = string
    url             = string
    method          = string
    timeout         = number
    expected_status = number
    headers         = map(string)
  }))
  default = [
    {
      name            = "example-api"
      url             = "https://httpbin.org/status/200"
      method          = "GET"
      timeout         = 30
      expected_status = 200
      headers         = {}
    }
  ]
}

# Tagging
variable "tags" {
  description = "Common tags for all resources"
  type        = map(string)
  default = {
    Project     = "api-health-monitor"
    Environment = "prod"
    ManagedBy   = "terraform"
  }
}