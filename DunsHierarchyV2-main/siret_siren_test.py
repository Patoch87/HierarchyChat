#!/usr/bin/env python3
"""
Test spécifique pour la correction de la recherche par identifiant local SIRET/SIREN français
"""
import requests
import json
import sys
from typing import Dict, Any, List

# Get the backend URL from the frontend .env file
with open('/app/frontend/.env', 'r') as f:
    for line in f:
        if line.startswith('REACT_APP_BACKEND_URL='):
            BACKEND_URL = line.strip().split('=')[1].strip('"\'') + '/api'
            break

print(f"Using backend URL: {BACKEND_URL}")

# Authentication credentials
VALID_USERNAME = "admin"
VALID_PASSWORD = "D&B2025Secure!"

# Test data based on the review request
TEST_CASES = [
    {
        "name": "SIRET IONOS SARL Sarreguemines",
        "local_identifier": "52198765400015",
        "expected_duns": "004438398",
        "expected_company": "IONOS SARL",
        "expected_city": "Sarreguemines"
    },
    {
        "name": "SIREN IONOS SARL",
        "local_identifier": "521987654", 
        "expected_duns": None,  # Will check for IONOS SARL company name
        "expected_company": "IONOS SARL",
        "expected_city": None  # Could be either Sarreguemines or Puteaux
    },
    {
        "name": "SIRET IONOS SARL Puteaux",
        "local_identifier": "41234567800018",
        "expected_duns": "111222333",
        "expected_company": "IONOS SARL",
        "expected_city": "Puteaux"
    },
    {
        "name": "Google France SIRET",
        "local_identifier": "42472840000021",
        "expected_duns": None,  # Will check for Google France
        "expected_company": "Google France",
        "expected_city": None
    }
]

