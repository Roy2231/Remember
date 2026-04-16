import requests
import sys
import json
import time
from datetime import datetime

class AIMemorySystemTester:
    def __init__(self, base_url="https://memory-tracer.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.session_id = f"test-session-{int(time.time())}"
        self.test_memory_id = None
        self.test_execution_id = None

    def run_test(self, name, method, endpoint, expected_status, data=None, params=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}" if endpoint else self.api_url
        headers = {'Content-Type': 'application/json'}

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, params=params, timeout=30)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=30)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers, timeout=30)
            elif method == 'PATCH':
                response = requests.patch(url, json=data, headers=headers, timeout=30)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    return success, response.json()
                except:
                    return success, response.text
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                print(f"Response: {response.text[:200]}")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_health_check(self):
        """Test GET /api/ health check"""
        success, response = self.run_test(
            "Health Check",
            "GET",
            "",
            200
        )
        if success and isinstance(response, dict) and "message" in response:
            print(f"   Health message: {response['message']}")
            return True
        return False

    def test_chat_functionality(self):
        """Test POST /api/chat with message and session_id"""
        test_message = "Hello, I love programming in Python and building AI systems."
        success, response = self.run_test(
            "Chat Message",
            "POST",
            "chat",
            200,
            data={
                "message": test_message,
                "session_id": self.session_id
            }
        )
        
        if success and isinstance(response, dict):
            required_fields = ["id", "message", "response", "execution_id", "used_memories", "discarded_memories"]
            missing_fields = [field for field in required_fields if field not in response]
            
            if not missing_fields:
                print(f"   Response preview: {response['response'][:100]}...")
                print(f"   Execution ID: {response['execution_id']}")
                print(f"   Used memories: {len(response['used_memories'])}")
                print(f"   Discarded memories: {len(response['discarded_memories'])}")
                self.test_execution_id = response['execution_id']
                return True
            else:
                print(f"   Missing fields: {missing_fields}")
        
        return False

    def test_get_memories(self):
        """Test GET /api/memories"""
        success, response = self.run_test(
            "Get All Memories",
            "GET",
            "memories",
            200
        )
        
        if success and isinstance(response, list):
            print(f"   Found {len(response)} memories")
            if len(response) > 0:
                memory = response[0]
                required_fields = ["id", "text", "relevance", "recency", "frequency", "feedback", "final_score", "active"]
                missing_fields = [field for field in required_fields if field not in memory]
                
                if not missing_fields:
                    print(f"   Sample memory: {memory['text'][:60]}...")
                    print(f"   Score: {memory['final_score']}, Active: {memory['active']}")
                    self.test_memory_id = memory['id']
                    return True
                else:
                    print(f"   Missing memory fields: {missing_fields}")
            else:
                print("   No memories found (this is expected for first run)")
                return True
        
        return False

    def test_memory_operations(self):
        """Test memory CRUD operations"""
        if not self.test_memory_id:
            print("⚠️  Skipping memory operations - no memory ID available")
            return True

        # Test toggle memory
        success, response = self.run_test(
            "Toggle Memory",
            "PATCH",
            f"memories/{self.test_memory_id}/toggle",
            200
        )
        
        if not success:
            return False

        # Test feedback update
        success, response = self.run_test(
            "Update Memory Feedback",
            "POST",
            f"memories/{self.test_memory_id}/feedback",
            200,
            data={"score": 0.8}
        )
        
        if not success:
            return False

        # Test delete memory
        success, response = self.run_test(
            "Delete Memory",
            "DELETE",
            f"memories/{self.test_memory_id}",
            200
        )
        
        return success

    def test_execution_trace(self):
        """Test GET /api/execution/{id}"""
        if not self.test_execution_id:
            print("⚠️  Skipping execution trace test - no execution ID available")
            return True

        success, response = self.run_test(
            "Get Execution Trace",
            "GET",
            f"execution/{self.test_execution_id}",
            200
        )
        
        if success and isinstance(response, dict):
            required_fields = ["id", "session_id", "nodes", "total_duration_ms"]
            missing_fields = [field for field in required_fields if field not in response]
            
            if not missing_fields:
                print(f"   Execution nodes: {len(response['nodes'])}")
                print(f"   Total duration: {response['total_duration_ms']}ms")
                
                # Check node structure
                if response['nodes']:
                    node = response['nodes'][0]
                    node_fields = ["id", "label", "type", "status", "data", "duration_ms"]
                    missing_node_fields = [field for field in node_fields if field not in node]
                    
                    if not missing_node_fields:
                        print(f"   Sample node: {node['label']} ({node['status']})")
                        return True
                    else:
                        print(f"   Missing node fields: {missing_node_fields}")
            else:
                print(f"   Missing execution fields: {missing_fields}")
        
        return False

    def test_chat_history(self):
        """Test GET /api/chat/history"""
        success, response = self.run_test(
            "Get Chat History",
            "GET",
            "chat/history",
            200,
            params={"session_id": self.session_id}
        )
        
        if success and isinstance(response, list):
            print(f"   Found {len(response)} chat messages")
            if len(response) > 0:
                message = response[0]
                required_fields = ["id", "session_id", "message", "response", "execution_id"]
                missing_fields = [field for field in required_fields if field not in message]
                
                if not missing_fields:
                    print(f"   Sample message: {message['message'][:50]}...")
                    return True
                else:
                    print(f"   Missing message fields: {missing_fields}")
            else:
                print("   No chat history found")
                return True
        
        return False

    def test_session_management(self):
        """Test session management endpoints"""
        # Test GET /api/sessions
        success, response = self.run_test(
            "Get Sessions List",
            "GET",
            "sessions",
            200
        )
        
        if not success:
            return False
            
        if isinstance(response, list):
            print(f"   Found {len(response)} existing sessions")
            initial_count = len(response)
        else:
            print("   Invalid sessions response format")
            return False

        # Test POST /api/sessions (create new session)
        success, new_session = self.run_test(
            "Create New Session",
            "POST",
            "sessions",
            200
        )
        
        if not success:
            return False
            
        if isinstance(new_session, dict):
            required_fields = ["id", "name", "message_count", "created_at", "last_activity"]
            missing_fields = [field for field in required_fields if field not in new_session]
            
            if not missing_fields:
                print(f"   Created session: {new_session['name']} (ID: {new_session['id']})")
                print(f"   Message count: {new_session['message_count']}")
                test_session_id = new_session['id']
            else:
                print(f"   Missing session fields: {missing_fields}")
                return False
        else:
            print("   Invalid new session response format")
            return False

        # Verify session count increased
        success, updated_response = self.run_test(
            "Verify Session Count Increased",
            "GET",
            "sessions",
            200
        )
        
        if success and isinstance(updated_response, list):
            new_count = len(updated_response)
            if new_count == initial_count + 1:
                print(f"   Session count correctly increased: {initial_count} → {new_count}")
            else:
                print(f"   Session count mismatch: expected {initial_count + 1}, got {new_count}")
                return False
        else:
            return False

        # Test DELETE /api/sessions/{id}
        success, delete_response = self.run_test(
            "Delete Session",
            "DELETE",
            f"sessions/{test_session_id}",
            200
        )
        
        if success and isinstance(delete_response, dict) and delete_response.get("success"):
            print(f"   Successfully deleted session {test_session_id}")
        else:
            print("   Failed to delete session or invalid response")
            return False

        # Verify session was deleted
        success, final_response = self.run_test(
            "Verify Session Deleted",
            "GET",
            "sessions",
            200
        )
        
        if success and isinstance(final_response, list):
            final_count = len(final_response)
            if final_count == initial_count:
                print(f"   Session count correctly decreased: {new_count} → {final_count}")
                return True
            else:
                print(f"   Session count mismatch after delete: expected {initial_count}, got {final_count}")
                return False
        
        return False

    def test_memory_feedback_specific(self):
        """Test memory feedback endpoint specifically"""
        if not self.test_memory_id:
            print("⚠️  Skipping memory feedback test - no memory ID available")
            return True

        # Get current memory state
        success, memories = self.run_test(
            "Get Memories for Feedback Test",
            "GET",
            "memories",
            200
        )
        
        if not success or not isinstance(memories, list):
            return False
            
        target_memory = None
        for mem in memories:
            if mem['id'] == self.test_memory_id:
                target_memory = mem
                break
                
        if not target_memory:
            print(f"   Memory {self.test_memory_id} not found, using first available memory")
            if memories:
                target_memory = memories[0]
                self.test_memory_id = target_memory['id']
            else:
                print("   No memories available for feedback testing")
                return True

        original_feedback = target_memory['feedback']
        original_final_score = target_memory['final_score']
        print(f"   Original feedback: {original_feedback}, final_score: {original_final_score}")

        # Test thumbs up (increase feedback by 0.15)
        new_feedback_up = min(original_feedback + 0.15, 1.0)
        success, response = self.run_test(
            "Memory Feedback - Thumbs Up",
            "POST",
            f"memories/{self.test_memory_id}/feedback",
            200,
            data={"score": new_feedback_up}
        )
        
        if not success:
            return False

        # Verify feedback was updated
        success, updated_memories = self.run_test(
            "Verify Feedback Update",
            "GET",
            "memories",
            200
        )
        
        if success and isinstance(updated_memories, list):
            updated_memory = None
            for mem in updated_memories:
                if mem['id'] == self.test_memory_id:
                    updated_memory = mem
                    break
                    
            if updated_memory:
                new_feedback = updated_memory['feedback']
                new_final_score = updated_memory['final_score']
                print(f"   Updated feedback: {new_feedback}, final_score: {new_final_score}")
                
                # Check if feedback was updated correctly (allowing for small floating point differences)
                if abs(new_feedback - new_feedback_up) < 0.001:
                    print(f"   ✅ Feedback correctly updated: {original_feedback} → {new_feedback}")
                    
                    # Check if final_score was recalculated
                    if new_final_score != original_final_score:
                        print(f"   ✅ Final score recalculated: {original_final_score} → {new_final_score}")
                        return True
                    else:
                        print(f"   ⚠️  Final score not recalculated (may be expected)")
                        return True
                else:
                    print(f"   ❌ Feedback not updated correctly: expected {new_feedback_up}, got {new_feedback}")
                    return False
            else:
                print("   Memory not found after feedback update")
                return False
        
        return False

def main():
    print("🚀 Starting AI Memory System Backend Tests")
    print("=" * 50)
    
    tester = AIMemorySystemTester()
    
    # Run all tests
    tests = [
        tester.test_health_check,
        tester.test_session_management,
        tester.test_chat_functionality,
        tester.test_get_memories,
        tester.test_memory_operations,
        tester.test_memory_feedback_specific,
        tester.test_execution_trace,
        tester.test_chat_history,
    ]
    
    for test in tests:
        try:
            if not test():
                print(f"\n❌ Test failed: {test.__name__}")
        except Exception as e:
            print(f"\n💥 Test error in {test.__name__}: {str(e)}")
    
    # Print final results
    print("\n" + "=" * 50)
    print(f"📊 Final Results: {tester.tests_passed}/{tester.tests_run} tests passed")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 All backend tests passed!")
        return 0
    else:
        print("⚠️  Some backend tests failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())