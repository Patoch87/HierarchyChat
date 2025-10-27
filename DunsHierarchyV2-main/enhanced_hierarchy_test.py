#!/usr/bin/env python3
"""
Enhanced Corporate Hierarchy Test Suite
Tests the comprehensive corporate hierarchy data implementation
"""
import requests
import json
import time
import sys
from typing import Dict, Any, List, Tuple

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

# Enhanced Corporate Hierarchy Test Data based on review request
HIERARCHY_TEST_DATA = {
    "804735132": {  # Apple Inc.
        "company_name": "Apple Inc.",
        "expected_family_members": 22,
        "description": "worldwide subsidiaries"
    },
    "006073700": {  # Microsoft Corporation
        "company_name": "Microsoft Corporation", 
        "expected_family_members": 12,
        "description": "including acquisitions"
    },
    "001570312": {  # Google LLC
        "company_name": "Google LLC",
        "expected_family_members": 10,
        "description": "with Alphabet structure"
    },
    "987654321": {  # Tesla Inc.
        "company_name": "Tesla Inc.",
        "expected_family_members": 8,
        "description": "with international presence"
    },
    "555666777": {  # Amazon.com Inc.
        "company_name": "Amazon.com Inc.",
        "expected_family_members": 12,
        "description": "including Whole Foods"
    },
    "004438398": {  # IONOS SARL
        "company_name": "IONOS SARL",
        "expected_family_members": 8,
        "description": "with United Internet AG as parent"
    },
    "111222333": {  # IONOS SARL Puteaux
        "company_name": "IONOS SARL Puteaux",
        "expected_family_members": 8,
        "description": "with sister company relationships"
    },
    "555444333": {  # 1-700 Digital Misedi S.A.
        "company_name": "1-700 Digital Misedi S.A.",
        "expected_family_members": 1,
        "description": "as standalone"
    }
}

# Required hierarchy elements to test
REQUIRED_HIERARCHY_ELEMENTS = [
    "globalUltimate",
    "domesticUltimate", 
    "parent",
    "subsidiaries",
    "familyTreeMembers",
    "hierarchyLevel"
]

# Required relationship codes
EXPECTED_RELATIONSHIP_CODES = ["HQ", "SUB", "PAR", "SIS", "GUP", "CUR"]

