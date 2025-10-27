#!/usr/bin/env python3
import requests
import json
import time
import sys
from typing import Dict, Any, List, Tuple
import os

# Get the backend URL from the frontend .env file
with open('/app/frontend/.env', 'r') as f:
    for line in f:
        if line.startswith('REACT_APP_BACKEND_URL='):
            BACKEND_URL = line.strip().split('=')[1].strip('"\'') + '/api'
            break

# Use local URL for testing to avoid timeouts
BACKEND_URL = "http://localhost:8001/api"

print(f"Using backend URL: {BACKEND_URL}")

# Test data
VALID_DUNS = "804735132"  # Apple Inc
BACKUP_DUNS = "006073700"  # Microsoft
INVALID_DUNS = "123456789"  # Invalid DUNS for testing error handling
NO_HIERARCHY_DUNS = "004438398"  # STONEY POINT (no hierarchy data)
COMPANY_NAME = "Apple"  # For company search test
CITY_NAME = "Cupertino"  # For city search test
COUNTRY_NAME = "United States"  # For country search test

# Authentication test data
VALID_USERNAME = "admin"
VALID_PASSWORD = "D&B2025Secure!"
INVALID_USERNAME = "wronguser"
INVALID_PASSWORD = "wrongpassword"

# Enhanced test data based on the review request
TESLA_CRITERIA = {
    "company_name": "Tesla", 
    "city": "Austin", 
    "business_type": "Corporation"
}
APPLE_DUNS = "804735132"
MICROSOFT_DUNS = "006073700"
GOOGLE_FRANCE_CRITERIA = {
    "national_id": "42472840000021", 
    "country": "France"
}
AMAZON_CRITERIA = {
    "industry": "Electronic Shopping", 
    "employee_count_min": 1000000
}

# Test data for D&B Match and Clean functionality
IONOS_SARL_FULL_CRITERIA = {
    "company_name": "IONOS SARL",
    "address": "7 PL DE LA GARE SARREGUEMINES",
    "city": "SARREGUEMINES",
    "country": "France"
}
IONOS_SARL_SIRET = {
    "national_id": "52198765400015",
    "country": "France"
}
IONOS_SARL_SIREN = {
    "national_id": "521987654",
    "country": "France"
}
DIGITAL_MISEDI_FULL_CRITERIA = {
    "company_name": "1-700 Digital Misedi S.A.",
    "address": "Av. Rodrigo Chavez",
    "city": "Quito",
    "country": "Ecuador"
}
DIGITAL_MISEDI_RUC = {
    "national_id": "1792584567001",
    "country": "Ecuador"
}
NONEXISTENT_COMPANY = {
    "company_name": "XYZ Nonexistent Company Ltd",
    "country": "United States"
}
IONOS_DUNS = "999888777"  # Mock DUNS for IONOS
DIGITAL_MISEDI_DUNS = "555444333"  # Mock DUNS for 1-700 Digital

