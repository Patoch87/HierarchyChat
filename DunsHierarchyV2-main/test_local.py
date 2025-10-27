#!/usr/bin/env python3
import requests
import json
import sys

# Use the local backend URL
BACKEND_URL = "http://localhost:8001/api"

print(f"Using backend URL: {BACKEND_URL}")

# Test data
APPLE_DUNS = "804735132"
MICROSOFT_DUNS = "006073700"
NO_HIERARCHY_DUNS = "004438398"  # STONEY POINT (no hierarchy data)

def test_company_hierarchy(duns):
    """Test the company hierarchy endpoint with a DUNS number"""
    print(f"\nTesting company hierarchy for DUNS: {duns}")
    try:
        response = requests.get(f"{BACKEND_URL}/company-hierarchy/{duns}", timeout=10)
        
        print(f"Response status: {response.status_code}")
        if response.status_code != 200:
            print(f"Error response: {response.text[:500]}")
            return False
        
        data = response.json()
        print(f"Response data: {json.dumps(data, indent=2)[:1000]}...")
        
        # Check if hierarchy data is present
        if "hierarchy" in data:
            hierarchy = data["hierarchy"]
            if hierarchy and "globalUltimate" in hierarchy:
                print(f"Global Ultimate: {hierarchy['globalUltimate'].get('primaryName')} (DUNS: {hierarchy['globalUltimate'].get('duns')})")
                if "subsidiaries" in hierarchy and hierarchy["subsidiaries"]:
                    print(f"Subsidiaries: {len(hierarchy['subsidiaries'])}")
                else:
                    print("No subsidiaries found")
                if "familyTreeMembers" in hierarchy and hierarchy["familyTreeMembers"]:
                    print(f"Family Tree Members: {len(hierarchy['familyTreeMembers'])}")
                else:
                    print("No family tree members found")
                return True
            else:
                print("No hierarchy data found")
                return False
        else:
            print("Response missing hierarchy field")
            return False
    except requests.exceptions.Timeout:
        print(f"Request timed out for DUNS: {duns}")
        return False
    except Exception as e:
        print(f"Error: {str(e)}")
        return False

def test_hierarchy_in_unified_search(duns):
    """Test that unified search results include corporate_hierarchy field"""
    print(f"\nTesting hierarchy data in unified search for DUNS: {duns}")
    try:
        response = requests.post(
            f"{BACKEND_URL}/unified-search",
            json={"duns": duns},
            timeout=10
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
        
        if "corporate_hierarchy" in first_result:
            print("\nCorporate hierarchy found in result!")
            hierarchy = first_result["corporate_hierarchy"]
            print(f"Hierarchy data: {json.dumps(hierarchy, indent=2)[:1000]}...")
            
            # Check hierarchy structure
            if "globalUltimate" in hierarchy:
                print(f"Global Ultimate: {hierarchy['globalUltimate'].get('primaryName')} (DUNS: {hierarchy['globalUltimate'].get('duns')})")
                if "subsidiaries" in hierarchy and hierarchy["subsidiaries"]:
                    print(f"Subsidiaries: {len(hierarchy['subsidiaries'])}")
                else:
                    print("No subsidiaries found")
                if "familyTreeMembers" in hierarchy and hierarchy["familyTreeMembers"]:
                    print(f"Family Tree Members: {len(hierarchy['familyTreeMembers'])}")
                else:
                    print("No family tree members found")
                return True
            else:
                print("Hierarchy missing globalUltimate field")
                return False
        else:
            print("Result missing corporate_hierarchy field")
            return False
    except requests.exceptions.Timeout:
        print(f"Request timed out for DUNS: {duns}")
        return False
    except Exception as e:
        print(f"Error: {str(e)}")
        return False

if __name__ == "__main__":
    print("Testing Apple hierarchy:")
    test_company_hierarchy(APPLE_DUNS)
    
    print("\nTesting Microsoft hierarchy:")
    test_company_hierarchy(MICROSOFT_DUNS)
    
    print("\nTesting STONEY POINT (no hierarchy):")
    test_company_hierarchy(NO_HIERARCHY_DUNS)
    
    print("\nTesting hierarchy in unified search (Apple):")
    test_hierarchy_in_unified_search(APPLE_DUNS)
    
    print("\nTesting hierarchy in unified search (Microsoft):")
    test_hierarchy_in_unified_search(MICROSOFT_DUNS)
    
    print("\nTesting hierarchy in unified search (STONEY POINT):")
    test_hierarchy_in_unified_search(NO_HIERARCHY_DUNS)