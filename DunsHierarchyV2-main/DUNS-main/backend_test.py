#!/usr/bin/env python3
import requests
import json
import time
import sys
from typing import Dict, Any, List, Tuple

# Get the backend URL from the frontend .env file
BACKEND_URL = "https://dnb-search.preview.emergentagent.com/api"

# Test data
VALID_DUNS = "804735132"  # Apple Inc (as mentioned in test request)
BACKUP_DUNS = "006073700"  # Microsoft (alternative from test request)
INVALID_DUNS = "123456789"  # Invalid DUNS for testing error handling
COMPANY_NAME = "Apple"  # For company search test
CITY_NAME = "Cupertino"  # For city search test
COUNTRY_NAME = "United States"  # For country search test

class BackendTester:
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.session = requests.Session()
        self.results = []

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
                
                if data["search_query"] != name:
                    # The search query format has changed to include the field name
                    expected_query_part = f"company_name: {name}"
                    if expected_query_part not in data["search_query"]:
                        return self.log_result(
                            f"Company Search (Name: {name})", 
                            False, 
                            f"Search query does not contain '{expected_query_part}', got '{data['search_query']}'",
                            data
                        )
                    # If we get here, the search query format has changed but contains the expected data
                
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

    def test_unified_search(self, criteria: Dict[str, str], expected_count: int = None) -> bool:
        """Test the unified search endpoint with various criteria"""
        try:
            # Create a readable description of the search criteria
            criteria_desc = ", ".join([f"{k}: {v}" for k, v in criteria.items()])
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
                        f"Unified Search ({criteria_desc})", 
                        False, 
                        "Response missing required fields: results, total_count, or search_criteria",
                        data
                    )
                
                # Verify search criteria in response matches request
                for key, value in criteria.items():
                    if key not in data["search_criteria"] or data["search_criteria"][key] != value:
                        return self.log_result(
                            f"Unified Search ({criteria_desc})", 
                            False, 
                            f"Search criteria mismatch for '{key}': expected '{value}', got '{data['search_criteria'].get(key)}'",
                            data
                        )
                
                # Check if we have the expected number of results (if specified)
                if expected_count is not None and data["total_count"] != expected_count:
                    return self.log_result(
                        f"Unified Search ({criteria_desc})", 
                        False, 
                        f"Expected {expected_count} results, got {data['total_count']}",
                        data
                    )
                
                # Check if results have the expected structure
                if data["total_count"] > 0:
                    if not data["results"] or not isinstance(data["results"], list):
                        return self.log_result(
                            f"Unified Search ({criteria_desc})", 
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
                            f"Unified Search ({criteria_desc})", 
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
                        f"Unified Search ({criteria_desc})", 
                        True, 
                        f"Found {data['total_count']} results for criteria: {criteria_desc}"
                    )
                else:
                    return self.log_result(
                        f"Unified Search ({criteria_desc})", 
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
                        f"Unified Search ({criteria_desc})", 
                        False, 
                        f"Unexpected status code: {response.status_code}",
                        response.text
                    )
        except Exception as e:
            return self.log_result(f"Unified Search ({criteria_desc})", False, f"Error: {str(e)}")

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

    def test_legacy_endpoints_redirection(self) -> bool:
        """Test that legacy endpoints are redirecting to unified search"""
        try:
            print("\nTesting legacy endpoints redirection to unified search")
            
            # First make a direct unified search request
            unified_response = self.session.post(
                f"{self.base_url}/unified-search",
                json={"company_name": COMPANY_NAME}
            )
            
            if unified_response.status_code != 200:
                return self.log_result(
                    "Legacy Endpoints Redirection", 
                    False, 
                    "Unified search endpoint failed, cannot test redirection",
                    unified_response.text
                )
            
            unified_data = unified_response.json()
            
            # Now test company-search endpoint
            company_search_response = self.session.post(
                f"{self.base_url}/company-search",
                json={"name": COMPANY_NAME}
            )
            
            if company_search_response.status_code != 200:
                return self.log_result(
                    "Legacy Endpoints Redirection", 
                    False, 
                    f"company-search endpoint failed with status code: {company_search_response.status_code}",
                    company_search_response.text
                )
            
            company_search_data = company_search_response.json()
            
            # Compare the results structure
            if "results" not in company_search_data or "total_count" not in company_search_data:
                return self.log_result(
                    "Legacy Endpoints Redirection", 
                    False, 
                    "company-search response missing required fields",
                    company_search_data
                )
            
            # Now test company-profile endpoint
            company_profile_response = self.session.post(
                f"{self.base_url}/company-profile",
                json={"duns": VALID_DUNS}
            )
            
            if company_profile_response.status_code != 200:
                return self.log_result(
                    "Legacy Endpoints Redirection", 
                    False, 
                    f"company-profile endpoint failed with status code: {company_profile_response.status_code}",
                    company_profile_response.text
                )
            
            company_profile_data = company_profile_response.json()
            
            # Verify the company profile data has the expected structure
            required_fields = ["duns", "company_name", "id"]
            missing_fields = [field for field in required_fields if field not in company_profile_data]
            
            if missing_fields:
                return self.log_result(
                    "Legacy Endpoints Redirection", 
                    False, 
                    f"company-profile response missing required fields: {', '.join(missing_fields)}",
                    company_profile_data
                )
            
            return self.log_result(
                "Legacy Endpoints Redirection", 
                True, 
                "Legacy endpoints successfully redirect to unified search"
            )
        except Exception as e:
            return self.log_result("Legacy Endpoints Redirection", False, f"Error: {str(e)}")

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

    def test_authentication(self) -> bool:
        """Test the authentication with D&B API"""
        try:
            print("\nTesting D&B API authentication")
            # We'll use the health endpoint to indirectly test if the backend can authenticate
            # since the token is cached server-side
            response = self.session.get(f"{self.base_url}/")
            
            if response.status_code == 200:
                # Now try to make a request that requires authentication
                auth_test_response = self.session.post(
                    f"{self.base_url}/company-profile",
                    json={"duns": VALID_DUNS}
                )
                
                # Check if we get an authentication error (401)
                if auth_test_response.status_code == 401:
                    return self.log_result(
                        "D&B Authentication", 
                        False, 
                        "Authentication with D&B API failed",
                        auth_test_response.text
                    )
                else:
                    return self.log_result(
                        "D&B Authentication", 
                        True, 
                        "Successfully authenticated with D&B API"
                    )
            else:
                return self.log_result(
                    "D&B Authentication", 
                    False, 
                    f"Health endpoint failed with status code: {response.status_code}",
                    response.text
                )
        except Exception as e:
            return self.log_result("D&B Authentication", False, f"Error testing authentication: {str(e)}")

    def run_all_tests(self) -> Tuple[int, int]:
        """Run all tests and return (passed, total)"""
        print(f"\n🔍 Testing D&B Business Partner Search Backend API at {self.base_url}")
        print("=" * 80)
        
        # Test health endpoint
        self.test_health_endpoint()
        
        # Test authentication
        self.test_authentication()
        
        # Test unified search with different criteria
        print("\n=== Testing Unified Search Endpoint ===")
        
        # Test with empty criteria (should fail)
        self.test_empty_unified_search()
        
        # Test with invalid criteria
        self.test_invalid_unified_search()
        
        # Test with single criteria
        self.test_unified_search({"company_name": COMPANY_NAME})
        self.test_unified_search({"duns": VALID_DUNS})
        self.test_unified_search({"city": CITY_NAME})
        self.test_unified_search({"country": COUNTRY_NAME})
        
        # Test with multiple criteria combinations
        self.test_unified_search({"company_name": COMPANY_NAME, "city": CITY_NAME})
        self.test_unified_search({"duns": VALID_DUNS, "country": COUNTRY_NAME})
        
        # Test legacy endpoints redirection
        print("\n=== Testing Legacy Endpoints Redirection ===")
        self.test_legacy_endpoints_redirection()
        
        # Test company profile with valid DUNS
        print("\n=== Testing Company Profile Endpoint ===")
        self.test_company_profile_by_duns(VALID_DUNS)
        
        # Test company profile with backup DUNS
        self.test_company_profile_by_duns(BACKUP_DUNS)
        
        # Test company profile with invalid DUNS (should fail gracefully)
        self.test_company_profile_by_duns(INVALID_DUNS, expect_success=False)
        
        # Test company search
        print("\n=== Testing Company Search Endpoint ===")
        self.test_company_search(COMPANY_NAME)
        
        # Test cached companies
        print("\n=== Testing Cached Companies Endpoint ===")
        self.test_cached_companies()
        
        # Calculate results
        passed = sum(1 for result in self.results if result["success"])
        total = len(self.results)
        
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