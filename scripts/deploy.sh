#!/bin/bash

# Automated API Health Monitoring System - Deployment Script
# This script automates the deployment of the API monitoring infrastructure

set -e

# Function to print output
print_status() {
    echo "[INFO] $1"
}

print_warning() {
    echo "[WARNING] $1"
}

print_error() {
    echo "[ERROR] $1"
}

# Check prerequisites
check_prerequisites() {
    print_status "Checking prerequisites..."
    
    # Check if AWS CLI is installed and configured
    if ! command -v aws &> /dev/null; then
        print_error "AWS CLI is not installed. Please install it first."
        exit 1
    fi
    
    # Check AWS credentials
    if ! aws sts get-caller-identity &> /dev/null; then
        print_error "AWS credentials not configured. Please run 'aws configure'."
        exit 1
    fi
    
    # Check if Terraform is installed
    if ! command -v terraform &> /dev/null; then
        print_error "Terraform is not installed. Please install it first."
        exit 1
    fi
    
    print_status "Prerequisites check passed!"
}

# Initialize Terraform
init_terraform() {
    print_status "Initializing Terraform..."
    terraform init
}

# Validate Terraform configuration
validate_terraform() {
    print_status "Validating Terraform configuration..."
    terraform validate
}

# Plan Terraform deployment
plan_terraform() {
    print_status "Planning Terraform deployment..."
    terraform plan -out=terraform.tfplan
}

# Apply Terraform configuration
apply_terraform() {
    print_status "Applying Terraform configuration..."
    terraform apply terraform.tfplan
}

# Display outputs
show_outputs() {
    print_status "Deployment completed! Here are the important outputs:"
    echo ""
    terraform output
}

# Main deployment function
main() {
    print_status "Starting deployment of API Health Monitoring System..."
    
    # Check if terraform.tfvars exists
    if [ ! -f "terraform.tfvars" ]; then
        print_warning "terraform.tfvars not found. Please copy terraform.tfvars.example and customize it."
        print_status "Creating terraform.tfvars from example..."
        cp terraform.tfvars.example terraform.tfvars
        print_warning "Please edit terraform.tfvars with your configuration before continuing."
        read -p "Press Enter to continue after editing terraform.tfvars..."
    fi
    
    check_prerequisites
    init_terraform
    validate_terraform
    plan_terraform
    
    # Ask for confirmation before applying
    echo ""
    print_warning "Review the plan above. Do you want to proceed with the deployment?"
    read -p "Type 'yes' to continue: " confirmation
    
    if [ "$confirmation" = "yes" ]; then
        apply_terraform
        show_outputs
        print_status "Deployment completed successfully!"
        echo ""
        print_status "Next steps:"
        echo "1. Check your email for SNS subscription confirmation"
        echo "2. View the CloudWatch dashboard for monitoring metrics"
        echo "3. Test the system by triggering the Lambda function manually"
    else
        print_warning "Deployment cancelled."
        exit 0
    fi
}

# Run main function
main "$@"