import requests
import sys
import json
from datetime import datetime

class ICD201APITester:
    def __init__(self, base_url="https://digital-evolution-2.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.admin_token = None
        self.teacher_token = None
        self.student_token = None
        self.tests_run = 0
        self.tests_passed = 0
        self.course_id = None

    def run_test(self, name, method, endpoint, expected_status, data=None, token=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}
        if token:
            headers['Authorization'] = f'Bearer {token}'

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=10)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=10)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers, timeout=10)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    return success, response.json()
                except:
                    return success, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_detail = response.json()
                    print(f"   Error details: {error_detail}")
                except:
                    print(f"   Response text: {response.text}")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_user_registration_and_login(self):
        """Test user registration and login for all roles"""
        timestamp = datetime.now().strftime('%H%M%S')
        
        # Test admin registration
        admin_data = {
            "username": f"admin_{timestamp}",
            "email": f"admin_{timestamp}@test.com",
            "full_name": "Test Admin",
            "role": "admin",
            "password": "TestPass123!"
        }
        
        success, _ = self.run_test(
            "Admin Registration",
            "POST",
            "auth/register",
            200,
            data=admin_data
        )
        
        if not success:
            return False
            
        # Test admin login
        success, response = self.run_test(
            "Admin Login",
            "POST",
            "auth/login",
            200,
            data={"username": admin_data["username"], "password": admin_data["password"]}
        )
        
        if success and 'access_token' in response:
            self.admin_token = response['access_token']
            print(f"   Admin token obtained: {self.admin_token[:20]}...")
        else:
            return False

        # Test teacher registration
        teacher_data = {
            "username": f"teacher_{timestamp}",
            "email": f"teacher_{timestamp}@test.com",
            "full_name": "Test Teacher",
            "role": "teacher",
            "password": "TestPass123!"
        }
        
        success, _ = self.run_test(
            "Teacher Registration",
            "POST",
            "auth/register",
            200,
            data=teacher_data
        )
        
        if success:
            success, response = self.run_test(
                "Teacher Login",
                "POST",
                "auth/login",
                200,
                data={"username": teacher_data["username"], "password": teacher_data["password"]}
            )
            
            if success and 'access_token' in response:
                self.teacher_token = response['access_token']

        # Test student registration
        student_data = {
            "username": f"student_{timestamp}",
            "email": f"student_{timestamp}@test.com",
            "full_name": "Test Student",
            "role": "student",
            "password": "TestPass123!"
        }
        
        success, _ = self.run_test(
            "Student Registration",
            "POST",
            "auth/register",
            200,
            data=student_data
        )
        
        if success:
            success, response = self.run_test(
                "Student Login",
                "POST",
                "auth/login",
                200,
                data={"username": student_data["username"], "password": student_data["password"]}
            )
            
            if success and 'access_token' in response:
                self.student_token = response['access_token']

        return True

    def test_auth_me_endpoint(self):
        """Test the /auth/me endpoint"""
        if not self.admin_token:
            print("❌ No admin token available for /auth/me test")
            return False
            
        success, response = self.run_test(
            "Get Current User Info",
            "GET",
            "auth/me",
            200,
            token=self.admin_token
        )
        
        if success and 'username' in response:
            print(f"   User info: {response.get('full_name')} ({response.get('role')})")
            return True
        return False

    def test_icd201_initialization(self):
        """Test ICD201 curriculum initialization"""
        if not self.admin_token:
            print("❌ No admin token available for curriculum initialization")
            return False
            
        success, response = self.run_test(
            "Initialize ICD201 Curriculum",
            "POST",
            "initialize-icd201",
            200,
            token=self.admin_token
        )
        
        if success:
            print(f"   Initialization result: {response.get('message', 'Success')}")
            return True
        return False

    def test_courses_endpoints(self):
        """Test courses CRUD operations"""
        if not self.admin_token:
            print("❌ No admin token available for courses test")
            return False
            
        # Get courses
        success, response = self.run_test(
            "Get All Courses",
            "GET",
            "courses",
            200,
            token=self.admin_token
        )
        
        if success:
            courses = response if isinstance(response, list) else []
            print(f"   Found {len(courses)} courses")
            
            # Look for ICD201 course
            icd201_course = None
            for course in courses:
                if course.get('code') == 'ICD201':
                    icd201_course = course
                    self.course_id = course.get('id')
                    break
            
            if icd201_course:
                print(f"   ICD201 course found with {len(icd201_course.get('units', []))} units")
                
                # Test get specific course
                success, course_detail = self.run_test(
                    "Get ICD201 Course Details",
                    "GET",
                    f"courses/{self.course_id}",
                    200,
                    token=self.admin_token
                )
                
                if success:
                    units = course_detail.get('units', [])
                    print(f"   Course details: {len(units)} units, {course_detail.get('total_hours')} hours")
                    return True
            else:
                print("   No ICD201 course found")
                
        return False

    def test_resources_endpoints(self):
        """Test resources endpoints"""
        if not self.admin_token:
            print("❌ No admin token available for resources test")
            return False
            
        # Get resources
        success, response = self.run_test(
            "Get All Resources",
            "GET",
            "resources",
            200,
            token=self.admin_token
        )
        
        if success:
            resources = response if isinstance(response, list) else []
            print(f"   Found {len(resources)} resources")
            
            # Test creating a new resource
            new_resource = {
                "name": "Test Resource",
                "type": "software",
                "description": "Test software resource",
                "available_quantity": 5,
                "total_quantity": 5,
                "specifications": "Test specifications"
            }
            
            success, _ = self.run_test(
                "Create New Resource",
                "POST",
                "resources",
                200,
                data=new_resource,
                token=self.admin_token
            )
            
            return success
            
        return False

    def test_progress_endpoints(self):
        """Test progress tracking endpoints"""
        if not self.student_token:
            print("❌ No student token available for progress test")
            return False
            
        # Get student progress (this might be empty initially)
        success, response = self.run_test(
            "Get Student Progress",
            "GET",
            f"progress/student/{self.get_user_id_from_token(self.student_token)}",
            200,
            token=self.student_token
        )
        
        if success:
            progress = response if isinstance(response, list) else []
            print(f"   Found {len(progress)} progress entries")
            return True
            
        return False

    def get_user_id_from_token(self, token):
        """Extract user ID from token (simplified - in real app would decode JWT)"""
        # For testing purposes, we'll use a placeholder
        # In real implementation, you'd decode the JWT token
        return "test-user-id"

    def test_role_based_access(self):
        """Test role-based access control"""
        print("\n🔐 Testing Role-Based Access Control...")
        
        # Test student trying to create resource (should fail)
        if self.student_token:
            new_resource = {
                "name": "Unauthorized Resource",
                "type": "software",
                "description": "Should not be created",
                "available_quantity": 1,
                "total_quantity": 1
            }
            
            success, _ = self.run_test(
                "Student Create Resource (Should Fail)",
                "POST",
                "resources",
                403,  # Expecting forbidden
                data=new_resource,
                token=self.student_token
            )
            
            if success:
                print("   ✅ Access control working - student cannot create resources")
            else:
                print("   ❌ Access control issue - student should not be able to create resources")

        # Test student trying to initialize curriculum (should fail)
        if self.student_token:
            success, _ = self.run_test(
                "Student Initialize Curriculum (Should Fail)",
                "POST",
                "initialize-icd201",
                403,  # Expecting forbidden
                token=self.student_token
            )
            
            if success:
                print("   ✅ Access control working - student cannot initialize curriculum")

