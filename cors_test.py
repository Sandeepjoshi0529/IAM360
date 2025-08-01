#!/usr/bin/env python3
"""
Test CORS headers specifically
"""

import requests
import os
from dotenv import load_dotenv

load_dotenv('/app/frontend/.env')
BACKEND_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://3e49c151-bf5b-451d-ac69-115adce322b4.preview.emergentagent.com')
API_BASE_URL = f"{BACKEND_URL}/api"

def test_cors():
    print("Testing CORS headers...")
    
    # Test preflight request
    try:
        response = requests.options(
            f"{API_BASE_URL}/session",
            headers={
                'Origin': 'https://example.com',
                'Access-Control-Request-Method': 'POST',
                'Access-Control-Request-Headers': 'Content-Type'
            },
            timeout=10
        )
        
        print(f"OPTIONS Status: {response.status_code}")
        print("CORS Headers:")
        for header, value in response.headers.items():
            if 'access-control' in header.lower():
                print(f"  {header}: {value}")
                
    except Exception as e:
        print(f"CORS test error: {e}")

    # Test actual POST request
    try:
        response = requests.post(
            f"{API_BASE_URL}/session",
            json={"session_name": "CORS Test"},
            headers={
                'Content-Type': 'application/json',
                'Origin': 'https://example.com'
            },
            timeout=10
        )
        
        print(f"\nPOST Status: {response.status_code}")
        print("Response CORS Headers:")
        for header, value in response.headers.items():
            if 'access-control' in header.lower():
                print(f"  {header}: {value}")
                
    except Exception as e:
        print(f"POST CORS test error: {e}")

if __name__ == "__main__":
    test_cors()