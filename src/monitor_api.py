import json
import os
import time
import boto3
import requests
from datetime import datetime, timezone
from typing import Dict, List, Any
import logging

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize AWS clients
cloudwatch = boto3.client('cloudwatch')
dynamodb = boto3.resource('dynamodb')
sns = boto3.client('sns')
secrets_manager = boto3.client('secretsmanager')

# Environment variables
DYNAMODB_TABLE = os.environ['DYNAMODB_TABLE']
SNS_TOPIC_ARN = os.environ['SNS_TOPIC_ARN']
SECRET_ARN = os.environ['SECRET_ARN']
REGION = os.environ['REGION']

def lambda_handler(event, context):
    """
    Main Lambda handler for API monitoring
    """
    try:
        # Get configuration from Secrets Manager
        config = get_secret_config()
        api_endpoints = config.get('api_endpoints', [])
        
        if not api_endpoints:
            logger.warning("No API endpoints configured for monitoring")
            return {
                'statusCode': 200,
                'body': json.dumps('No endpoints to monitor')
            }
        
        # Monitor each endpoint
        results = []
        for endpoint in api_endpoints:
            result = monitor_endpoint(endpoint)
            results.append(result)
            
            # Store result in DynamoDB
            store_monitoring_result(result)
            
            # Send CloudWatch metrics
            send_cloudwatch_metrics(result)
            
            # Check for alerts
            check_and_send_alerts(result, config.get('slack_webhook_url'))
        
        logger.info(f"Monitored {len(results)} endpoints successfully")
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': f'Successfully monitored {len(results)} endpoints',
                'results': results
            })
        }
        
    except Exception as e:
        logger.error(f"Error in lambda_handler: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps(f'Error: {str(e)}')
        }

def get_secret_config() -> Dict[str, Any]:
    """
    Retrieve configuration from AWS Secrets Manager
    """
    try:
        response = secrets_manager.get_secret_value(SecretId=SECRET_ARN)
        return json.loads(response['SecretString'])
    except Exception as e:
        logger.error(f"Error retrieving secret: {str(e)}")
        raise

def monitor_endpoint(endpoint: Dict[str, Any]) -> Dict[str, Any]:
    """
    Monitor a single API endpoint
    """
    start_time = time.time()
    timestamp = datetime.now(timezone.utc).isoformat()
    
    result = {
        'endpoint_name': endpoint['name'],
        'url': endpoint['url'],
        'timestamp': timestamp,
        'region': REGION,
        'method': endpoint.get('method', 'GET'),
        'expected_status': endpoint.get('expected_status', 200),
        'timeout': endpoint.get('timeout', 30)
    }
    
    try:
        # Prepare request
        headers = endpoint.get('headers', {})
        headers.update({
            'User-Agent': 'AWS-API-Health-Monitor/1.0',
            'Accept': 'application/json'
        })
        
        # Make HTTP request
        response = requests.request(
            method=result['method'],
            url=result['url'],
            headers=headers,
            timeout=result['timeout'],
            allow_redirects=True
        )
        
        # Calculate metrics
        response_time = (time.time() - start_time) * 1000  # Convert to milliseconds
        
        result.update({
            'status_code': response.status_code,
            'response_time_ms': round(response_time, 2),
            'success': response.status_code == result['expected_status'],
            'response_size': len(response.content),
            'error': None
        })
        
        logger.info(f"Monitored {endpoint['name']}: {response.status_code} in {response_time:.2f}ms")
        
    except requests.exceptions.Timeout:
        result.update({
            'status_code': 0,
            'response_time_ms': result['timeout'] * 1000,
            'success': False,
            'response_size': 0,
            'error': 'Timeout'
        })
        logger.warning(f"Timeout monitoring {endpoint['name']}")
        
    except requests.exceptions.ConnectionError:
        result.update({
            'status_code': 0,
            'response_time_ms': (time.time() - start_time) * 1000,
            'success': False,
            'response_size': 0,
            'error': 'Connection Error'
        })
        logger.warning(f"Connection error monitoring {endpoint['name']}")
        
    except Exception as e:
        result.update({
            'status_code': 0,
            'response_time_ms': (time.time() - start_time) * 1000,
            'success': False,
            'response_size': 0,
            'error': str(e)
        })
        logger.error(f"Error monitoring {endpoint['name']}: {str(e)}")
    
    return result

def store_monitoring_result(result: Dict[str, Any]) -> None:
    """
    Store monitoring result in DynamoDB
    """
    try:
        table = dynamodb.Table(DYNAMODB_TABLE)
        
        # Add TTL (90 days from now)
        ttl = int(time.time()) + (90 * 24 * 60 * 60)
        
        item = {
            **result,
            'ttl': ttl
        }
        
        table.put_item(Item=item)
        logger.debug(f"Stored result for {result['endpoint_name']} in DynamoDB")
        
    except Exception as e:
        logger.error(f"Error storing result in DynamoDB: {str(e)}")

