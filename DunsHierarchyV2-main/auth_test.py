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

# Authentication test data
VALID_USERNAME = "admin"
VALID_PASSWORD = "D&B2025Secure!"
INVALID_USERNAME = "wronguser"
INVALID_PASSWORD = "wrongpassword"

# Test data for protected endpoints
VALID_DUNS = "804735132"  # Apple Inc
COMPANY_NAME = "Apple"  # For company search test

class AuthTester:
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.session = requests.Session()
        self.results = []
        self.auth_token = None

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
                
                # Check if we have hierarchy data
                if "hierarchy" in data:
                    hierarchy = data["hierarchy"]
                    if "globalUltimate" in hierarchy and "subsidiaries" in hierarchy:
                        return self.log_result(
                            "Hierarchy Endpoint (With Token)", 
                            True, 
                            "Successfully accessed hierarchy endpoint with valid token"
                        )
                
                # Alternative structure directly in the response
                if "globalUltimate" in data and "subsidiaries" in data:
                    return self.log_result(
                        "Hierarchy Endpoint (With Token)", 
                        True, 
                        "Successfully accessed hierarchy endpoint with valid token"
                    )
                
                return self.log_result(
                    "Hierarchy Endpoint (With Token)", 
                    False, 
                    "Response missing required hierarchy fields",
                    data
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
        
        # Print summary
        self.print_summary()
        
        # Return results
        tests_run = 10
        tests_passed = sum([
            login_valid, login_invalid, 
            verify_valid, verify_invalid, verify_missing,
            protected_with_token, protected_without_token, protected_invalid_token,
            hierarchy_with_token, hierarchy_without_token
        ])
        
        return tests_passed, tests_run

    def print_summary(self):
        """Print a summary of all test results"""
        print("\n=== Test Summary ===")
        
        total_tests = len(self.results)
        passed_tests = sum(1 for result in self.results if result["success"])
        failed_tests = total_tests - passed_tests
        
        print(f"Total tests: {total_tests}")
        print(f"Passed: {passed_tests}")
        print(f"Failed: {failed_tests}")
        
        if failed_tests > 0:
            print("\nFailed tests:")
            for result in self.results:
                if not result["success"]:
                    print(f"  ❌ {result['test']}: {result['message']}")

if __name__ == "__main__":
    tester = AuthTester(BACKEND_URL)
    tester.run_auth_tests()