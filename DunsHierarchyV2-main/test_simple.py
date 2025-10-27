#!/usr/bin/env python3
import requests
import json
import sys

# Get the backend URL from the frontend .env file
with open('/app/frontend/.env', 'r') as f:
    for line in f:
        if line.startswith('REACT_APP_BACKEND_URL='):
            BACKEND_URL = line.strip().split('=')[1].strip('"\'') + '/api'
            break

print(f"Using backend URL: {BACKEND_URL}")

# Test data
APPLE_DUNS = "804735132"
MICROSOFT_DUNS = "006073700"
NO_HIERARCHY_DUNS = "004438398"  # STONEY POINT (no hierarchy data)

def test_endpoint(duns):
    """Test the company hierarchy endpoint with a DUNS number"""
    print(f"\nTesting company hierarchy for DUNS: {duns}")
    try:
        response = requests.get(f"{BACKEND_URL}/company-hierarchy/{duns}", timeout=5)
        
        print(f"Response status: {response.status_code}")
        if response.status_code != 200:
            print(f"Error response: {response.text[:500]}")
            return False
        
        data = response.json()
        print(f"Response data: {json.dumps(data, indent=2)[:1000]}...")
        return True
    except requests.exceptions.Timeout:
        print(f"Request timed out for DUNS: {duns}")
        return False
    except Exception as e:
        print(f"Error: {str(e)}")
        return False

if __name__ == "__main__":
    print("Testing Apple hierarchy:")
    test_endpoint(APPLE_DUNS)
    
    print("\nTesting Microsoft hierarchy:")
    test_endpoint(MICROSOFT_DUNS)
    
    print("\nTesting STONEY POINT (no hierarchy):")
    test_endpoint(NO_HIERARCHY_DUNS)