def send_cloudwatch_metrics(result: Dict[str, Any]) -> None:
    """
    Send custom metrics to CloudWatch
    """
    try:
        metrics = []
        
        # Response time metric
        metrics.append({
            'MetricName': 'ResponseTime',
            'Value': result['response_time_ms'],
            'Unit': 'Milliseconds',
            'Dimensions': [
                {'Name': 'EndpointName', 'Value': result['endpoint_name']},
                {'Name': 'Region', 'Value': result['region']},
                {'Name': 'Environment', 'Value': 'prod'}
            ]
        })
        
        # Availability metric (1 for success, 0 for failure)
        metrics.append({
            'MetricName': 'Availability',
            'Value': 1 if result['success'] else 0,
            'Unit': 'Count',
            'Dimensions': [
                {'Name': 'EndpointName', 'Value': result['endpoint_name']},
                {'Name': 'Region', 'Value': result['region']},
                {'Name': 'Environment', 'Value': 'prod'}
            ]
        })
        
        # Status code metric
        metrics.append({
            'MetricName': 'StatusCode',
            'Value': 1,
            'Unit': 'Count',
            'Dimensions': [
                {'Name': 'EndpointName', 'Value': result['endpoint_name']},
                {'Name': 'Region', 'Value': result['region']},
                {'Name': 'StatusCode', 'Value': str(result['status_code'])},
                {'Name': 'Environment', 'Value': 'prod'}
            ]
        })
        
        # Error rate metric
        metrics.append({
            'MetricName': 'ErrorRate',
            'Value': 0 if result['success'] else 1,
            'Unit': 'Count',
            'Dimensions': [
                {'Name': 'EndpointName', 'Value': result['endpoint_name']},
                {'Name': 'Region', 'Value': result['region']},
                {'Name': 'Environment', 'Value': 'prod'}
            ]
        })
        
        # Send metrics to CloudWatch
        cloudwatch.put_metric_data(
            Namespace='APIMonitor',
            MetricData=metrics
        )
        
        logger.debug(f"Sent CloudWatch metrics for {result['endpoint_name']}")
        
    except Exception as e:
        logger.error(f"Error sending CloudWatch metrics: {str(e)}")

def check_and_send_alerts(result: Dict[str, Any], slack_webhook_url: str = None) -> None:
    """
    Check if alerts should be sent based on monitoring results
    """
    try:
        alerts = []
        
        # Check for failures
        if not result['success']:
            alerts.append({
                'severity': 'HIGH',
                'message': f"API {result['endpoint_name']} is DOWN",
                'details': f"Status: {result['status_code']}, Error: {result.get('error', 'Unknown')}"
            })
        
        # Check for high latency (threshold from environment or default 2000ms)
        latency_threshold = int(os.environ.get('LATENCY_THRESHOLD_MS', 2000))
        if result['response_time_ms'] > latency_threshold:
            alerts.append({
                'severity': 'MEDIUM',
                'message': f"High latency detected for {result['endpoint_name']}",
                'details': f"Response time: {result['response_time_ms']}ms (threshold: {latency_threshold}ms)"
            })
        
        # Send alerts if any
        for alert in alerts:
            send_alert(alert, result, slack_webhook_url)
            
    except Exception as e:
        logger.error(f"Error checking alerts: {str(e)}")

def send_alert(alert: Dict[str, Any], result: Dict[str, Any], slack_webhook_url: str = None) -> None:
    """
    Send alert via SNS and optionally Slack
    """
    try:
        # Prepare alert message
        message = {
            'alert': alert,
            'endpoint': result['endpoint_name'],
            'url': result['url'],
            'region': result['region'],
            'timestamp': result['timestamp'],
            'response_time_ms': result['response_time_ms'],
            'status_code': result['status_code']
        }
        
        # Send SNS notification
        sns.publish(
            TopicArn=SNS_TOPIC_ARN,
            Subject=f"API Alert: {alert['message']}",
            Message=json.dumps(message, indent=2)
        )
        
        # Send Slack notification if webhook URL is provided
        if slack_webhook_url:
            send_slack_notification(alert, result, slack_webhook_url)
            
        logger.info(f"Sent alert for {result['endpoint_name']}: {alert['message']}")
        
    except Exception as e:
        logger.error(f"Error sending alert: {str(e)}")

def send_slack_notification(alert: Dict[str, Any], result: Dict[str, Any], webhook_url: str) -> None:
    """
    Send notification to Slack via webhook
    """
    try:
        color = "#ff0000" if alert['severity'] == 'HIGH' else "#ffaa00"
        
        slack_message = {
            "attachments": [
                {
                    "color": color,
                    "title": f"API Alert: {alert['message']}",
                    "fields": [
                        {"title": "Endpoint", "value": result['endpoint_name'], "short": True},
                        {"title": "URL", "value": result['url'], "short": True},
                        {"title": "Region", "value": result['region'], "short": True},
                        {"title": "Status Code", "value": str(result['status_code']), "short": True},
                        {"title": "Response Time", "value": f"{result['response_time_ms']}ms", "short": True},
                        {"title": "Timestamp", "value": result['timestamp'], "short": True}
                    ],
                    "footer": "API Health Monitor",
                    "ts": int(time.time())
                }
            ]
        }
        
        response = requests.post(
            webhook_url,
            json=slack_message,
            timeout=10
        )
        
        if response.status_code == 200:
            logger.info(f"Sent Slack notification for {result['endpoint_name']}")
        else:
            logger.warning(f"Failed to send Slack notification: {response.status_code}")
            
    except Exception as e:
        logger.error(f"Error sending Slack notification: {str(e)}")