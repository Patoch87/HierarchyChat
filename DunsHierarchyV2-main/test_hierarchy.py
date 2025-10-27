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

def test_company_hierarchy(duns):
    """Test the company hierarchy endpoint with a DUNS number"""
    print(f"\nTesting company hierarchy for DUNS: {duns}")
    response = requests.get(f"{BACKEND_URL}/company-hierarchy/{duns}")
    
    print(f"Response status: {response.status_code}")
    if response.status_code != 200:
        print(f"Error response: {response.text[:500]}")
        return False
    
    data = response.json()
    print(f"Response data: {json.dumps(data, indent=2)[:1000]}...")
    return True

def test_hierarchy_in_unified_search(duns):
    """Test that unified search results include corporate_hierarchy field"""
    print(f"\nTesting hierarchy data in unified search for DUNS: {duns}")
    response = requests.post(
        f"{BACKEND_URL}/unified-search",
        json={"duns": duns}
    )
    
    print(f"Response status: {response.status_code}")
    if response.status_code != 200:
        print(f"Error response: {response.text[:500]}")
        return False
    
    data = response.json()
    if data["total_count"] == 0:
        print(f"No results found for DUNS: {duns}")
        return False
    
    first_result = data["results"][0]
    if "corporate_hierarchy" not in first_result:
        print("Result missing corporate_hierarchy field")
        return False
    
    hierarchy = first_result["corporate_hierarchy"]
    print(f"Hierarchy data: {json.dumps(hierarchy, indent=2)[:1000]}...")
    return True

if __name__ == "__main__":
    print("Testing Apple hierarchy:")
    test_company_hierarchy(APPLE_DUNS)
    
    print("\nTesting Microsoft hierarchy:")
    test_company_hierarchy(MICROSOFT_DUNS)
    
    print("\nTesting STONEY POINT (no hierarchy):")
    test_company_hierarchy(NO_HIERARCHY_DUNS)
    
    print("\nTesting hierarchy in unified search (Apple):")
    test_hierarchy_in_unified_search(APPLE_DUNS)