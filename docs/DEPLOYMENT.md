# Deployment Guide

## Prerequisites

### Required Tools
- AWS CLI: Version 2.x or later
- Terraform: Version 1.0 or later
- Python: Version 3.9 or later (for testing)
- Git: For version control

### AWS Account Setup
1. IAM Permissions: Ensure your AWS user/role has permissions for:
   - Lambda (create, update, invoke)
   - DynamoDB (create, read, write)
   - CloudWatch (metrics, alarms, dashboards)
   - SNS (topics, subscriptions)
   - EventBridge (rules, targets)
   - S3 (buckets, objects)
   - Secrets Manager (secrets)
   - IAM (roles, policies)

2. AWS CLI Configuration:
   ```bash
   aws configure
   # Enter your Access Key ID, Secret Access Key, and default region
   ```

## Quick Deployment

### 1. Clone and Setup
```bash
git clone <repository-url>
cd automated-api-health-monitoring
```

### 2. Configure Variables
```bash
cp terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars with your specific configuration
```

### 3. Test Endpoints (Optional)
```bash
python3 scripts/test_endpoints.py
```

### 4. Deploy Infrastructure
```bash
./scripts/deploy.sh
```

## Manual Deployment Steps

### 1. Initialize Terraform
```bash
terraform init
```

### 2. Validate Configuration
```bash
terraform validate
```

### 3. Plan Deployment
```bash
terraform plan -out=terraform.tfplan
```

### 4. Apply Configuration
```bash
terraform apply terraform.tfplan
```

## Configuration Options

### Basic Configuration
```hcl
# terraform.tfvars
project_name = "my-api-monitor"
environment  = "prod"
notification_email = "alerts@company.com"
```

### Advanced Configuration
```hcl
# Custom thresholds
latency_threshold_ms = 3000
error_rate_threshold = 10
availability_threshold = 90

# Multi-region setup
monitoring_regions = ["us-east-1", "eu-west-1", "ap-southeast-1"]

# Custom endpoints
api_endpoints = [
  {
    name            = "production-api"
    url             = "https://api.company.com/health"
    method          = "GET"
    timeout         = 30
    expected_status = 200
    headers = {
      "Authorization" = "Bearer token"
      "User-Agent"    = "HealthMonitor/1.0"
    }
  }
]
```

## Post-Deployment Setup

### 1. Confirm SNS Subscription
- Check your email for SNS subscription confirmation
- Click the confirmation link

### 2. Configure Slack (Optional)
- Create a Slack webhook URL
- Update the `slack_webhook_url` variable
- Redeploy: `terraform apply`

### 3. Test the System
```bash
# Manually invoke the Lambda function
aws lambda invoke \
  --function-name api-health-monitor-monitor \
  --payload '{}' \
  response.json

# Check the response
cat response.json
```

### 4. Verify CloudWatch Metrics
- Navigate to CloudWatch Console
- Check the "APIMonitor" namespace for custom metrics
- View the auto-generated dashboard

## Multi-Region Deployment

### Option 1: Separate Terraform Stacks
```bash
# Deploy to us-east-1
terraform workspace new us-east-1
terraform apply -var="aws_region=us-east-1"

# Deploy to eu-west-1
terraform workspace new eu-west-1
terraform apply -var="aws_region=eu-west-1"
```

### Option 2: Terraform Modules
```hcl
# main.tf
module "us_east_1" {
  source = "./modules/api-monitor"
  region = "us-east-1"
  # ... other variables
}

module "eu_west_1" {
  source = "./modules/api-monitor"
  region = "eu-west-1"
  # ... other variables
}
```

## Monitoring the Monitor

### CloudWatch Logs
```bash
# View Lambda logs
aws logs describe-log-groups --log-group-name-prefix "/aws/lambda/api-health-monitor"

# Tail logs in real-time
aws logs tail /aws/lambda/api-health-monitor-monitor --follow
```

### DynamoDB Data
```bash
# Query monitoring history
aws dynamodb scan \
  --table-name api-health-monitor-monitoring-history \
  --limit 10
```

### Lambda Metrics
```bash
# Check Lambda invocations
aws cloudwatch get-metric-statistics \
  --namespace AWS/Lambda \
  --metric-name Invocations \
  --dimensions Name=FunctionName,Value=api-health-monitor-monitor \
  --start-time 2023-01-01T00:00:00Z \
  --end-time 2023-01-02T00:00:00Z \
  --period 3600 \
  --statistics Sum
```

## Troubleshooting

### Common Issues

#### 1. Lambda Timeout
Symptom: Function times out before completing
Solution: 
```hcl
# Increase timeout in variables.tf
lambda_timeout = 120  # 2 minutes
```

#### 2. Permission Denied
Symptom: Lambda cannot access DynamoDB/CloudWatch
Solution: Check IAM role policies in `main.tf`

#### 3. High Costs
Symptom: Unexpected AWS charges
Solutions:
- Reduce monitoring frequency
- Implement log retention policies
- Use reserved capacity for DynamoDB

#### 4. Missing Metrics
Symptom: No data in CloudWatch dashboard
Solutions:
- Check Lambda execution logs
- Verify API endpoints are reachable
- Confirm CloudWatch permissions

### Debug Commands
```bash
# Check Terraform state
terraform show

# Validate Terraform configuration
terraform validate

# Check AWS resources
aws lambda list-functions --query 'Functions[?contains(FunctionName, `api-health-monitor`)]'
aws dynamodb list-tables --query 'TableNames[?contains(@, `api-health-monitor`)]'
aws sns list-topics --query 'Topics[?contains(TopicArn, `api-health-monitor`)]'
```

## Updating the System

### 1. Update Configuration
```bash
# Modify terraform.tfvars or variables.tf
# Apply changes
terraform plan
terraform apply
```

### 2. Update Lambda Code
```bash
# Modify src/monitor_api.py
# Terraform will automatically detect changes and redeploy
terraform apply
```

### 3. Add New Endpoints
```bash
# Update api_endpoints in terraform.tfvars
# Apply changes
terraform apply
```

## Backup and Recovery

### 1. Backup Terraform State
```bash
# Copy state file to S3
aws s3 cp terraform.tfstate s3://my-backup-bucket/terraform-state/
```

### 2. Export DynamoDB Data
```bash
# Create backup
aws dynamodb create-backup \
  --table-name api-health-monitor-monitoring-history \
  --backup-name manual-backup-$(date +%Y%m%d)
```

### 3. Disaster Recovery
```bash
# Restore from backup
terraform init
terraform plan
terraform apply
```

## Security Considerations

### 1. Secrets Management
- Never commit sensitive data to version control
- Use AWS Secrets Manager for API keys
- Rotate credentials regularly

### 2. Network Security
- Use VPC endpoints for private APIs
- Implement security groups
- Enable VPC Flow Logs

### 3. Access Control
- Follow least privilege principle
- Use IAM roles instead of users
- Enable CloudTrail for audit logging

## Performance Optimization

### 1. Lambda Optimization
```hcl
# Use ARM64 for better price/performance
architecture = ["arm64"]

# Optimize memory allocation
memory_size = 512  # Adjust based on workload
```

### 2. DynamoDB Optimization
```hcl
# Use on-demand for variable workloads
billing_mode = "PAY_PER_REQUEST"

# Enable auto-scaling for provisioned mode
billing_mode = "PROVISIONED"
read_capacity = 5
write_capacity = 5
```

### 3. Cost Monitoring
```bash
# Set up billing alerts
aws budgets create-budget \
  --account-id $(aws sts get-caller-identity --query Account --output text) \
  --budget file://budget.json
```