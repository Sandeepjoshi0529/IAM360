#!/usr/bin/env python3
"""
Backend API Testing for Smart IAM Interview Assistant
Tests all backend endpoints and verifies functionality
"""

import requests
import json
import time
import os
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv('/app/frontend/.env')

# Get backend URL from frontend environment
BACKEND_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://3e49c151-bf5b-451d-ac69-115adce322b4.preview.emergentagent.com')
API_BASE_URL = f"{BACKEND_URL}/api"

print(f"Testing backend at: {API_BASE_URL}")

class BackendTester:
    def __init__(self):
        self.session_id = None
        self.test_results = {
            'session_creation': False,
            'question_processing': False,
            'session_history': False,
            'openai_integration': False,
            'error_handling': False,
            'cors_headers': False,
            'sandeep_persona': False,
            'bold_formatting': False
        }
        self.errors = []

    def log_error(self, test_name, error):
        """Log test errors"""
        error_msg = f"❌ {test_name}: {str(error)}"
        self.errors.append(error_msg)
        print(error_msg)

    def log_success(self, test_name, message=""):
        """Log test success"""
        success_msg = f"✅ {test_name}: {message}"
        print(success_msg)

    def test_root_endpoint(self):
        """Test the root API endpoint"""
        print("\n🔍 Testing Root Endpoint...")
        try:
            response = requests.get(f"{API_BASE_URL}/", timeout=10)
            if response.status_code == 200:
                data = response.json()
                if "Smart IAM Interview Assistant API Ready" in data.get('message', ''):
                    self.log_success("Root Endpoint", "API is ready")
                    return True
                else:
                    self.log_error("Root Endpoint", f"Unexpected message: {data}")
            else:
                self.log_error("Root Endpoint", f"Status code: {response.status_code}")
        except Exception as e:
            self.log_error("Root Endpoint", e)
        return False

    def test_session_creation(self):
        """Test POST /api/session endpoint"""
        print("\n🔍 Testing Session Creation...")
        try:
            payload = {
                "session_name": "IAM Interview Test Session"
            }
            response = requests.post(
                f"{API_BASE_URL}/session",
                json=payload,
                headers={'Content-Type': 'application/json'},
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                if 'session_id' in data and 'session_name' in data and 'created_at' in data:
                    self.session_id = data['session_id']
                    self.test_results['session_creation'] = True
                    self.log_success("Session Creation", f"Session ID: {self.session_id}")
                    
                    # Check CORS headers
                    if 'access-control-allow-origin' in response.headers:
                        self.test_results['cors_headers'] = True
                        self.log_success("CORS Headers", "Present in response")
                    
                    return True
                else:
                    self.log_error("Session Creation", f"Missing required fields in response: {data}")
            else:
                self.log_error("Session Creation", f"Status code: {response.status_code}, Response: {response.text}")
        except Exception as e:
            self.log_error("Session Creation", e)
        return False

    def test_question_processing(self):
        """Test POST /api/question endpoint with IAM questions"""
        print("\n🔍 Testing Question Processing...")
        if not self.session_id:
            self.log_error("Question Processing", "No session ID available")
            return False

        # Test with realistic IAM questions
        iam_questions = [
            "What is RBAC and how does it differ from ABAC?",
            "How does Single Sign-On (SSO) work?",
            "What are the key components of a PAM solution?"
        ]

        for i, question in enumerate(iam_questions):
            try:
                payload = {
                    "session_id": self.session_id,
                    "question": question
                }
                response = requests.post(
                    f"{API_BASE_URL}/question",
                    json=payload,
                    headers={'Content-Type': 'application/json'},
                    timeout=30  # Longer timeout for AI processing
                )
                
                if response.status_code == 200:
                    data = response.json()
                    if all(key in data for key in ['session_id', 'question', 'answer', 'timestamp']):
                        self.test_results['question_processing'] = True
                        self.log_success(f"Question Processing {i+1}", f"Question: {question[:50]}...")
                        
                        # Check OpenAI integration
                        answer = data['answer']
                        if len(answer) > 50 and "trouble processing" not in answer.lower():
                            self.test_results['openai_integration'] = True
                            self.log_success("OpenAI Integration", "AI response generated successfully")
                            
                            # Check for Sandeep Joshi persona indicators
                            if any(indicator in answer.lower() for indicator in ['iam', 'identity', 'access', 'experience', 'years']):
                                self.test_results['sandeep_persona'] = True
                                self.log_success("Sandeep Persona", "IAM expertise evident in response")
                            
                            # Check for bold formatting
                            if '**' in answer:
                                self.test_results['bold_formatting'] = True
                                self.log_success("Bold Formatting", "Found **bold** text in response")
                            
                            print(f"📝 Sample Answer: {answer[:200]}...")
                        else:
                            self.log_error("OpenAI Integration", f"Poor AI response: {answer}")
                    else:
                        self.log_error(f"Question Processing {i+1}", f"Missing required fields: {data}")
                else:
                    self.log_error(f"Question Processing {i+1}", f"Status code: {response.status_code}, Response: {response.text}")
                
                # Small delay between requests
                time.sleep(1)
                
            except Exception as e:
                self.log_error(f"Question Processing {i+1}", e)

        return self.test_results['question_processing']

    def test_session_history(self):
        """Test GET /api/session/{session_id}/history endpoint"""
        print("\n🔍 Testing Session History...")
        if not self.session_id:
            self.log_error("Session History", "No session ID available")
            return False

        try:
            response = requests.get(
                f"{API_BASE_URL}/session/{self.session_id}/history",
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list) and len(data) > 0:
                    # Check if conversations are properly stored
                    for conv in data:
                        if all(key in conv for key in ['session_id', 'question', 'answer', 'timestamp']):
                            self.test_results['session_history'] = True
                            self.log_success("Session History", f"Found {len(data)} conversations")
                            print(f"📚 History contains {len(data)} Q&A pairs")
                            return True
                    self.log_error("Session History", "Conversations missing required fields")
                elif len(data) == 0:
                    self.log_error("Session History", "No conversations found in history")
                else:
                    self.log_error("Session History", f"Unexpected response format: {data}")
            else:
                self.log_error("Session History", f"Status code: {response.status_code}, Response: {response.text}")
        except Exception as e:
            self.log_error("Session History", e)
        return False

    def test_error_handling(self):
        """Test error handling with invalid requests"""
        print("\n🔍 Testing Error Handling...")
        
        # Test invalid session creation
        try:
            response = requests.post(
                f"{API_BASE_URL}/session",
                json={"invalid_field": "test"},
                headers={'Content-Type': 'application/json'},
                timeout=10
            )
            # Should still work as session_name is optional
            if response.status_code in [200, 422]:
                self.log_success("Error Handling - Invalid Session", "Handled gracefully")
            else:
                self.log_error("Error Handling - Invalid Session", f"Unexpected status: {response.status_code}")
        except Exception as e:
            self.log_error("Error Handling - Invalid Session", e)

        # Test question without session_id
        try:
            response = requests.post(
                f"{API_BASE_URL}/question",
                json={"question": "Test question"},
                headers={'Content-Type': 'application/json'},
                timeout=10
            )
            if response.status_code == 422:  # Validation error expected
                self.test_results['error_handling'] = True
                self.log_success("Error Handling - Missing Session ID", "Validation error returned correctly")
            else:
                self.log_error("Error Handling - Missing Session ID", f"Expected 422, got {response.status_code}")
        except Exception as e:
            self.log_error("Error Handling - Missing Session ID", e)

        # Test invalid session history
        try:
            response = requests.get(
                f"{API_BASE_URL}/session/invalid-session-id/history",
                timeout=10
            )
            if response.status_code in [200, 404]:  # Either empty list or not found
                self.log_success("Error Handling - Invalid Session History", "Handled gracefully")
            else:
                self.log_error("Error Handling - Invalid Session History", f"Status: {response.status_code}")
        except Exception as e:
            self.log_error("Error Handling - Invalid Session History", e)

        return self.test_results['error_handling']

    def run_all_tests(self):
        """Run all backend tests"""
        print("🚀 Starting Backend API Tests for Smart IAM Interview Assistant")
        print("=" * 70)
        
        # Test sequence
        self.test_root_endpoint()
        self.test_session_creation()
        self.test_question_processing()
        self.test_session_history()
        self.test_error_handling()
        
        # Print summary
        print("\n" + "=" * 70)
        print("📊 TEST RESULTS SUMMARY")
        print("=" * 70)
        
        passed = sum(self.test_results.values())
        total = len(self.test_results)
        
        for test_name, result in self.test_results.items():
            status = "✅ PASS" if result else "❌ FAIL"
            print(f"{test_name.replace('_', ' ').title()}: {status}")
        
        print(f"\nOverall: {passed}/{total} tests passed ({passed/total*100:.1f}%)")
        
        if self.errors:
            print(f"\n🚨 ERRORS ENCOUNTERED ({len(self.errors)}):")
            for error in self.errors:
                print(f"  {error}")
        
        # Critical issues check
        critical_failures = []
        if not self.test_results['session_creation']:
            critical_failures.append("Session Creation")
        if not self.test_results['question_processing']:
            critical_failures.append("Question Processing")
        if not self.test_results['openai_integration']:
            critical_failures.append("OpenAI Integration")
            
        if critical_failures:
            print(f"\n🔥 CRITICAL FAILURES: {', '.join(critical_failures)}")
            return False
        else:
            print(f"\n🎉 All critical backend functionality is working!")
            return True

if __name__ == "__main__":
    tester = BackendTester()
    success = tester.run_all_tests()
    exit(0 if success else 1)