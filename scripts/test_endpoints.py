#!/usr/bin/env python3
"""
Test script to validate API endpoints before deployment
"""

import json
import requests
import time
from typing import Dict, List, Any

def load_endpoints(config_file: str = "config/api_endpoints.json") -> List[Dict[str, Any]]:
    """Load API endpoints from configuration file"""
    try:
        with open(config_file, 'r') as f:
            config = json.load(f)
            return config.get('endpoints', [])
    except FileNotFoundError:
        print(f"Configuration file {config_file} not found")
        return []
    except json.JSONDecodeError:
        print(f"Invalid JSON in {config_file}")
        return []

def test_endpoint(endpoint: Dict[str, Any]) -> Dict[str, Any]:
    """Test a single API endpoint"""
    print(f"\nTesting {endpoint['name']}...")
    print(f"   URL: {endpoint['url']}")
    
    start_time = time.time()
    
    try:
        response = requests.request(
            method=endpoint.get('method', 'GET'),
            url=endpoint['url'],
            headers=endpoint.get('headers', {}),
            timeout=endpoint.get('timeout', 30)
        )
        
        response_time = (time.time() - start_time) * 1000
        expected_status = endpoint.get('expected_status', 200)
        
        result = {
            'name': endpoint['name'],
            'url': endpoint['url'],
            'status_code': response.status_code,
            'response_time_ms': round(response_time, 2),
            'success': response.status_code == expected_status,
            'expected_status': expected_status,
            'response_size': len(response.content)
        }
        
        if result['success']:
            print(f"   Status: {response.status_code} (Expected: {expected_status})")
            print(f"   Response time: {response_time:.2f}ms")
            print(f"   Response size: {len(response.content)} bytes")
        else:
            print(f"   Status: {response.status_code} (Expected: {expected_status})")
            print(f"   Response time: {response_time:.2f}ms")
        
        return result
        
    except requests.exceptions.Timeout:
        print(f"   Timeout after {endpoint.get('timeout', 30)}s")
        return {
            'name': endpoint['name'],
            'url': endpoint['url'],
            'status_code': 0,
            'response_time_ms': endpoint.get('timeout', 30) * 1000,
            'success': False,
            'error': 'Timeout'
        }
        
    except requests.exceptions.ConnectionError:
        print(f"   Connection error")
        return {
            'name': endpoint['name'],
            'url': endpoint['url'],
            'status_code': 0,
            'response_time_ms': (time.time() - start_time) * 1000,
            'success': False,
            'error': 'Connection Error'
        }
        
    except Exception as e:
        print(f"   Error: {str(e)}")
        return {
            'name': endpoint['name'],
            'url': endpoint['url'],
            'status_code': 0,
            'response_time_ms': (time.time() - start_time) * 1000,
            'success': False,
            'error': str(e)
        }

def main():
    """Main test function"""
    print("API Endpoint Testing Tool")
    print("=" * 50)
    
    endpoints = load_endpoints()
    
    if not endpoints:
        print("No endpoints found to test")
        return
    
    print(f"Found {len(endpoints)} endpoints to test")
    
    results = []
    successful = 0
    
    for endpoint in endpoints:
        result = test_endpoint(endpoint)
        results.append(result)
        if result['success']:
            successful += 1
    
    # Summary
    print("\n" + "=" * 50)
    print("Test Summary")
    print("=" * 50)
    
    print(f"Total endpoints: {len(results)}")
    print(f"Successful: {successful}")
    print(f"Failed: {len(results) - successful}")
    print(f"Success rate: {(successful / len(results) * 100):.1f}%")
    
    # Detailed results
    print("\nDetailed Results:")
    for result in results:
        status = "PASS" if result['success'] else "FAIL"
        print(f"{status} {result['name']}: {result.get('status_code', 'N/A')} ({result['response_time_ms']:.0f}ms)")
    
    # Performance analysis
    successful_results = [r for r in results if r['success']]
    if successful_results:
        avg_response_time = sum(r['response_time_ms'] for r in successful_results) / len(successful_results)
        max_response_time = max(r['response_time_ms'] for r in successful_results)
        min_response_time = min(r['response_time_ms'] for r in successful_results)
        
        print(f"\nPerformance Metrics (Successful requests only):")
        print(f"   Average response time: {avg_response_time:.2f}ms")
        print(f"   Fastest response: {min_response_time:.2f}ms")
        print(f"   Slowest response: {max_response_time:.2f}ms")
    
    # Recommendations
    print(f"\nRecommendations:")
    failed_results = [r for r in results if not r['success']]
    if failed_results:
        print(f"   - Fix {len(failed_results)} failed endpoint(s) before deployment")
        for result in failed_results:
            print(f"     - {result['name']}: {result.get('error', 'Unknown error')}")
    
    slow_results = [r for r in successful_results if r['response_time_ms'] > 2000]
    if slow_results:
        print(f"   - Consider increasing timeout for {len(slow_results)} slow endpoint(s)")
        for result in slow_results:
            print(f"     - {result['name']}: {result['response_time_ms']:.0f}ms")
    
    if successful == len(results):
        print("   All endpoints are healthy and ready for monitoring!")
    
    print("\nReady to deploy? Run: ./scripts/deploy.sh")

if __name__ == "__main__":
    main()