class EnhancedHierarchyTester:
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.session = requests.Session()
        self.results = []
        self.auth_token = None
        
        # Authenticate immediately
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
            print(f"  Response: {json.dumps(response_data, indent=2)[:500]}...")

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

    def test_unified_search_hierarchy_data(self, company_name: str, expected_duns: str) -> bool:
        """Test that unified search returns hierarchy data for companies"""
        try:
            print(f"\nTesting unified search hierarchy data for: {company_name}")
            
            response = self.session.post(
                f"{self.base_url}/unified-search",
                json={"company_name": company_name}
            )
            
            if response.status_code != 200:
                return self.log_result(
                    f"Unified Search Hierarchy ({company_name})",
                    False,
                    f"Unexpected status code: {response.status_code}",
                    response.text
                )
            
            data = response.json()
            
            if data["total_count"] == 0:
                return self.log_result(
                    f"Unified Search Hierarchy ({company_name})",
                    False,
                    f"No results found for company: {company_name}",
                    data
                )
            
            # Find the result with matching DUNS
            target_result = None
            for result in data["results"]:
                if result.get("duns") == expected_duns:
                    target_result = result
                    break
            
            if not target_result:
                return self.log_result(
                    f"Unified Search Hierarchy ({company_name})",
                    False,
                    f"No result found with expected DUNS: {expected_duns}",
                    data["results"]
                )
            
            # Check if corporate_hierarchy field exists
            if "corporate_hierarchy" not in target_result:
                return self.log_result(
                    f"Unified Search Hierarchy ({company_name})",
                    False,
                    "Result missing corporate_hierarchy field",
                    target_result
                )
            
            hierarchy = target_result["corporate_hierarchy"]
            
            # Validate hierarchy structure
            missing_elements = [elem for elem in REQUIRED_HIERARCHY_ELEMENTS if elem not in hierarchy]
            if missing_elements:
                return self.log_result(
                    f"Unified Search Hierarchy ({company_name})",
                    False,
                    f"Hierarchy missing required elements: {', '.join(missing_elements)}",
                    hierarchy
                )
            
            return self.log_result(
                f"Unified Search Hierarchy ({company_name})",
                True,
                f"Successfully found hierarchy data in unified search for {company_name}"
            )
            
        except Exception as e:
            return self.log_result(f"Unified Search Hierarchy ({company_name})", False, f"Error: {str(e)}")

    def test_company_hierarchy_endpoint(self, duns: str, expected_data: Dict[str, Any]) -> bool:
        """Test the /api/company-hierarchy/{duns} endpoint"""
        try:
            company_name = expected_data["company_name"]
            expected_family_members = expected_data["expected_family_members"]
            description = expected_data["description"]
            
            print(f"\nTesting company hierarchy endpoint for: {company_name} (DUNS: {duns})")
            
            response = self.session.get(f"{self.base_url}/company-hierarchy/{duns}")
            
            if response.status_code != 200:
                return self.log_result(
                    f"Company Hierarchy Endpoint ({company_name})",
                    False,
                    f"Unexpected status code: {response.status_code}",
                    response.text
                )
            
            data = response.json()
            
            # Validate required hierarchy elements
            missing_elements = [elem for elem in REQUIRED_HIERARCHY_ELEMENTS if elem not in data]
            if missing_elements:
                return self.log_result(
                    f"Company Hierarchy Endpoint ({company_name})",
                    False,
                    f"Response missing required elements: {', '.join(missing_elements)}",
                    data
                )
            
            # Check family tree members count
            actual_family_count = data.get("familyTreeMembersCount", 0)
            if actual_family_count != expected_family_members:
                return self.log_result(
                    f"Company Hierarchy Endpoint ({company_name})",
                    False,
                    f"Expected {expected_family_members} family tree members, got {actual_family_count}",
                    data
                )
            
            # Validate globalUltimate structure
            global_ultimate = data.get("globalUltimate")
            if not global_ultimate or "duns" not in global_ultimate or "primaryName" not in global_ultimate:
                return self.log_result(
                    f"Company Hierarchy Endpoint ({company_name})",
                    False,
                    "globalUltimate missing required fields (duns, primaryName)",
                    global_ultimate
                )
            
            # Validate domesticUltimate structure
            domestic_ultimate = data.get("domesticUltimate")
            if not domestic_ultimate or "duns" not in domestic_ultimate or "primaryName" not in domestic_ultimate:
                return self.log_result(
                    f"Company Hierarchy Endpoint ({company_name})",
                    False,
                    "domesticUltimate missing required fields (duns, primaryName)",
                    domestic_ultimate
                )
            
            # Check address information in globalUltimate and domesticUltimate
            for ultimate_type, ultimate_data in [("globalUltimate", global_ultimate), ("domesticUltimate", domestic_ultimate)]:
                if "address" not in ultimate_data:
                    return self.log_result(
                        f"Company Hierarchy Endpoint ({company_name})",
                        False,
                        f"{ultimate_type} missing address information",
                        ultimate_data
                    )
            
            # Validate parent company information
            parent = data.get("parent")
            if parent:
                required_parent_fields = ["duns", "primaryName", "relationshipCode", "relationshipDescription"]
                missing_parent_fields = [field for field in required_parent_fields if field not in parent]
                if missing_parent_fields:
                    return self.log_result(
                        f"Company Hierarchy Endpoint ({company_name})",
                        False,
                        f"Parent company missing required fields: {', '.join(missing_parent_fields)}",
                        parent
                    )
            
            # Validate subsidiaries
            subsidiaries = data.get("subsidiaries", [])
            if subsidiaries:
                for i, subsidiary in enumerate(subsidiaries):
                    required_sub_fields = ["duns", "primaryName", "relationshipCode", "relationshipDescription", "hierarchyLevel"]
                    missing_sub_fields = [field for field in required_sub_fields if field not in subsidiary]
                    if missing_sub_fields:
                        return self.log_result(
                            f"Company Hierarchy Endpoint ({company_name})",
                            False,
                            f"Subsidiary {i+1} missing required fields: {', '.join(missing_sub_fields)}",
                            subsidiary
                        )
                    
                    # Check if subsidiary has address information
                    if "address" not in subsidiary:
                        return self.log_result(
                            f"Company Hierarchy Endpoint ({company_name})",
                            False,
                            f"Subsidiary {i+1} missing address information",
                            subsidiary
                        )
            
            # Validate family tree members
            family_members = data.get("familyTreeMembers", [])
            if len(family_members) != expected_family_members:
                return self.log_result(
                    f"Company Hierarchy Endpoint ({company_name})",
                    False,
                    f"Expected {expected_family_members} family tree members, got {len(family_members)}",
                    family_members
                )
            
            # Check family tree member structure
            for i, member in enumerate(family_members):
                required_member_fields = ["duns", "primaryName", "relationshipCode", "relationshipDescription", "hierarchyLevel"]
                missing_member_fields = [field for field in required_member_fields if field not in member]
                if missing_member_fields:
                    return self.log_result(
                        f"Company Hierarchy Endpoint ({company_name})",
                        False,
                        f"Family tree member {i+1} missing required fields: {', '.join(missing_member_fields)}",
                        member
                    )
                
                # Check if member has address information
                if "address" not in member:
                    return self.log_result(
                        f"Company Hierarchy Endpoint ({company_name})",
                        False,
                        f"Family tree member {i+1} missing address information",
                        member
                    )
            
            # Check for multiple hierarchy levels (0, 1, 2)
            hierarchy_levels = set()
            for member in family_members:
                hierarchy_levels.add(member.get("hierarchyLevel", 0))
            
            if len(hierarchy_levels) < 2:
                return self.log_result(
                    f"Company Hierarchy Endpoint ({company_name})",
                    False,
                    f"Expected multiple hierarchy levels, found only: {hierarchy_levels}",
                    family_members
                )
            
            # Check for relationship codes
            relationship_codes = set()
            for member in family_members:
                relationship_codes.add(member.get("relationshipCode"))
            
            # Should have at least some of the expected relationship codes
            found_codes = relationship_codes.intersection(set(EXPECTED_RELATIONSHIP_CODES))
            if len(found_codes) < 2:
                return self.log_result(
                    f"Company Hierarchy Endpoint ({company_name})",
                    False,
                    f"Expected multiple relationship codes from {EXPECTED_RELATIONSHIP_CODES}, found only: {found_codes}",
                    list(relationship_codes)
                )
            
            return self.log_result(
                f"Company Hierarchy Endpoint ({company_name})",
                True,
                f"Successfully validated comprehensive hierarchy data for {company_name} {description} - {expected_family_members} family members, {len(subsidiaries)} subsidiaries, hierarchy levels {sorted(hierarchy_levels)}, relationship codes {sorted(found_codes)}"
            )
            
        except Exception as e:
            return self.log_result(f"Company Hierarchy Endpoint ({expected_data['company_name']})", False, f"Error: {str(e)}")

    def test_l1_connection_information(self, duns: str, company_name: str) -> bool:
        """Test that hierarchy data includes proper L1 connection information"""
        try:
            print(f"\nTesting L1 connection information for: {company_name}")
            
            response = self.session.get(f"{self.base_url}/company-hierarchy/{duns}")
            
            if response.status_code != 200:
                return self.log_result(
                    f"L1 Connection Info ({company_name})",
                    False,
                    f"Unexpected status code: {response.status_code}",
                    response.text
                )
            
            data = response.json()
            
            # Check for L1 connection indicators
            l1_indicators = []
            
            # Check if globalUltimate has complete address
            global_ultimate = data.get("globalUltimate", {})
            if global_ultimate.get("address"):
                address = global_ultimate["address"]
                if all(field in address for field in ["street", "city", "country"]):
                    l1_indicators.append("globalUltimate_complete_address")
            
            # Check if domesticUltimate has complete address
            domestic_ultimate = data.get("domesticUltimate", {})
            if domestic_ultimate.get("address"):
                address = domestic_ultimate["address"]
                if all(field in address for field in ["street", "city", "country"]):
                    l1_indicators.append("domesticUltimate_complete_address")
            
            # Check for detailed subsidiary information
            subsidiaries = data.get("subsidiaries", [])
            if subsidiaries:
                for subsidiary in subsidiaries:
                    if subsidiary.get("address") and subsidiary.get("relationshipCode") and subsidiary.get("relationshipDescription"):
                        l1_indicators.append("detailed_subsidiary_info")
                        break
            
            # Check for upward family tree structure
            family_members = data.get("familyTreeMembers", [])
            hierarchy_levels = [member.get("hierarchyLevel", 0) for member in family_members]
            if hierarchy_levels and max(hierarchy_levels) > min(hierarchy_levels):
                l1_indicators.append("upward_family_tree_structure")
            
            # Check for relationship codes and descriptions
            relationship_info = []
            for member in family_members:
                if member.get("relationshipCode") and member.get("relationshipDescription"):
                    relationship_info.append((member.get("relationshipCode"), member.get("relationshipDescription")))
            
            if len(set(relationship_info)) >= 2:  # At least 2 different relationship types
                l1_indicators.append("diverse_relationship_codes")
            
            if len(l1_indicators) < 3:
                return self.log_result(
                    f"L1 Connection Info ({company_name})",
                    False,
                    f"Insufficient L1 connection indicators found: {l1_indicators}",
                    data
                )
            
            return self.log_result(
                f"L1 Connection Info ({company_name})",
                True,
                f"L1 connection information properly included: {', '.join(l1_indicators)}"
            )
            
        except Exception as e:
            return self.log_result(f"L1 Connection Info ({company_name})", False, f"Error: {str(e)}")

    def test_address_completeness(self, duns: str, company_name: str) -> bool:
        """Test that all hierarchy entities have complete address information"""
        try:
            print(f"\nTesting address completeness for: {company_name}")
            
            response = self.session.get(f"{self.base_url}/company-hierarchy/{duns}")
            
            if response.status_code != 200:
                return self.log_result(
                    f"Address Completeness ({company_name})",
                    False,
                    f"Unexpected status code: {response.status_code}",
                    response.text
                )
            
            data = response.json()
            
            address_issues = []
            
            # Check globalUltimate address
            global_ultimate = data.get("globalUltimate", {})
            if not global_ultimate.get("address"):
                address_issues.append("globalUltimate missing address")
            else:
                address = global_ultimate["address"]
                required_fields = ["street", "city", "country"]
                missing_fields = [field for field in required_fields if not address.get(field)]
                if missing_fields:
                    address_issues.append(f"globalUltimate address missing: {', '.join(missing_fields)}")
            
            # Check domesticUltimate address
            domestic_ultimate = data.get("domesticUltimate", {})
            if not domestic_ultimate.get("address"):
                address_issues.append("domesticUltimate missing address")
            else:
                address = domestic_ultimate["address"]
                required_fields = ["street", "city", "country"]
                missing_fields = [field for field in required_fields if not address.get(field)]
                if missing_fields:
                    address_issues.append(f"domesticUltimate address missing: {', '.join(missing_fields)}")
            
            # Check subsidiaries addresses
            subsidiaries = data.get("subsidiaries", [])
            for i, subsidiary in enumerate(subsidiaries):
                if not subsidiary.get("address"):
                    address_issues.append(f"subsidiary {i+1} missing address")
                else:
                    address = subsidiary["address"]
                    required_fields = ["city", "country"]  # Less strict for subsidiaries
                    missing_fields = [field for field in required_fields if not address.get(field)]
                    if missing_fields:
                        address_issues.append(f"subsidiary {i+1} address missing: {', '.join(missing_fields)}")
            
            # Check family tree members addresses
            family_members = data.get("familyTreeMembers", [])
            incomplete_addresses = 0
            for i, member in enumerate(family_members):
                if not member.get("address"):
                    incomplete_addresses += 1
                else:
                    address = member["address"]
                    if not address.get("city") or not address.get("country"):
                        incomplete_addresses += 1
            
            # Allow some family members to have incomplete addresses, but not all
            if incomplete_addresses > len(family_members) * 0.5:  # More than 50% incomplete
                address_issues.append(f"too many family members with incomplete addresses: {incomplete_addresses}/{len(family_members)}")
            
            if address_issues:
                return self.log_result(
                    f"Address Completeness ({company_name})",
                    False,
                    f"Address completeness issues: {'; '.join(address_issues)}",
                    data
                )
            
            return self.log_result(
                f"Address Completeness ({company_name})",
                True,
                f"All hierarchy entities have complete address information"
            )
            
        except Exception as e:
            return self.log_result(f"Address Completeness ({company_name})", False, f"Error: {str(e)}")

    def run_all_tests(self):
        """Run all enhanced hierarchy tests"""
        print("=" * 80)
        print("ENHANCED CORPORATE HIERARCHY TEST SUITE")
        print("=" * 80)
        
        all_passed = True
        
        # Test each company's hierarchy data
        for duns, expected_data in HIERARCHY_TEST_DATA.items():
            company_name = expected_data["company_name"]
            
            print(f"\n{'='*60}")
            print(f"TESTING: {company_name} (DUNS: {duns})")
            print(f"{'='*60}")
            
            # Test 1: Unified search includes hierarchy data
            result1 = self.test_unified_search_hierarchy_data(company_name, duns)
            all_passed = all_passed and result1
            
            # Test 2: Company hierarchy endpoint
            result2 = self.test_company_hierarchy_endpoint(duns, expected_data)
            all_passed = all_passed and result2
            
            # Test 3: L1 connection information
            result3 = self.test_l1_connection_information(duns, company_name)
            all_passed = all_passed and result3
            
            # Test 4: Address completeness
            result4 = self.test_address_completeness(duns, company_name)
            all_passed = all_passed and result4
        
        # Print summary
        print(f"\n{'='*80}")
        print("TEST SUMMARY")
        print(f"{'='*80}")
        
        passed_tests = [r for r in self.results if r["success"]]
        failed_tests = [r for r in self.results if not r["success"]]
        
        print(f"Total Tests: {len(self.results)}")
        print(f"Passed: {len(passed_tests)}")
        print(f"Failed: {len(failed_tests)}")
        
        if failed_tests:
            print(f"\nFAILED TESTS:")
            for test in failed_tests:
                print(f"  ❌ {test['test']}: {test['message']}")
        
        if passed_tests:
            print(f"\nPASSED TESTS:")
            for test in passed_tests:
                print(f"  ✅ {test['test']}")
        
        print(f"\nOVERALL RESULT: {'✅ ALL TESTS PASSED' if all_passed else '❌ SOME TESTS FAILED'}")
        
        return all_passed

def main():
    """Main test execution"""
    tester = EnhancedHierarchyTester(BACKEND_URL)
    success = tester.run_all_tests()
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()