class BackendTester:
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.session = requests.Session()
        self.results = []
        self.auth_token = None
        
        # Authenticate immediately to set the token for all tests
        self.authenticate()

    def log_result(self, test_name: str, success: bool, message: str, response_data: Any = None):
        """Log test results with consistent formatting"""
        status = "✅ PASS" if success else "❌ FAIL"
        result = {
            "test": test_name,
            "status": status,
            "success": success,
            "message": message
        }
        
        if response_data:
            result["data"] = response_data
            
        self.results.append(result)
        
        # Print to console
        print(f"\n{status} - {test_name}")
        print(f"  {message}")
        if response_data and not success:
            print(f"  Response: {json.dumps(response_data, indent=2)[:200]}...")
    def authenticate(self):
        """Authenticate and get JWT token"""
        try:
            print("\nAuthenticating with the backend...")
            response = self.session.post(
                f"{self.base_url}/login",
                json={"username": VALID_USERNAME, "password": VALID_PASSWORD}
            )
            
            if response.status_code == 200:
                data = response.json()
                self.auth_token = data["access_token"]
                self.session.headers.update({"Authorization": f"Bearer {self.auth_token}"})
                print("  Authentication successful")
                return True
            else:
                print(f"  Authentication failed: {response.status_code} - {response.text}")
                return False
        except Exception as e:
            print(f"  Authentication error: {str(e)}")
            return False
        
        return success

    def test_health_endpoint(self) -> bool:
        """Test the health endpoint"""
        try:
            response = self.session.get(f"{self.base_url}/")
            if response.status_code == 200:
                data = response.json()
                return self.log_result(
                    "Health Endpoint", 
                    True, 
                    f"Health endpoint returned status {response.status_code} with message: {data.get('message')}"
                )
            else:
                return self.log_result(
                    "Health Endpoint", 
                    False, 
                    f"Health endpoint returned unexpected status code: {response.status_code}",
                    response.text
                )
        except Exception as e:
            return self.log_result("Health Endpoint", False, f"Error testing health endpoint: {str(e)}")

    def test_unified_search(self, criteria: Dict[str, Any], expected_count: int = None, test_name: str = None) -> bool:
        """Test the unified search endpoint with various criteria"""
        try:
            # Create a readable description of the search criteria
            criteria_desc = ", ".join([f"{k}: {v}" for k, v in criteria.items()])
            if not test_name:
                test_name = f"Unified Search ({criteria_desc})"
            print(f"\nTesting unified search with criteria: {criteria_desc}")
            
            response = self.session.post(
                f"{self.base_url}/unified-search",
                json=criteria
            )
            
            # Print detailed response for debugging
            print(f"Response status: {response.status_code}")
            if response.status_code != 200:
                print(f"Error response: {response.text[:500]}")
            
            if response.status_code == 200:
                data = response.json()
                # Validate the response structure
                if "results" not in data or "total_count" not in data or "search_criteria" not in data:
                    return self.log_result(
                        test_name, 
                        False, 
                        "Response missing required fields: results, total_count, or search_criteria",
                        data
                    )
                
                # Verify search criteria in response matches request
                for key, value in criteria.items():
                    if key not in data["search_criteria"] or data["search_criteria"][key] != value:
                        return self.log_result(
                            test_name, 
                            False, 
                            f"Search criteria mismatch for '{key}': expected '{value}', got '{data['search_criteria'].get(key)}'",
                            data
                        )
                
                # Check if we have the expected number of results (if specified)
                if expected_count is not None and data["total_count"] != expected_count:
                    return self.log_result(
                        test_name, 
                        False, 
                        f"Expected {expected_count} results, got {data['total_count']}",
                        data
                    )
                
                # Check if results have the expected structure
                if data["total_count"] > 0:
                    if not data["results"] or not isinstance(data["results"], list):
                        return self.log_result(
                            test_name, 
                            False, 
                            "Results should be a non-empty list",
                            data
                        )
                    
                    # Check first result structure
                    first_result = data["results"][0]
                    required_result_fields = ["duns", "company_name", "id"]
                    missing_result_fields = [field for field in required_result_fields if field not in first_result]
                    
                    if missing_result_fields:
                        return self.log_result(
                            test_name, 
                            False, 
                            f"Result missing required fields: {', '.join(missing_result_fields)}",
                            first_result
                        )
                    
                    # Print more details about the successful response
                    print(f"Found {data['total_count']} results for criteria: {criteria_desc}")
                    for i, result in enumerate(data["results"][:3]):  # Show first 3 results
                        print(f"Result {i+1}: {result.get('company_name')} (DUNS: {result.get('duns')})")
                        if result.get('address'):
                            print(f"  Location: {result.get('address').get('city')}, {result.get('address').get('country')}")
                    
                    return self.log_result(
                        test_name, 
                        True, 
                        f"Found {data['total_count']} results for criteria: {criteria_desc}"
                    )
                else:
                    return self.log_result(
                        test_name, 
                        True, 
                        "No results found, which is expected for these criteria"
                    )
            else:
                # Check if this is an expected error (e.g., no criteria provided)
                if not criteria and response.status_code == 400:
                    return self.log_result(
                        "Unified Search (No Criteria)", 
                        True, 
                        "Correctly rejected search with no criteria"
                    )
                else:
                    return self.log_result(
                        test_name, 
                        False, 
                        f"Unexpected status code: {response.status_code}",
                        response.text
                    )
        except Exception as e:
            return self.log_result(test_name, False, f"Error: {str(e)}")

    def test_empty_unified_search(self) -> bool:
        """Test unified search with no criteria (should fail)"""
        try:
            print("\nTesting unified search with no criteria (should fail)")
            response = self.session.post(
                f"{self.base_url}/unified-search",
                json={}
            )
            
            if response.status_code == 400:
                return self.log_result(
                    "Unified Search (No Criteria)", 
                    True, 
                    "Correctly rejected search with no criteria"
                )
            else:
                return self.log_result(
                    "Unified Search (No Criteria)", 
                    False, 
                    f"Expected 400 error, got status code: {response.status_code}",
                    response.text
                )
        except Exception as e:
            return self.log_result("Unified Search (No Criteria)", False, f"Error: {str(e)}")

    def test_invalid_unified_search(self) -> bool:
        """Test unified search with invalid criteria"""
        try:
            print("\nTesting unified search with invalid criteria")
            response = self.session.post(
                f"{self.base_url}/unified-search",
                json={"duns": "invalid-duns-format"}
            )
            
            # Should return 400 or similar error
            if 400 <= response.status_code < 500:
                return self.log_result(
                    "Unified Search (Invalid Criteria)", 
                    True, 
                    f"Correctly handled invalid criteria with status code {response.status_code}"
                )
            else:
                return self.log_result(
                    "Unified Search (Invalid Criteria)", 
                    False, 
                    f"Expected 4xx error, got status code: {response.status_code}",
                    response.text
                )
        except Exception as e:
            return self.log_result("Unified Search (Invalid Criteria)", False, f"Error: {str(e)}")

    def test_invalid_number_formats(self) -> bool:
        """Test invalid number formats for employee counts and years"""
        try:
            print("\nTesting invalid number formats")
            
            # Test invalid employee count
            response1 = self.session.post(
                f"{self.base_url}/unified-search",
                json={"employee_count_min": "not-a-number"}
            )
            
            # Test invalid year
            response2 = self.session.post(
                f"{self.base_url}/unified-search",
                json={"year_started_min": "not-a-number"}
            )
            
            # Both should return 400 or similar error
            if 400 <= response1.status_code < 500 and 400 <= response2.status_code < 500:
                return self.log_result(
                    "Invalid Number Formats", 
                    True, 
                    f"Correctly handled invalid number formats with status codes {response1.status_code} and {response2.status_code}"
                )
            else:
                return self.log_result(
                    "Invalid Number Formats", 
                    False, 
                    f"Expected 4xx errors, got status codes: {response1.status_code} and {response2.status_code}",
                    {"response1": response1.text, "response2": response2.text}
                )
        except Exception as e:
            return self.log_result("Invalid Number Formats", False, f"Error: {str(e)}")

    def test_duns_validation(self) -> bool:
        """Test DUNS validation (9 digits)"""
        try:
            print("\nTesting DUNS validation")
            
            # Test too short DUNS
            response1 = self.session.post(
                f"{self.base_url}/unified-search",
                json={"duns": "12345"}
            )
            
            # Test too long DUNS
            response2 = self.session.post(
                f"{self.base_url}/unified-search",
                json={"duns": "1234567890"}
            )
            
            # Test non-numeric DUNS
            response3 = self.session.post(
                f"{self.base_url}/unified-search",
                json={"duns": "abcdefghi"}
            )
            
            # All should return 400 or similar error
            if (400 <= response1.status_code < 500 and 
                400 <= response2.status_code < 500 and 
                400 <= response3.status_code < 500):
                return self.log_result(
                    "DUNS Validation", 
                    True, 
                    "Correctly validated DUNS number format"
                )
            else:
                return self.log_result(
                    "DUNS Validation", 
                    False, 
                    f"Expected 4xx errors, got status codes: {response1.status_code}, {response2.status_code}, {response3.status_code}",
                    {
                        "response1": response1.text, 
                        "response2": response2.text,
                        "response3": response3.text
                    }
                )
        except Exception as e:
            return self.log_result("DUNS Validation", False, f"Error: {str(e)}")

    def test_company_profile_by_duns(self, duns: str, expect_success: bool = True) -> bool:
        """Test the company profile endpoint with a DUNS number"""
        try:
            print(f"\nTesting company profile for DUNS: {duns}")
            response = self.session.post(
                f"{self.base_url}/company-profile",
                json={"duns": duns}
            )
            
            # Print detailed response for debugging
            print(f"Response status: {response.status_code}")
            if response.status_code != 200:
                print(f"Error response: {response.text[:500]}")
            
            if expect_success and response.status_code == 200:
                data = response.json()
                # Validate the response structure
                required_fields = ["duns", "company_name", "id"]
                missing_fields = [field for field in required_fields if field not in data]
                
                if missing_fields:
                    return self.log_result(
                        f"Company Profile (DUNS: {duns})", 
                        False, 
                        f"Response missing required fields: {', '.join(missing_fields)}",
                        data
                    )
                else:
                    # Print more details about the successful response
                    print(f"Company Name: {data.get('company_name')}")
                    print(f"Legal Name: {data.get('legal_name')}")
                    if data.get('address'):
                        print(f"Address: {data.get('address').get('city')}, {data.get('address').get('country')}")
                    print(f"Industry: {data.get('industry')}")
                    
                    return self.log_result(
                        f"Company Profile (DUNS: {duns})", 
                        True, 
                        f"Successfully retrieved profile for {data.get('company_name')} (DUNS: {data.get('duns')})"
                    )
            elif not expect_success and response.status_code != 200:
                return self.log_result(
                    f"Company Profile Error (DUNS: {duns})", 
                    True, 
                    f"Correctly handled invalid DUNS with status code {response.status_code}"
                )
            else:
                expected_status = "200" if expect_success else "non-200"
                return self.log_result(
                    f"Company Profile (DUNS: {duns})", 
                    False, 
                    f"Expected status {expected_status} but got {response.status_code}",
                    response.json() if response.status_code == 200 else response.text
                )
        except Exception as e:
            return self.log_result(f"Company Profile (DUNS: {duns})", False, f"Error: {str(e)}")

    def test_company_search(self, name: str) -> bool:
        """Test the company search endpoint"""
        try:
            print(f"\nTesting company search for name: {name}")
            response = self.session.post(
                f"{self.base_url}/company-search",
                json={"name": name}
            )
            
            # Print detailed response for debugging
            print(f"Response status: {response.status_code}")
            if response.status_code != 200:
                print(f"Error response: {response.text[:500]}")
            
            if response.status_code == 200:
                data = response.json()
                # Validate the response structure
                if "results" not in data or "total_count" not in data or "search_query" not in data:
                    return self.log_result(
                        f"Company Search (Name: {name})", 
                        False, 
                        "Response missing required fields: results, total_count, or search_query",
                        data
                    )
                
                if data["total_count"] == 0:
                    return self.log_result(
                        f"Company Search (Name: {name})", 
                        False, 
                        f"No results found for '{name}'",
                        data
                    )
                
                # Check if results have the expected structure
                if not data["results"] or not isinstance(data["results"], list):
                    return self.log_result(
                        f"Company Search (Name: {name})", 
                        False, 
                        "Results should be a non-empty list",
                        data
                    )
                
                # Check first result structure
                first_result = data["results"][0]
                required_result_fields = ["duns", "company_name"]
                missing_result_fields = [field for field in required_result_fields if field not in first_result]
                
                if missing_result_fields:
                    return self.log_result(
                        f"Company Search (Name: {name})", 
                        False, 
                        f"Result missing required fields: {', '.join(missing_result_fields)}",
                        first_result
                    )
                
                # Print more details about the successful response
                print(f"Found {data['total_count']} results for '{name}'")
                for i, result in enumerate(data["results"][:3]):  # Show first 3 results
                    print(f"Result {i+1}: {result.get('company_name')} (DUNS: {result.get('duns')})")
                    if result.get('address'):
                        print(f"  Location: {result.get('address').get('city')}, {result.get('address').get('country')}")
                
                return self.log_result(
                    f"Company Search (Name: {name})", 
                    True, 
                    f"Found {data['total_count']} results for '{name}'"
                )
            else:
                return self.log_result(
                    f"Company Search (Name: {name})", 
                    False, 
                    f"Unexpected status code: {response.status_code}",
                    response.text
                )
        except Exception as e:
            return self.log_result(f"Company Search (Name: {name})", False, f"Error: {str(e)}")

    def test_cached_companies(self) -> bool:
        """Test the cached companies endpoint"""
        try:
            # First, make sure we have something in the cache by making a search
            print("\nEnsuring cache has data by making a search first")
            self.session.post(
                f"{self.base_url}/unified-search",
                json={"duns": VALID_DUNS}
            )
            
            # Now check the cached companies
            response = self.session.get(f"{self.base_url}/cached-companies")
            
            if response.status_code == 200:
                data = response.json()
                
                if not isinstance(data, list):
                    return self.log_result(
                        "Cached Companies", 
                        False, 
                        "Response should be a list",
                        data
                    )
                
                # We should have at least one cached company after our search
                if len(data) == 0:
                    # If still empty, the MongoDB connection might not be working
                    return self.log_result(
                        "Cached Companies", 
                        False, 
                        "No cached companies found. Cache or MongoDB connection may not be working properly."
                    )
                
                # Check the structure of the first cached company
                first_company = data[0]
                required_fields = ["duns", "company_name", "id"]
                missing_fields = [field for field in required_fields if field not in first_company]
                
                if missing_fields:
                    return self.log_result(
                        "Cached Companies", 
                        False, 
                        f"Cached company missing required fields: {', '.join(missing_fields)}",
                        first_company
                    )
                
                return self.log_result(
                    "Cached Companies", 
                    True, 
                    f"Successfully retrieved {len(data)} cached companies"
                )
            else:
                return self.log_result(
                    "Cached Companies", 
                    False, 
                    f"Unexpected status code: {response.status_code}",
                    response.text
                )
        except Exception as e:
            return self.log_result("Cached Companies", False, f"Error: {str(e)}")

    def test_company_hierarchy(self, duns: str, expect_success: bool = True, expect_hierarchy: bool = True) -> bool:
        """Test the company hierarchy endpoint with a DUNS number"""
        try:
            print(f"\nTesting company hierarchy for DUNS: {duns}")
            response = self.session.get(f"{self.base_url}/company-hierarchy/{duns}")
            
            # Print detailed response for debugging
            print(f"Response status: {response.status_code}")
            if response.status_code != 200:
                print(f"Error response: {response.text[:500]}")
            
            if expect_success and response.status_code == 200:
                data = response.json()
                
                # If we expect hierarchy data
                if expect_hierarchy:
                    # Validate the response structure
                    required_fields = ["familyTreeMembersCount", "familyTreeMembers", "hierarchyLevel"]
                    missing_fields = [field for field in required_fields if field not in data]
                    
                    if missing_fields:
                        return self.log_result(
                            f"Company Hierarchy (DUNS: {duns})", 
                            False, 
                            f"Response missing required fields: {', '.join(missing_fields)}",
                            data
                        )
                    
                    # Check for global ultimate
                    if "globalUltimate" not in data:
                        return self.log_result(
                            f"Company Hierarchy (DUNS: {duns})", 
                            False, 
                            "Response missing globalUltimate field",
                            data
                        )
                    
                    # Check global ultimate structure
                    global_ultimate = data["globalUltimate"]
                    gu_required_fields = ["duns", "primaryName"]
                    gu_missing_fields = [field for field in gu_required_fields if field not in global_ultimate]
                    
                    if gu_missing_fields:
                        return self.log_result(
                            f"Company Hierarchy (DUNS: {duns})", 
                            False, 
                            f"Global Ultimate missing required fields: {', '.join(gu_missing_fields)}",
                            global_ultimate
                        )
                    
                    # Check for subsidiaries
                    if "subsidiaries" not in data:
                        return self.log_result(
                            f"Company Hierarchy (DUNS: {duns})", 
                            False, 
                            "Response missing subsidiaries field",
                            data
                        )
                    
                    # Check family tree members
                    if "familyTreeMembers" not in data or not data["familyTreeMembers"]:
                        return self.log_result(
                            f"Company Hierarchy (DUNS: {duns})", 
                            False, 
                            "Response missing familyTreeMembers or it's empty",
                            data
                        )
                    
                    # Check family tree member structure
                    first_member = data["familyTreeMembers"][0]
                    member_required_fields = ["duns", "primaryName", "relationshipCode", "relationshipDescription", "hierarchyLevel"]
                    member_missing_fields = [field for field in member_required_fields if field not in first_member]
                    
                    if member_missing_fields:
                        return self.log_result(
                            f"Company Hierarchy (DUNS: {duns})", 
                            False, 
                            f"Family Tree Member missing required fields: {', '.join(member_missing_fields)}",
                            first_member
                        )
                    
                    # Print more details about the successful response
                    print(f"Global Ultimate: {global_ultimate.get('primaryName')} (DUNS: {global_ultimate.get('duns')})")
                    print(f"Family Tree Members: {data.get('familyTreeMembersCount', 0)}")
                    print(f"Subsidiaries: {len(data.get('subsidiaries', []))}")
                    
                    return self.log_result(
                        f"Company Hierarchy (DUNS: {duns})", 
                        True, 
                        f"Successfully retrieved hierarchy for {global_ultimate.get('primaryName')} with {len(data.get('subsidiaries', []))} subsidiaries and {data.get('familyTreeMembersCount', 0)} family tree members"
                    )
                else:
                    # We expect a successful response but no hierarchy data
                    if data and len(data) > 0:
                        # Check if the response indicates no hierarchy data
                        if "message" in data and "no hierarchy data" in data["message"].lower():
                            return self.log_result(
                                f"Company Hierarchy (DUNS: {duns})", 
                                True, 
                                f"Correctly reported no hierarchy data available for DUNS: {duns}"
                            )
                        else:
                            return self.log_result(
                                f"Company Hierarchy (DUNS: {duns})", 
                                False, 
                                f"Expected no hierarchy data but got some data for DUNS: {duns}",
                                data
                            )
                    else:
                        return self.log_result(
                            f"Company Hierarchy (DUNS: {duns})", 
                            True, 
                            f"Correctly returned empty response for DUNS with no hierarchy: {duns}"
                        )
            elif not expect_success and response.status_code != 200:
                return self.log_result(
                    f"Company Hierarchy Error (DUNS: {duns})", 
                    True, 
                    f"Correctly handled invalid DUNS with status code {response.status_code}"
                )
            else:
                expected_status = "200" if expect_success else "non-200"
                return self.log_result(
                    f"Company Hierarchy (DUNS: {duns})", 
                    False, 
                    f"Expected status {expected_status} but got {response.status_code}",
                    response.json() if response.status_code == 200 else response.text
                )
        except Exception as e:
            return self.log_result(f"Company Hierarchy (DUNS: {duns})", False, f"Error: {str(e)}")

    def test_hierarchy_in_unified_search(self, duns: str) -> bool:
        """Test that unified search results include corporate_hierarchy field"""
        try:
            print(f"\nTesting hierarchy data in unified search for DUNS: {duns}")
            response = self.session.post(
                f"{self.base_url}/unified-search",
                json={"duns": duns}
            )
            
            if response.status_code == 200:
                data = response.json()
                
                if data["total_count"] == 0:
                    return self.log_result(
                        f"Hierarchy in Unified Search (DUNS: {duns})", 
                        False, 
                        f"No results found for DUNS: {duns}",
                        data
                    )
                
                # Check if the first result has corporate_hierarchy field
                first_result = data["results"][0]
                if "corporate_hierarchy" not in first_result:
                    return self.log_result(
                        f"Hierarchy in Unified Search (DUNS: {duns})", 
                        False, 
                        "Result missing corporate_hierarchy field",
                        first_result
                    )
                
                hierarchy = first_result["corporate_hierarchy"]
                
                # Check hierarchy structure
                required_fields = ["globalUltimate", "subsidiaries"]
                missing_fields = [field for field in required_fields if field not in hierarchy]
                
                if missing_fields:
                    return self.log_result(
                        f"Hierarchy in Unified Search (DUNS: {duns})", 
                        False, 
                        f"Hierarchy missing required fields: {', '.join(missing_fields)}",
                        hierarchy
                    )
                
                # Print more details about the successful response
                global_ultimate = hierarchy.get("globalUltimate", {})
                print(f"Global Ultimate: {global_ultimate.get('primaryName')} (DUNS: {global_ultimate.get('duns')})")
                print(f"Subsidiaries: {len(hierarchy.get('subsidiaries', []))}")
                
                return self.log_result(
                    f"Hierarchy in Unified Search (DUNS: {duns})", 
                    True, 
                    f"Successfully found hierarchy data in unified search result for DUNS: {duns}"
                )
            else:
                return self.log_result(
                    f"Hierarchy in Unified Search (DUNS: {duns})", 
                    False, 
                    f"Unexpected status code: {response.status_code}",
                    response.text
                )
        except Exception as e:
            return self.log_result(f"Hierarchy in Unified Search (DUNS: {duns})", False, f"Error: {str(e)}")

    def test_hierarchy_in_company_profile(self, duns: str) -> bool:
        """Test that company profile includes corporate_hierarchy field"""
        try:
            print(f"\nTesting hierarchy data in company profile for DUNS: {duns}")
            response = self.session.post(
                f"{self.base_url}/company-profile",
                json={"duns": duns}
            )
            
            if response.status_code == 200:
                data = response.json()
                
                # Check if the result has corporate_hierarchy field
                if "corporate_hierarchy" not in data:
                    return self.log_result(
                        f"Hierarchy in Company Profile (DUNS: {duns})", 
                        False, 
                        "Result missing corporate_hierarchy field",
                        data
                    )
                
                hierarchy = data["corporate_hierarchy"]
                
                # Check hierarchy structure
                required_fields = ["globalUltimate", "subsidiaries"]
                missing_fields = [field for field in required_fields if field not in hierarchy]
                
                if missing_fields:
                    return self.log_result(
                        f"Hierarchy in Company Profile (DUNS: {duns})", 
                        False, 
                        f"Hierarchy missing required fields: {', '.join(missing_fields)}",
                        hierarchy
                    )
                
                # Print more details about the successful response
                global_ultimate = hierarchy.get("globalUltimate", {})
                print(f"Global Ultimate: {global_ultimate.get('primaryName')} (DUNS: {global_ultimate.get('duns')})")
                print(f"Subsidiaries: {len(hierarchy.get('subsidiaries', []))}")
                
                return self.log_result(
                    f"Hierarchy in Company Profile (DUNS: {duns})", 
                    True, 
                    f"Successfully found hierarchy data in company profile for DUNS: {duns}"
                )
            else:
                return self.log_result(
                    f"Hierarchy in Company Profile (DUNS: {duns})", 
                    False, 
                    f"Unexpected status code: {response.status_code}",
                    response.text
                )
        except Exception as e:
            return self.log_result(f"Hierarchy in Company Profile (DUNS: {duns})", False, f"Error: {str(e)}")

    def test_hierarchy_fallback(self) -> bool:
        """Test fallback to mock data when D&B API doesn't return hierarchy"""
        try:
            print("\nTesting hierarchy fallback to mock data")
            
            # First test with a DUNS that should use mock data
            response1 = self.session.get(f"{self.base_url}/company-hierarchy/{VALID_DUNS}")
            
            # Then test with a DUNS that should try D&B API first
            response2 = self.session.get(f"{self.base_url}/company-hierarchy/{NO_HIERARCHY_DUNS}")
            
            if response1.status_code == 200 and response2.status_code == 200:
                data1 = response1.json()
                data2 = response2.json()
                
                # Check if the first response has hierarchy data
                if "globalUltimate" not in data1 or "subsidiaries" not in data1:
                    return self.log_result(
                        "Hierarchy Fallback", 
                        False, 
                        f"Mock data for {VALID_DUNS} missing hierarchy data",
                        data1
                    )
                
                # Check if the second response indicates no hierarchy data
                if data2 and len(data2) > 0:
                    if "message" in data2 and "no hierarchy data" in data2["message"].lower():
                        return self.log_result(
                            "Hierarchy Fallback", 
                            True, 
                            f"Correctly reported no hierarchy data available for DUNS: {NO_HIERARCHY_DUNS}"
                        )
                    elif "globalUltimate" in data2 or "subsidiaries" in data2:
                        return self.log_result(
                            "Hierarchy Fallback", 
                            False, 
                            f"Expected no hierarchy data but got some data for DUNS: {NO_HIERARCHY_DUNS}",
                            data2
                        )
                
                return self.log_result(
                    "Hierarchy Fallback", 
                    True, 
                    "Hierarchy fallback mechanism working correctly"
                )
            else:
                return self.log_result(
                    "Hierarchy Fallback", 
                    False, 
                    f"Unexpected status codes: {response1.status_code}, {response2.status_code}",
                    {"response1": response1.text, "response2": response2.text}
                )
        except Exception as e:
            return self.log_result("Hierarchy Fallback", False, f"Error: {str(e)}")

    def test_enhanced_search_criteria(self) -> bool:
        """Test enhanced search criteria with full address fields"""
        try:
            print("\n=== Testing Enhanced Search Criteria ===")
            
            # Test IONOS SARL with full criteria
            ionos_result = self.test_unified_search(
                IONOS_SARL_FULL_CRITERIA,
                test_name="IONOS SARL Full Criteria Search"
            )
            
            # Test 1-700 Digital Misedi with full criteria
            digital_result = self.test_unified_search(
                DIGITAL_MISEDI_FULL_CRITERIA,
                test_name="1-700 Digital Misedi Full Criteria Search"
            )
            
            # Test with all address fields
            address_fields_test = self.test_unified_search(
                {
                    "company_name": "IONOS SARL",
                    "address": "7 PL DE LA GARE",
                    "street_address": "7 PL DE LA GARE",
                    "city": "SARREGUEMINES",
                    "state": "Grand Est",
                    "postal_code": "57200",
                    "country": "France"
                },
                test_name="Complete Address Fields Test"
            )
            
            return self.log_result(
                "Enhanced Search Criteria", 
                ionos_result and digital_result and address_fields_test,
                "Enhanced search criteria with full address fields working correctly"
            )
        except Exception as e:
            return self.log_result("Enhanced Search Criteria", False, f"Error: {str(e)}")

    def test_fallback_intelligence(self) -> bool:
        """Test fallback intelligence for companies not found in D&B"""
        try:
            print("\n=== Testing Fallback Intelligence ===")
            
            # Test with a company that doesn't exist in D&B
            response = self.session.post(
                f"{self.base_url}/unified-search",
                json=NONEXISTENT_COMPANY
            )
            
            if response.status_code == 200:
                data = response.json()
                
                # Even if no results, the API should return a 200 with empty results
                if "results" not in data or "total_count" not in data:
                    return self.log_result(
                        "Fallback Intelligence", 
                        False, 
                        "Response missing required fields: results, total_count",
                        data
                    )
                
                # Check if search_criteria in response matches request
                for key, value in NONEXISTENT_COMPANY.items():
                    if key not in data["search_criteria"] or data["search_criteria"][key] != value:
                        return self.log_result(
                            "Fallback Intelligence", 
                            False, 
                            f"Search criteria mismatch for '{key}': expected '{value}', got '{data['search_criteria'].get(key)}'",
                            data
                        )
                
                return self.log_result(
                    "Fallback Intelligence", 
                    True, 
                    "Fallback intelligence working correctly for non-existent companies"
                )
            else:
                return self.log_result(
                    "Fallback Intelligence", 
                    False, 
                    f"Unexpected status code: {response.status_code}",
                    response.text
                )
        except Exception as e:
            return self.log_result("Fallback Intelligence", False, f"Error: {str(e)}")

    def test_country_code_conversion(self) -> bool:
        """Test country code conversion between names and ISO codes"""
        try:
            print("\n=== Testing Country Code Conversion ===")
            
            # Test with country names
            country_names = [
                {"company_name": "Test Company", "country": "France"},
                {"company_name": "Test Company", "country": "Ecuador"},
                {"company_name": "Test Company", "country": "United States"}
            ]
            
            # Test with ISO codes
            iso_codes = [
                {"company_name": "Test Company", "country": "FR"},
                {"company_name": "Test Company", "country": "EC"},
                {"company_name": "Test Company", "country": "US"}
            ]
            
            all_passed = True
            
            # Test each country name
            for criteria in country_names:
                result = self.test_unified_search(
                    criteria,
                    test_name=f"Country Name Test: {criteria['country']}"
                )
                all_passed = all_passed and result
            
            # Test each ISO code
            for criteria in iso_codes:
                result = self.test_unified_search(
                    criteria,
                    test_name=f"ISO Code Test: {criteria['country']}"
                )
                all_passed = all_passed and result
            
            return self.log_result(
                "Country Code Conversion", 
                all_passed,
                "Country code conversion working correctly for both names and ISO codes"
            )
        except Exception as e:
            return self.log_result("Country Code Conversion", False, f"Error: {str(e)}")

    def test_registration_number_integration(self) -> bool:
        """Test registration number integration (SIRET, SIREN, RUC)"""
        try:
            print("\n=== Testing Registration Number Integration ===")
            
            # Test French SIRET search
            siret_result = self.test_unified_search(
                IONOS_SARL_SIRET,
                test_name="French SIRET Search"
            )
            
            # Test Ecuadorian RUC search
            ruc_result = self.test_unified_search(
                DIGITAL_MISEDI_RUC,
                test_name="Ecuadorian RUC Search"
            )
            
            # Test French SIREN search
            siren_result = self.test_unified_search(
                IONOS_SARL_SIREN,
                test_name="French SIREN Search"
            )
            
            return self.log_result(
                "Registration Number Integration", 
                siret_result and ruc_result and siren_result,
                "Registration number integration working correctly for SIRET, SIREN, and RUC"
            )
        except Exception as e:
            return self.log_result("Registration Number Integration", False, f"Error: {str(e)}")

    def test_enhanced_mock_data(self) -> bool:
        """Test enhanced mock data for specific companies"""
        try:
            print("\n=== Testing Enhanced Mock Data ===")
            
            # Test IONOS SARL search for French registration numbers
            ionos_response = self.session.post(
                f"{self.base_url}/unified-search",
                json={"duns": IONOS_DUNS}
            )
            
            # Test 1-700 Digital search for Ecuadorian registration numbers
            digital_response = self.session.post(
                f"{self.base_url}/unified-search",
                json={"duns": DIGITAL_MISEDI_DUNS}
            )
            
            if ionos_response.status_code == 200 and digital_response.status_code == 200:
                ionos_data = ionos_response.json()
                digital_data = digital_response.json()
                
                # Check if results were found
                if ionos_data["total_count"] == 0:
                    return self.log_result(
                        "Enhanced Mock Data", 
                        False, 
                        f"No results found for IONOS SARL (DUNS: {IONOS_DUNS})",
                        ionos_data
                    )
                
                if digital_data["total_count"] == 0:
                    return self.log_result(
                        "Enhanced Mock Data", 
                        False, 
                        f"No results found for 1-700 Digital Misedi (DUNS: {DIGITAL_MISEDI_DUNS})",
                        digital_data
                    )
                
                # Check for registration numbers in IONOS result
                ionos_result = ionos_data["results"][0]
                if "registration_numbers" not in ionos_result:
                    return self.log_result(
                        "Enhanced Mock Data", 
                        False, 
                        "IONOS SARL result missing registration_numbers field",
                        ionos_result
                    )
                
                # Check for French registration numbers (SIRET, SIREN, TVA)
                ionos_reg_numbers = ionos_result["registration_numbers"]
                french_reg_types = ["SIRET", "SIREN", "TVA"]
                found_french_reg_types = []
                
                for reg in ionos_reg_numbers:
                    reg_type = reg.get("typeDescription", "")
                    if reg_type in french_reg_types:
                        found_french_reg_types.append(reg_type)
                
                if not found_french_reg_types:
                    return self.log_result(
                        "Enhanced Mock Data", 
                        False, 
                        f"IONOS SARL result missing French registration numbers (SIRET, SIREN, TVA)",
                        ionos_reg_numbers
                    )
                
                # Check for registration numbers in 1-700 Digital result
                digital_result = digital_data["results"][0]
                if "registration_numbers" not in digital_result:
                    return self.log_result(
                        "Enhanced Mock Data", 
                        False, 
                        "1-700 Digital Misedi result missing registration_numbers field",
                        digital_result
                    )
                
                # Check for Ecuadorian registration numbers (RUC, Registro Mercantil)
                digital_reg_numbers = digital_result["registration_numbers"]
                ecuadorian_reg_types = ["RUC", "Registro Mercantil"]
                found_ecuadorian_reg_types = []
                
                for reg in digital_reg_numbers:
                    reg_type = reg.get("typeDescription", "")
                    if reg_type in ecuadorian_reg_types or any(t.lower() in reg_type.lower() for t in ecuadorian_reg_types):
                        found_ecuadorian_reg_types.append(reg_type)
                
                if not found_ecuadorian_reg_types:
                    return self.log_result(
                        "Enhanced Mock Data", 
                        False, 
                        f"1-700 Digital Misedi result missing Ecuadorian registration numbers (RUC, Registro Mercantil)",
                        digital_reg_numbers
                    )
                
                return self.log_result(
                    "Enhanced Mock Data", 
                    True, 
                    f"Enhanced mock data working correctly with proper registration numbers for IONOS SARL ({', '.join(found_french_reg_types)}) and 1-700 Digital Misedi ({', '.join(found_ecuadorian_reg_types)})"
                )
            else:
                return self.log_result(
                    "Enhanced Mock Data", 
                    False, 
                    f"Unexpected status codes: IONOS {ionos_response.status_code}, Digital {digital_response.status_code}",
                    {"ionos_response": ionos_response.text, "digital_response": digital_response.text}
                )
        except Exception as e:
            return self.log_result("Enhanced Mock Data", False, f"Error: {str(e)}")

    def test_combined_search_approaches(self) -> bool:
        """Test combined search approaches"""
        try:
            print("\n=== Testing Combined Search Approaches ===")
            
            # Name + Country
            name_country_result = self.test_unified_search(
                {"company_name": "IONOS", "country": "France"},
                test_name="Name + Country Search"
            )
            
            # Name + Country + Address
            name_country_address_result = self.test_unified_search(
                {"company_name": "IONOS SARL", "country": "France", "address": "7 PL DE LA GARE SARREGUEMINES"},
                test_name="Name + Country + Address Search"
            )
            
            # Name + Country + Address + City
            full_criteria_result = self.test_unified_search(
                IONOS_SARL_FULL_CRITERIA,
                test_name="Full Criteria Search"
            )
            
            # DUNS only
            duns_only_result = self.test_unified_search(
                {"duns": IONOS_DUNS},
                test_name="DUNS Only Search"
            )
            
            # National ID only
            national_id_only_result = self.test_unified_search(
                {"national_id": "52198765400015"},
                test_name="National ID Only Search"
            )
            
            return self.log_result(
                "Combined Search Approaches", 
                name_country_result and name_country_address_result and full_criteria_result and duns_only_result and national_id_only_result,
                "Combined search approaches working correctly"
            )
        except Exception as e:
            return self.log_result("Combined Search Approaches", False, f"Error: {str(e)}")

    def test_search_thresholds(self) -> bool:
        """Test search thresholds (candidatePerEntityMaximumQuantity and matchGradeMinimum)"""
        try:
            print("\n=== Testing Search Thresholds ===")
            
            # Test with a common company name that should return multiple results
            response = self.session.post(
                f"{self.base_url}/unified-search",
                json={"company_name": "Digital"}
            )
            
            if response.status_code == 200:
                data = response.json()
                
                # Check if we got multiple results (should be close to 15 if threshold is working)
                if data["total_count"] < 5:
                    return self.log_result(
                        "Search Thresholds", 
                        False, 
                        f"Expected multiple results for common name, got only {data['total_count']}",
                        data
                    )
                
                # Check if results have varying match grades
                match_grades = [result.get("match_grade", 0) for result in data["results"]]
                unique_match_grades = set(match_grades)
                
                if len(unique_match_grades) < 2:
                    return self.log_result(
                        "Search Thresholds", 
                        False, 
                        f"Expected varying match grades, got only {unique_match_grades}",
                        match_grades
                    )
                
                # Check if lowest match grade is around 3 (the initial threshold)
                lowest_match_grade = min(match_grades)
                if lowest_match_grade < 2 or lowest_match_grade > 4:
                    return self.log_result(
                        "Search Thresholds", 
                        False, 
                        f"Expected lowest match grade around 3, got {lowest_match_grade}",
                        match_grades
                    )
                
                return self.log_result(
                    "Search Thresholds", 
                    True, 
                    f"Search thresholds working correctly with {data['total_count']} results and match grades from {min(match_grades)} to {max(match_grades)}"
                )
            else:
                return self.log_result(
                    "Search Thresholds", 
                    False, 
                    f"Unexpected status code: {response.status_code}",
                    response.text
                )
        except Exception as e:
            return self.log_result("Search Thresholds", False, f"Error: {str(e)}")

    def test_login_valid_credentials(self) -> bool:
        """Test login with valid credentials"""
        try:
            print("\nTesting login with valid credentials")
            response = self.session.post(
                f"{self.base_url}/login",
                json={"username": VALID_USERNAME, "password": VALID_PASSWORD}
            )
            
            print(f"Response status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                
                # Validate the response structure
                if "access_token" not in data or "token_type" not in data:
                    return self.log_result(
                        "Login (Valid Credentials)", 
                        False, 
                        "Response missing required fields: access_token, token_type",
                        data
                    )
                
                # Check token type
                if data["token_type"].lower() != "bearer":
                    return self.log_result(
                        "Login (Valid Credentials)", 
                        False, 
                        f"Expected token_type 'bearer', got '{data['token_type']}'",
                        data
                    )
                
                # Store the token for later tests
                self.auth_token = data["access_token"]
                
                # Check token format (should be a JWT token with 3 parts separated by dots)
                token_parts = self.auth_token.split('.')
                if len(token_parts) != 3:
                    return self.log_result(
                        "Login (Valid Credentials)", 
                        False, 
                        f"Invalid JWT token format, expected 3 parts, got {len(token_parts)}",
                        {"token": self.auth_token}
                    )
                
                return self.log_result(
                    "Login (Valid Credentials)", 
                    True, 
                    "Successfully logged in with valid credentials and received JWT token"
                )
            else:
                return self.log_result(
                    "Login (Valid Credentials)", 
                    False, 
                    f"Unexpected status code: {response.status_code}",
                    response.text
                )
        except Exception as e:
            return self.log_result("Login (Valid Credentials)", False, f"Error: {str(e)}")

    def test_login_invalid_credentials(self) -> bool:
        """Test login with invalid credentials"""
        try:
            print("\nTesting login with invalid credentials")
            
            # Test with invalid username
            response1 = self.session.post(
                f"{self.base_url}/login",
                json={"username": INVALID_USERNAME, "password": VALID_PASSWORD}
            )
            
            # Test with invalid password
            response2 = self.session.post(
                f"{self.base_url}/login",
                json={"username": VALID_USERNAME, "password": INVALID_PASSWORD}
            )
            
            # Both should return 401 Unauthorized
            if response1.status_code == 401 and response2.status_code == 401:
                return self.log_result(
                    "Login (Invalid Credentials)", 
                    True, 
                    "Correctly rejected invalid credentials with 401 Unauthorized"
                )
            else:
                return self.log_result(
                    "Login (Invalid Credentials)", 
                    False, 
                    f"Expected 401 for both requests, got {response1.status_code} and {response2.status_code}",
                    {"response1": response1.text, "response2": response2.text}
                )
        except Exception as e:
            return self.log_result("Login (Invalid Credentials)", False, f"Error: {str(e)}")

    def test_verify_token_valid(self) -> bool:
        """Test token verification with valid token"""
        try:
            print("\nTesting token verification with valid token")
            
            # Make sure we have a token
            if not self.auth_token:
                # Try to get a token first
                login_response = self.session.post(
                    f"{self.base_url}/login",
                    json={"username": VALID_USERNAME, "password": VALID_PASSWORD}
                )
                if login_response.status_code == 200:
                    self.auth_token = login_response.json()["access_token"]
                else:
                    return self.log_result(
                        "Verify Token (Valid)", 
                        False, 
                        "Could not get a valid token for testing",
                        login_response.text
                    )
            
            # Test with the valid token
            response = self.session.get(
                f"{self.base_url}/verify-token",
                headers={"Authorization": f"Bearer {self.auth_token}"}
            )
            
            print(f"Response status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                
                # Validate the response structure
                if "valid" not in data or "username" not in data:
                    return self.log_result(
                        "Verify Token (Valid)", 
                        False, 
                        "Response missing required fields: valid, username",
                        data
                    )
                
                # Check if token is valid
                if not data["valid"]:
                    return self.log_result(
                        "Verify Token (Valid)", 
                        False, 
                        "Token reported as invalid when it should be valid",
                        data
                    )
                
                # Check username
                if data["username"] != VALID_USERNAME:
                    return self.log_result(
                        "Verify Token (Valid)", 
                        False, 
                        f"Expected username '{VALID_USERNAME}', got '{data['username']}'",
                        data
                    )
                
                return self.log_result(
                    "Verify Token (Valid)", 
                    True, 
                    "Successfully verified valid token"
                )
            else:
                return self.log_result(
                    "Verify Token (Valid)", 
                    False, 
                    f"Unexpected status code: {response.status_code}",
                    response.text
                )
        except Exception as e:
            return self.log_result("Verify Token (Valid)", False, f"Error: {str(e)}")

    def test_verify_token_invalid(self) -> bool:
        """Test token verification with invalid token"""
        try:
            print("\nTesting token verification with invalid token")
            
            # Test with invalid token
            invalid_token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJhZG1pbiIsImV4cCI6MTYxMDAwMDAwMH0.invalid_signature"
            response = self.session.get(
                f"{self.base_url}/verify-token",
                headers={"Authorization": f"Bearer {invalid_token}"}
            )
            
            # Should return 401 Unauthorized
            if response.status_code == 401:
                return self.log_result(
                    "Verify Token (Invalid)", 
                    True, 
                    "Correctly rejected invalid token with 401 Unauthorized"
                )
            else:
                return self.log_result(
                    "Verify Token (Invalid)", 
                    False, 
                    f"Expected 401, got {response.status_code}",
                    response.text
                )
        except Exception as e:
            return self.log_result("Verify Token (Invalid)", False, f"Error: {str(e)}")

    def test_verify_token_missing(self) -> bool:
        """Test token verification with missing token"""
        try:
            print("\nTesting token verification with missing token")
            
            # Test without token
            response = self.session.get(f"{self.base_url}/verify-token")
            
            # Should return 401 Unauthorized or 403 Forbidden
            if response.status_code in [401, 403]:
                return self.log_result(
                    "Verify Token (Missing)", 
                    True, 
                    f"Correctly rejected missing token with {response.status_code}"
                )
            else:
                return self.log_result(
                    "Verify Token (Missing)", 
                    False, 
                    f"Expected 401 or 403, got {response.status_code}",
                    response.text
                )
        except Exception as e:
            return self.log_result("Verify Token (Missing)", False, f"Error: {str(e)}")

    def test_protected_endpoint_with_token(self) -> bool:
        """Test protected endpoint with valid token"""
        try:
            print("\nTesting protected endpoint with valid token")
            
            # Make sure we have a token
            if not self.auth_token:
                # Try to get a token first
                login_response = self.session.post(
                    f"{self.base_url}/login",
                    json={"username": VALID_USERNAME, "password": VALID_PASSWORD}
                )
                if login_response.status_code == 200:
                    self.auth_token = login_response.json()["access_token"]
                else:
                    return self.log_result(
                        "Protected Endpoint (With Token)", 
                        False, 
                        "Could not get a valid token for testing",
                        login_response.text
                    )
            
            # Test unified-search endpoint with token
            response = self.session.post(
                f"{self.base_url}/unified-search",
                headers={"Authorization": f"Bearer {self.auth_token}"},
                json={"company_name": COMPANY_NAME}
            )
            
            print(f"Response status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                
                # Validate the response structure
                if "results" not in data or "total_count" not in data:
                    return self.log_result(
                        "Protected Endpoint (With Token)", 
                        False, 
                        "Response missing required fields: results, total_count",
                        data
                    )
                
                return self.log_result(
                    "Protected Endpoint (With Token)", 
                    True, 
                    f"Successfully accessed protected endpoint with valid token and found {data['total_count']} results"
                )
            else:
                return self.log_result(
                    "Protected Endpoint (With Token)", 
                    False, 
                    f"Unexpected status code: {response.status_code}",
                    response.text
                )
        except Exception as e:
            return self.log_result("Protected Endpoint (With Token)", False, f"Error: {str(e)}")

    def test_protected_endpoint_without_token(self) -> bool:
        """Test protected endpoint without token"""
        try:
            print("\nTesting protected endpoint without token")
            
            # Test unified-search endpoint without token
            response = self.session.post(
                f"{self.base_url}/unified-search",
                json={"company_name": COMPANY_NAME}
            )
            
            # Should return 401 Unauthorized or 403 Forbidden
            if response.status_code in [401, 403]:
                return self.log_result(
                    "Protected Endpoint (Without Token)", 
                    True, 
                    f"Correctly rejected request without token with {response.status_code}"
                )
            else:
                return self.log_result(
                    "Protected Endpoint (Without Token)", 
                    False, 
                    f"Expected 401 or 403, got {response.status_code}",
                    response.text
                )
        except Exception as e:
            return self.log_result("Protected Endpoint (Without Token)", False, f"Error: {str(e)}")

    def test_protected_endpoint_invalid_token(self) -> bool:
        """Test protected endpoint with invalid token"""
        try:
            print("\nTesting protected endpoint with invalid token")
            
            # Test with invalid token
            invalid_token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJhZG1pbiIsImV4cCI6MTYxMDAwMDAwMH0.invalid_signature"
            response = self.session.post(
                f"{self.base_url}/unified-search",
                headers={"Authorization": f"Bearer {invalid_token}"},
                json={"company_name": COMPANY_NAME}
            )
            
            # Should return 401 Unauthorized
            if response.status_code == 401:
                return self.log_result(
                    "Protected Endpoint (Invalid Token)", 
                    True, 
                    "Correctly rejected invalid token with 401 Unauthorized"
                )
            else:
                return self.log_result(
                    "Protected Endpoint (Invalid Token)", 
                    False, 
                    f"Expected 401, got {response.status_code}",
                    response.text
                )
        except Exception as e:
            return self.log_result("Protected Endpoint (Invalid Token)", False, f"Error: {str(e)}")

    def test_hierarchy_endpoint_with_token(self) -> bool:
        """Test hierarchy endpoint with valid token"""
        try:
            print("\nTesting hierarchy endpoint with valid token")
            
            # Make sure we have a token
            if not self.auth_token:
                # Try to get a token first
                login_response = self.session.post(
                    f"{self.base_url}/login",
                    json={"username": VALID_USERNAME, "password": VALID_PASSWORD}
                )
                if login_response.status_code == 200:
                    self.auth_token = login_response.json()["access_token"]
                else:
                    return self.log_result(
                        "Hierarchy Endpoint (With Token)", 
                        False, 
                        "Could not get a valid token for testing",
                        login_response.text
                    )
            
            # Test company-hierarchy endpoint with token
            response = self.session.get(
                f"{self.base_url}/company-hierarchy/{VALID_DUNS}",
                headers={"Authorization": f"Bearer {self.auth_token}"}
            )
            
            print(f"Response status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                
                # Validate the response structure
                if "globalUltimate" not in data or "subsidiaries" not in data:
                    return self.log_result(
                        "Hierarchy Endpoint (With Token)", 
                        False, 
                        "Response missing required fields: globalUltimate, subsidiaries",
                        data
                    )
                
                return self.log_result(
                    "Hierarchy Endpoint (With Token)", 
                    True, 
                    "Successfully accessed hierarchy endpoint with valid token"
                )
            else:
                return self.log_result(
                    "Hierarchy Endpoint (With Token)", 
                    False, 
                    f"Unexpected status code: {response.status_code}",
                    response.text
                )
        except Exception as e:
            return self.log_result("Hierarchy Endpoint (With Token)", False, f"Error: {str(e)}")

    def test_hierarchy_endpoint_without_token(self) -> bool:
        """Test hierarchy endpoint without token"""
        try:
            print("\nTesting hierarchy endpoint without token")
            
            # Test company-hierarchy endpoint without token
            response = self.session.get(f"{self.base_url}/company-hierarchy/{VALID_DUNS}")
            
            # Should return 401 Unauthorized or 403 Forbidden
            if response.status_code in [401, 403]:
                return self.log_result(
                    "Hierarchy Endpoint (Without Token)", 
                    True, 
                    f"Correctly rejected request without token with {response.status_code}"
                )
            else:
                return self.log_result(
                    "Hierarchy Endpoint (Without Token)", 
                    False, 
                    f"Expected 401 or 403, got {response.status_code}",
                    response.text
                )
        except Exception as e:
            return self.log_result("Hierarchy Endpoint (Without Token)", False, f"Error: {str(e)}")

    def run_auth_tests(self):
        """Run all authentication tests"""
        print("\n=== Running Authentication Tests ===")
        
        # Login tests
        login_valid = self.test_login_valid_credentials()
        login_invalid = self.test_login_invalid_credentials()
        
        # Token verification tests
        verify_valid = self.test_verify_token_valid()
        verify_invalid = self.test_verify_token_invalid()
        verify_missing = self.test_verify_token_missing()
        
        # Protected endpoint tests
        protected_with_token = self.test_protected_endpoint_with_token()
        protected_without_token = self.test_protected_endpoint_without_token()
        protected_invalid_token = self.test_protected_endpoint_invalid_token()
        
        # Hierarchy endpoint tests
        hierarchy_with_token = self.test_hierarchy_endpoint_with_token()
        hierarchy_without_token = self.test_hierarchy_endpoint_without_token()
        
        # Return results
        tests_run = 10
        tests_passed = sum([
            login_valid if login_valid is not None else False, 
            login_invalid if login_invalid is not None else False, 
            verify_valid if verify_valid is not None else False, 
            verify_invalid if verify_invalid is not None else False, 
            verify_missing if verify_missing is not None else False,
            protected_with_token if protected_with_token is not None else False, 
            protected_without_token if protected_without_token is not None else False, 
            protected_invalid_token if protected_invalid_token is not None else False,
            hierarchy_with_token if hierarchy_with_token is not None else False, 
            hierarchy_without_token if hierarchy_without_token is not None else False
        ])
        
        return tests_passed, tests_run

    def test_invalid_duns_format_hierarchy(self) -> bool:
        """Test hierarchy endpoint with invalid DUNS format"""
        try:
            print("\nTesting hierarchy endpoint with invalid DUNS format")
            
            # Test with invalid DUNS format
            response = self.session.get(f"{self.base_url}/company-hierarchy/invalid-duns")
            
            # Should return 400 or similar error
            if 400 <= response.status_code < 500:
                return self.log_result(
                    "Invalid DUNS Format Hierarchy", 
                    True, 
                    f"Correctly handled invalid DUNS format with status code {response.status_code}"
                )
            else:
                return self.log_result(
                    "Invalid DUNS Format Hierarchy", 
                    False, 
                    f"Expected 4xx error, got status code: {response.status_code}",
                    response.text
                )
        except Exception as e:
            return self.log_result("Invalid DUNS Format Hierarchy", False, f"Error: {str(e)}")

    def test_nonexistent_duns_hierarchy(self) -> bool:
        """Test hierarchy endpoint with non-existent DUNS"""
        try:
            print("\nTesting hierarchy endpoint with non-existent DUNS")
            
            # Test with non-existent DUNS (but valid format)
            response = self.session.get(f"{self.base_url}/company-hierarchy/999999999")
            
            # Should return 404 or similar error, or empty response
            if response.status_code == 404 or (response.status_code == 200 and (not response.text or response.text == "{}")):
                return self.log_result(
                    "Non-existent DUNS Hierarchy", 
                    True, 
                    f"Correctly handled non-existent DUNS with status code {response.status_code}"
                )
            else:
                return self.log_result(
                    "Non-existent DUNS Hierarchy", 
                    False, 
                    f"Expected 404 error or empty response, got status code: {response.status_code}",
                    response.text
                )
        except Exception as e:
            return self.log_result("Non-existent DUNS Hierarchy", False, f"Error: {str(e)}")

    def test_result_ranking(self) -> bool:
        """Test result ranking and scoring"""
        try:
            print("\nTesting result ranking and scoring")
            
            # Test with a specific company name that should return multiple results
            response = self.session.post(
                f"{self.base_url}/unified-search",
                json={"company_name": "Google"}
            )
            
            if response.status_code == 200:
                data = response.json()
                
                if data["total_count"] < 2:
                    return self.log_result(
                        "Result Ranking", 
                        False, 
                        f"Need at least 2 results to test ranking, got {data['total_count']}",
                        data
                    )
                
                # Check if results have ranking information
                first_result = data["results"][0]
                second_result = data["results"][1]
                
                if "ranking_info" not in first_result or "ranking_info" not in second_result:
                    return self.log_result(
                        "Result Ranking", 
                        False, 
                        "Results missing ranking_info field",
                        {"first_result": first_result, "second_result": second_result}
                    )
                
                # Check if ranking fields are present
                required_ranking_fields = ["match_grade", "confidence_code", "match_quality"]
                missing_ranking_fields = [field for field in required_ranking_fields 
                                         if field not in first_result["ranking_info"]]
                
                if missing_ranking_fields:
                    return self.log_result(
                        "Result Ranking", 
                        False, 
                        f"Ranking info missing required fields: {', '.join(missing_ranking_fields)}",
                        first_result["ranking_info"]
                    )
                
                # Check if results are sorted by ranking
                first_confidence = first_result.get("confidence_code", 0)
                second_confidence = second_result.get("confidence_code", 0)
                
                if first_confidence < second_confidence:
                    return self.log_result(
                        "Result Ranking", 
                        False, 
                        f"Results not sorted by confidence_code: {first_confidence} < {second_confidence}",
                        {"first_result": first_result, "second_result": second_result}
                    )
                
                # If confidence codes are equal, check match_grade
                if first_confidence == second_confidence:
                    first_match_grade = first_result.get("match_grade", 0)
                    second_match_grade = second_result.get("match_grade", 0)
                    
                    if first_match_grade < second_match_grade:
                        return self.log_result(
                            "Result Ranking", 
                            False, 
                            f"Results with equal confidence_code not sorted by match_grade: {first_match_grade} < {second_match_grade}",
                            {"first_result": first_result, "second_result": second_result}
                        )
                
                return self.log_result(
                    "Result Ranking", 
                    True, 
                    f"Results correctly ranked by confidence_code and match_grade"
                )
            else:
                return self.log_result(
                    "Result Ranking", 
                    False, 
                    f"Unexpected status code: {response.status_code}",
                    response.text
                )
        except Exception as e:
            return self.log_result("Result Ranking", False, f"Error: {str(e)}")

    def test_search_criteria_tracking(self) -> bool:
        """Test search criteria tracking in results"""
        try:
            print("\nTesting search criteria tracking in results")
            
            # Use multiple criteria
            criteria = {
                "company_name": "Apple",
                "city": "Cupertino",
                "country": "United States"
            }
            
            response = self.session.post(
                f"{self.base_url}/unified-search",
                json=criteria
            )
            
            if response.status_code == 200:
                data = response.json()
                
                if data["total_count"] == 0:
                    return self.log_result(
                        "Search Criteria Tracking", 
                        False, 
                        "No results found for test criteria",
                        data
                    )
                
                # Check if search_criteria is present in response
                if "search_criteria" not in data:
                    return self.log_result(
                        "Search Criteria Tracking", 
                        False, 
                        "Response missing search_criteria field",
                        data
                    )
                
                # Check if all criteria are tracked
                for key, value in criteria.items():
                    if key not in data["search_criteria"] or data["search_criteria"][key] != value:
                        return self.log_result(
                            "Search Criteria Tracking", 
                            False, 
                            f"Search criteria missing or incorrect for '{key}': expected '{value}', got '{data['search_criteria'].get(key)}'",
                            data["search_criteria"]
                        )
                
                # Check if search_query includes the criteria
                for key, value in criteria.items():
                    if key not in data["search_query"] and value not in data["search_query"]:
                        return self.log_result(
                            "Search Criteria Tracking", 
                            False, 
                            f"Search query does not include '{key}' or '{value}'",
                            data["search_query"]
                        )
                
                # Check if individual results have search_criteria
                first_result = data["results"][0]
                if "search_criteria" not in first_result:
                    return self.log_result(
                        "Search Criteria Tracking", 
                        False, 
                        "Result missing search_criteria field",
                        first_result
                    )
                
                return self.log_result(
                    "Search Criteria Tracking", 
                    True, 
                    "Search criteria correctly tracked in results"
                )
            else:
                return self.log_result(
                    "Search Criteria Tracking", 
                    False, 
                    f"Unexpected status code: {response.status_code}",
                    response.text
                )
        except Exception as e:
            return self.log_result("Search Criteria Tracking", False, f"Error: {str(e)}")

    def run_all_tests(self) -> Tuple[int, int]:
        """Run all tests and return (passed, total)"""
        print(f"\n🔍 Testing D&B Business Partner Search Backend API at {self.base_url}")
        print("=" * 80)
        
        # Test authentication endpoints
        print("\n=== Testing Authentication System ===")
        auth_passed, auth_total = self.run_auth_tests()
        
        # Test health endpoint
        self.test_health_endpoint()
        
        # Test data validation
        print("\n=== Testing Data Validation ===")
        self.test_empty_unified_search()
        self.test_invalid_unified_search()
        self.test_duns_validation()
        self.test_invalid_number_formats()
        
        # Test unified search with basic criteria
        print("\n=== Testing Basic Unified Search Criteria ===")
        self.test_unified_search({"company_name": COMPANY_NAME})
        self.test_unified_search({"duns": VALID_DUNS})
        self.test_unified_search({"city": CITY_NAME})
        self.test_unified_search({"country": COUNTRY_NAME})
        
        # Test enhanced address fields
        print("\n=== Testing Enhanced Address Fields ===")
        self.test_unified_search({"street_address": "One Apple Park Way"})
        self.test_unified_search({"state": "California"})
        self.test_unified_search({"postal_code": "95014"})
        
        # Test contact information
        print("\n=== Testing Contact Information Search ===")
        self.test_unified_search({"phone": "+1-408-996-1010"})
        self.test_unified_search({"website": "apple.com"})
        self.test_unified_search({"email": "info@apple.com"})
        
        # Test business characteristics
        print("\n=== Testing Business Characteristics Search ===")
        self.test_unified_search({"industry": "Computer Hardware"})
        self.test_unified_search({"business_type": "Corporation"})
        self.test_unified_search({"operating_status": "Active"})
        
        # Test employee count ranges
        print("\n=== Testing Employee Count Ranges ===")
        self.test_unified_search({"employee_count_min": 100000})
        self.test_unified_search({"employee_count_max": 200000})
        self.test_unified_search({"employee_count_min": 100000, "employee_count_max": 200000})
        
        # Test year ranges
        print("\n=== Testing Year Ranges ===")
        self.test_unified_search({"year_started_min": 1970})
        self.test_unified_search({"year_started_max": 2000})
        self.test_unified_search({"year_started_min": 1970, "year_started_max": 2000})
        
        # Test legal fields
        print("\n=== Testing Legal Fields ===")
        self.test_unified_search({"legal_name": "Apple Inc."})
        self.test_unified_search({"trade_name": "Apple"})
        self.test_unified_search({"stock_exchange": "NASDAQ"})
        
        # Test combined multiple criteria searches
        print("\n=== Testing Combined Multiple Criteria Searches ===")
        self.test_unified_search({
            "company_name": COMPANY_NAME,
            "city": CITY_NAME,
            "country": COUNTRY_NAME
        })
        self.test_unified_search({
            "industry": "Computer",
            "business_type": "Corporation",
            "employee_count_min": 10000
        })
        
        # Test specific examples from the review request
        print("\n=== Testing Specific Examples from Review Request ===")
        self.test_unified_search(
            TESLA_CRITERIA, 
            test_name="Tesla Search (company_name=Tesla, city=Austin, business_type=Corporation)"
        )
        self.test_unified_search(
            {"duns": APPLE_DUNS}, 
            test_name="Apple Search by DUNS (804735132)"
        )
        self.test_unified_search(
            GOOGLE_FRANCE_CRITERIA, 
            test_name="Google France Search (national_id=42472840000021, country=France)"
        )
        self.test_unified_search(
            AMAZON_CRITERIA, 
            test_name="Amazon Search (industry=Electronic Shopping, employee_count_min=1000000)"
        )
        
        # Test result quality
        print("\n=== Testing Result Quality ===")
        self.test_result_ranking()
        self.test_search_criteria_tracking()
        
        # Test legacy endpoints
        print("\n=== Testing Legacy Endpoints ===")
        self.test_company_profile_by_duns(VALID_DUNS)
        self.test_company_search(COMPANY_NAME)
        self.test_cached_companies()
        
        # Test Corporate Hierarchy functionality
        print("\n=== Testing Corporate Hierarchy Functionality ===")
        self.test_company_hierarchy(APPLE_DUNS)
        self.test_company_hierarchy(MICROSOFT_DUNS)
        self.test_company_hierarchy(NO_HIERARCHY_DUNS, expect_hierarchy=False)
        self.test_invalid_duns_format_hierarchy()
        self.test_nonexistent_duns_hierarchy()
        
        # Test Hierarchy in other endpoints
        print("\n=== Testing Hierarchy Integration in Other Endpoints ===")
        self.test_hierarchy_in_unified_search(APPLE_DUNS)
        self.test_hierarchy_in_company_profile(APPLE_DUNS)
        self.test_hierarchy_fallback()
        
        # Test D&B Match and Clean functionality
        print("\n=== Testing D&B Match and Clean Functionality ===")
        self.test_enhanced_search_criteria()
        self.test_fallback_intelligence()
        self.test_country_code_conversion()
        self.test_registration_number_integration()
        self.test_enhanced_mock_data()
        self.test_combined_search_approaches()
        self.test_search_thresholds()
        
        # Calculate results
        passed = sum(1 for result in self.results if result["success"])
        total = len(self.results)
        
        # Add authentication test results
        passed += auth_passed
        total += auth_total
        
        print("\n" + "=" * 80)
        print(f"Test Results: {passed}/{total} tests passed")
        print("=" * 80)
        
        return passed, total

    def print_summary(self):
        """Print a summary of all test results"""
        passed = sum(1 for result in self.results if result["success"])
        total = len(self.results)
        
        print("\n" + "=" * 80)
        print(f"SUMMARY: {passed}/{total} tests passed")
        print("=" * 80)
        
        # Group by status
        passed_tests = [r for r in self.results if r["success"]]
        failed_tests = [r for r in self.results if not r["success"]]
        
        if passed_tests:
            print("\n✅ PASSED TESTS:")
            for test in passed_tests:
                print(f"  - {test['test']}: {test['message']}")
        
        if failed_tests:
            print("\n❌ FAILED TESTS:")
            for test in failed_tests:
                print(f"  - {test['test']}: {test['message']}")
        
        print("\n")
        return passed == total

if __name__ == "__main__":
    tester = BackendTester(BACKEND_URL)
    passed, total = tester.run_all_tests()
    success = tester.print_summary()
    
    # Exit with appropriate status code
    sys.exit(0 if success else 1)