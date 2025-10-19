# Automated API Health Monitoring System - Makefile

.PHONY: help init plan apply destroy test clean validate format check-deps

# Default target
help: ## Show this help message
	@echo "Available targets:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-15s %s\n", $$1, $$2}'

# Prerequisites check
check-deps: ## Check if required tools are installed
	@echo "Checking prerequisites..."
	@command -v aws >/dev/null 2>&1 || { echo "AWS CLI not found. Please install it."; exit 1; }
	@command -v terraform >/dev/null 2>&1 || { echo "Terraform not found. Please install it."; exit 1; }
	@command -v python3 >/dev/null 2>&1 || { echo "Python3 not found. Please install it."; exit 1; }
	@aws sts get-caller-identity >/dev/null 2>&1 || { echo "AWS credentials not configured."; exit 1; }
	@echo "All prerequisites met!"

# Setup
setup: check-deps ## Initial setup - copy example config
	@if [ ! -f terraform.tfvars ]; then \
		echo "Creating terraform.tfvars from example..."; \
		cp terraform.tfvars.example terraform.tfvars; \
		echo "Please edit terraform.tfvars with your configuration"; \
	else \
		echo "terraform.tfvars already exists"; \
	fi

# Terraform operations
init: setup ## Initialize Terraform
	@echo "Initializing Terraform..."
	terraform init

validate: ## Validate Terraform configuration
	@echo "Validating Terraform configuration..."
	terraform validate

format: ## Format Terraform files
	@echo "Formatting Terraform files..."
	terraform fmt -recursive

plan: validate ## Create Terraform execution plan
	@echo "Creating Terraform plan..."
	terraform plan -out=terraform.tfplan

apply: plan ## Apply Terraform configuration
	@echo "Applying Terraform configuration..."
	terraform apply terraform.tfplan
	@echo "Deployment completed!"
	@echo "View outputs:"
	@terraform output

destroy: ## Destroy Terraform infrastructure
	@echo "This will destroy all infrastructure!"
	@read -p "Are you sure? Type 'yes' to continue: " confirm && [ "$$confirm" = "yes" ]
	terraform destroy

# Testing
test: ## Test API endpoints
	@echo "Testing API endpoints..."
	python3 scripts/test_endpoints.py

test-lambda: ## Test Lambda function locally
	@echo "Testing Lambda function..."
	@if [ -f lambda_function.zip ]; then \
		echo "Lambda package exists"; \
	else \
		echo "Creating Lambda package..."; \
		cd src && zip -r ../lambda_function.zip . && cd ..; \
	fi

invoke-lambda: ## Manually invoke the deployed Lambda function
	@echo "Invoking Lambda function..."
	@FUNCTION_NAME=$$(terraform output -raw lambda_function_name 2>/dev/null || echo "api-health-monitor-monitor"); \
	aws lambda invoke \
		--function-name $$FUNCTION_NAME \
		--payload '{}' \
		response.json && \
	echo "Response:" && \
	cat response.json && \
	rm -f response.json

# Monitoring
logs: ## View Lambda function logs
	@echo "Viewing Lambda logs..."
	@FUNCTION_NAME=$$(terraform output -raw lambda_function_name 2>/dev/null || echo "api-health-monitor-monitor"); \
	aws logs tail /aws/lambda/$$FUNCTION_NAME --follow

metrics: ## View CloudWatch metrics
	@echo "Opening CloudWatch dashboard..."
	@DASHBOARD_URL=$$(terraform output -raw cloudwatch_dashboard_url 2>/dev/null); \
	if [ -n "$$DASHBOARD_URL" ]; then \
		echo "Dashboard URL: $$DASHBOARD_URL"; \
	else \
		echo "Dashboard not yet created or Terraform not applied"; \
	fi

status: ## Show deployment status
	@echo "Deployment Status:"
	@echo "===================="
	@terraform output 2>/dev/null || echo "No Terraform outputs found. Run 'make apply' first."

# Maintenance
clean: ## Clean temporary files
	@echo "Cleaning temporary files..."
	rm -f terraform.tfplan
	rm -f lambda_function.zip
	rm -f response.json
	rm -rf .terraform/
	find . -name "*.pyc" -delete
	find . -name "__pycache__" -delete

update: ## Update Lambda function code
	@echo "Updating Lambda function..."
	terraform apply -target=aws_lambda_function.api_monitor

# Development
dev-setup: ## Setup development environment
	@echo "Setting up development environment..."
	@if [ ! -d "venv" ]; then \
		python3 -m venv venv; \
		echo "Created virtual environment"; \
	fi
	@echo "Installing Python dependencies..."
	./venv/bin/pip install -r src/requirements.txt
	./venv/bin/pip install requests boto3
	@echo "Development environment ready!"

lint: ## Lint Python code
	@echo "Linting Python code..."
	@if command -v flake8 >/dev/null 2>&1; then \
		flake8 src/ scripts/; \
	else \
		echo "flake8 not installed. Install with: pip install flake8"; \
	fi

# Documentation
docs: ## Generate documentation
	@echo "Documentation available:"
	@echo "  - README.md - Main documentation"
	@echo "  - docs/ARCHITECTURE.md - System architecture"
	@echo "  - docs/DEPLOYMENT.md - Deployment guide"

# Backup
backup: ## Backup Terraform state
	@echo "Backing up Terraform state..."
	@TIMESTAMP=$$(date +%Y%m%d_%H%M%S); \
	cp terraform.tfstate "terraform.tfstate.backup.$$TIMESTAMP" 2>/dev/null || echo "No state file to backup"
	@echo "Backup completed"

# Quick deployment
quick-deploy: init apply ## Quick deployment (init + apply)
	@echo "Quick deployment completed!"

# Full setup for new users
bootstrap: check-deps setup init plan ## Complete setup for new users
	@echo "Bootstrap completed!"
	@echo "Next steps:"
	@echo "  1. Edit terraform.tfvars with your configuration"
	@echo "  2. Run 'make apply' to deploy"
	@echo "  3. Run 'make test' to verify endpoints"