def main():
    print("🚀 Starting ICD201 Course Management System API Tests")
    print("=" * 60)
    
    tester = ICD201APITester()
    
    # Test authentication
    print("\n👤 Testing Authentication System...")
    if not tester.test_user_registration_and_login():
        print("❌ Authentication tests failed, stopping")
        return 1
    
    # Test auth/me endpoint
    if not tester.test_auth_me_endpoint():
        print("❌ Auth/me endpoint failed")
    
    # Test curriculum initialization
    print("\n📚 Testing Curriculum Management...")
    if not tester.test_icd201_initialization():
        print("❌ Curriculum initialization failed")
    
    # Test courses endpoints
    if not tester.test_courses_endpoints():
        print("❌ Courses endpoints failed")
    
    # Test resources endpoints
    print("\n🔧 Testing Resources Management...")
    if not tester.test_resources_endpoints():
        print("❌ Resources endpoints failed")
    
    # Test progress endpoints
    print("\n📊 Testing Progress Tracking...")
    if not tester.test_progress_endpoints():
        print("❌ Progress endpoints failed")
    
    # Test role-based access
    tester.test_role_based_access()
    
    # Print final results
    print("\n" + "=" * 60)
    print(f"📊 FINAL RESULTS: {tester.tests_passed}/{tester.tests_run} tests passed")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 All tests passed!")
        return 0
    else:
        print(f"⚠️  {tester.tests_run - tester.tests_passed} tests failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())