class SiretSirenTester:
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.session = requests.Session()
        self.results = []
        self.auth_token = None
        
        # Authenticate immediately
        if not self.authenticate():
            print("❌ Authentication failed - cannot proceed with tests")
            sys.exit(1)

    def authenticate(self) -> bool:
        """Authenticate and get JWT token"""
        try:
            print("\n🔐 Authenticating with the backend...")
            response = self.session.post(
                f"{self.base_url}/login",
                json={"username": VALID_USERNAME, "password": VALID_PASSWORD}
            )
            
            if response.status_code == 200:
                data = response.json()
                self.auth_token = data["access_token"]
                self.session.headers.update({"Authorization": f"Bearer {self.auth_token}"})
                print("  ✅ Authentication successful")
                return True
            else:
                print(f"  ❌ Authentication failed: {response.status_code} - {response.text}")
                return False
        except Exception as e:
            print(f"  ❌ Authentication error: {str(e)}")
            return False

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
            print(f"  Response: {json.dumps(response_data, indent=2)[:500]}...")

    def test_local_identifier_search(self, test_case: Dict[str, Any]) -> bool:
        """Test search by local identifier (SIRET/SIREN)"""
        try:
            print(f"\n🔍 Testing {test_case['name']} with local_identifier: {test_case['local_identifier']}")
            
            # Make the search request
            response = self.session.post(
                f"{self.base_url}/unified-search",
                json={"local_identifier": test_case["local_identifier"]}
            )
            
            print(f"Response status: {response.status_code}")
            
            if response.status_code != 200:
                return self.log_result(
                    test_case["name"],
                    False,
                    f"API returned status {response.status_code}: {response.text[:200]}",
                    response.text
                )
            
            data = response.json()
            
            # Validate response structure
            if "results" not in data:
                return self.log_result(
                    test_case["name"],
                    False,
                    "Response missing required field: results",
                    data
                )
            
            # Check if we got results
            if len(data["results"]) == 0:
                return self.log_result(
                    test_case["name"],
                    False,
                    f"No results found for local_identifier: {test_case['local_identifier']}",
                    data
                )
            
            # Get the first result
            first_result = data["results"][0]
            
            # Validate search strategy
            search_strategy = first_result.get("search_strategy")
            if search_strategy != "Local Identifier Match":
                return self.log_result(
                    test_case["name"],
                    False,
                    f"Expected search_strategy 'Local Identifier Match', got '{search_strategy}'",
                    first_result
                )
            
            # Validate confidence code
            confidence_code = first_result.get("confidence_code")
            if confidence_code != 9:
                return self.log_result(
                    test_case["name"],
                    False,
                    f"Expected confidence_code 9, got {confidence_code}",
                    first_result
                )
            
            # Validate company name
            company_name = first_result.get("company_name", "")
            expected_company = test_case["expected_company"]
            if expected_company.lower() not in company_name.lower():
                return self.log_result(
                    test_case["name"],
                    False,
                    f"Expected company name to contain '{expected_company}', got '{company_name}'",
                    first_result
                )
            
            # Validate DUNS if specified
            if test_case["expected_duns"]:
                duns = first_result.get("duns")
                if duns != test_case["expected_duns"]:
                    return self.log_result(
                        test_case["name"],
                        False,
                        f"Expected DUNS '{test_case['expected_duns']}', got '{duns}'",
                        first_result
                    )
            
            # Validate city if specified
            if test_case["expected_city"]:
                address = first_result.get("address", {})
                city = address.get("city", "")
                expected_city = test_case["expected_city"]
                if expected_city.lower() not in city.lower():
                    return self.log_result(
                        test_case["name"],
                        False,
                        f"Expected city to contain '{expected_city}', got '{city}'",
                        first_result
                    )
            
            # Print success details
            print(f"  ✅ Found: {company_name}")
            print(f"  ✅ DUNS: {first_result.get('duns')}")
            print(f"  ✅ Search Strategy: {search_strategy}")
            print(f"  ✅ Confidence Code: {confidence_code}")
            if first_result.get("address"):
                address = first_result["address"]
                print(f"  ✅ Location: {address.get('city', '')}, {address.get('country', '')}")
            
            return self.log_result(
                test_case["name"],
                True,
                f"Successfully found {company_name} with correct search strategy and confidence"
            )
            
        except Exception as e:
            return self.log_result(
                test_case["name"],
                False,
                f"Error during test: {str(e)}"
            )

    def test_backend_mock_data_structure(self) -> bool:
        """Test that backend mock data includes local_identifier filtering"""
        try:
            print("\n🔍 Testing backend mock data structure for local_identifier support")
            
            # Test with a known SIRET that should exist in mock data
            response = self.session.post(
                f"{self.base_url}/unified-search",
                json={"local_identifier": "52198765400015"}
            )
            
            if response.status_code != 200:
                return self.log_result(
                    "Backend Mock Data Structure",
                    False,
                    f"API returned status {response.status_code}: {response.text[:200]}",
                    response.text
                )
            
            data = response.json()
            
            if len(data["results"]) == 0:
                return self.log_result(
                    "Backend Mock Data Structure",
                    False,
                    "Mock data does not contain expected SIRET 52198765400015",
                    data
                )
            
            # Check that the search criteria was properly recorded
            search_criteria = data.get("search_criteria", {})
            if search_criteria.get("local_identifier") != "52198765400015":
                return self.log_result(
                    "Backend Mock Data Structure",
                    False,
                    f"Search criteria not properly recorded: {search_criteria}",
                    data
                )
            
            return self.log_result(
                "Backend Mock Data Structure",
                True,
                "Backend properly handles local_identifier filtering in mock data"
            )
            
        except Exception as e:
            return self.log_result(
                "Backend Mock Data Structure",
                False,
                f"Error during test: {str(e)}"
            )

    def run_all_tests(self):
        """Run all SIRET/SIREN tests"""
        print("=" * 80)
        print("🧪 SIRET/SIREN LOCAL IDENTIFIER SEARCH TESTS")
        print("=" * 80)
        
        # Test backend structure first
        self.test_backend_mock_data_structure()
        
        # Test each specific case
        for test_case in TEST_CASES:
            self.test_local_identifier_search(test_case)
        
        # Print summary
        print("\n" + "=" * 80)
        print("📊 TEST SUMMARY")
        print("=" * 80)
        
        passed = sum(1 for r in self.results if r["success"])
        total = len(self.results)
        
        print(f"Total tests: {total}")
        print(f"Passed: {passed}")
        print(f"Failed: {total - passed}")
        
        if passed == total:
            print("\n🎉 ALL TESTS PASSED! SIRET/SIREN search functionality is working correctly.")
        else:
            print(f"\n⚠️  {total - passed} test(s) failed. See details above.")
            
        # Print failed tests details
        failed_tests = [r for r in self.results if not r["success"]]
        if failed_tests:
            print("\n❌ FAILED TESTS:")
            for test in failed_tests:
                print(f"  - {test['test']}: {test['message']}")
        
        return passed == total

if __name__ == "__main__":
    tester = SiretSirenTester(BACKEND_URL)
    success = tester.run_all_tests()
    sys.exit(0 if success else 1)