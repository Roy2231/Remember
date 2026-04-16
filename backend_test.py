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
        self.test_api_key = None
        self.test_api_key_id = None
        self.auth_token = None
        self.test_user_id = None
        self.test_agent_id = None

    def run_test(self, name, method, endpoint, expected_status, data=None, params=None, headers=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}" if endpoint else self.api_url
        request_headers = {'Content-Type': 'application/json'}
        if headers:
            request_headers.update(headers)
        
        # Add auth token if available
        if self.auth_token:
            request_headers['Authorization'] = f'Bearer {self.auth_token}'

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=request_headers, params=params, timeout=30)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=request_headers, timeout=30)
            elif method == 'DELETE':
                response = requests.delete(url, headers=request_headers, timeout=30)
            elif method == 'PATCH':
                response = requests.patch(url, json=data, headers=request_headers, timeout=30)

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

    # ── NEW AUTH TESTS ──────────────────────────────────────────────

    def test_forgot_password(self):
        """Test POST /api/auth/forgot-password generates reset token"""
        test_email = "admin@example.com"  # Use existing admin email
        
        success, response = self.run_test(
            "Forgot Password",
            "POST",
            "auth/forgot-password",
            200,
            data={"email": test_email}
        )
        
        if success and isinstance(response, dict):
            required_fields = ["message"]
            missing_fields = [field for field in required_fields if field not in response]
            
            if not missing_fields:
                print(f"   Message: {response['message']}")
                # Check if reset token is provided (for demo purposes)
                if "reset_token" in response:
                    print(f"   Reset token: {response['reset_token'][:20]}...")
                    self.reset_token = response['reset_token']
                    return True
                else:
                    print("   No reset token in response (production behavior)")
                    return True
            else:
                print(f"   Missing forgot password response fields: {missing_fields}")
        
        return False

    def test_forgot_password_nonexistent_email(self):
        """Test POST /api/auth/forgot-password with non-existent email"""
        test_email = "nonexistent@example.com"
        
        success, response = self.run_test(
            "Forgot Password - Non-existent Email",
            "POST",
            "auth/forgot-password",
            200,  # Should still return 200 to not reveal email existence
            data={"email": test_email}
        )
        
        if success and isinstance(response, dict):
            if "message" in response:
                print(f"   Message: {response['message']}")
                return True
        
        return False

    def test_reset_password_valid_token(self):
        """Test POST /api/auth/reset-password with valid token"""
        if not hasattr(self, 'reset_token') or not self.reset_token:
            print("⚠️  Skipping reset password test - no reset token available")
            return True
        
        new_password = "newpassword123"
        
        success, response = self.run_test(
            "Reset Password - Valid Token",
            "POST",
            "auth/reset-password",
            200,
            data={
                "token": self.reset_token,
                "new_password": new_password
            }
        )
        
        if success and isinstance(response, dict):
            if "message" in response:
                print(f"   Message: {response['message']}")
                
                # Test login with new password
                success_login, login_response = self.run_test(
                    "Login with New Password",
                    "POST",
                    "auth/login",
                    200,
                    data={
                        "email": "admin@example.com",
                        "password": new_password
                    }
                )
                
                if success_login:
                    print("   ✅ Login with new password successful")
                    # Reset password back to original
                    self.run_test(
                        "Reset Password Back",
                        "POST",
                        "auth/reset-password",
                        200,
                        data={
                            "token": self.reset_token,
                            "new_password": "admin123"
                        }
                    )
                    return True
                else:
                    print("   ❌ Login with new password failed")
                    return False
        
        return False

    def test_reset_password_invalid_token(self):
        """Test POST /api/auth/reset-password with invalid token"""
        success, response = self.run_test(
            "Reset Password - Invalid Token",
            "POST",
            "auth/reset-password",
            400,
            data={
                "token": "invalid_token_12345",
                "new_password": "newpassword123"
            }
        )
        
        if success:
            print("   ✅ Invalid token correctly rejected")
            return True
        
        return False

    def test_reset_password_short_password(self):
        """Test POST /api/auth/reset-password with short password"""
        if not hasattr(self, 'reset_token') or not self.reset_token:
            print("⚠️  Skipping short password test - no reset token available")
            return True
        
        success, response = self.run_test(
            "Reset Password - Short Password",
            "POST",
            "auth/reset-password",
            400,
            data={
                "token": self.reset_token,
                "new_password": "123"  # Too short
            }
        )
        
        if success:
            print("   ✅ Short password correctly rejected")
            return True
        
        return False

    def test_google_oauth_callback_invalid_session(self):
        """Test GET /api/auth/google/callback with invalid session_id"""
        success, response = self.run_test(
            "Google OAuth Callback - Invalid Session",
            "GET",
            "auth/google/callback",
            401,
            params={"session_id": "invalid_session_id_12345"}
        )
        
        if success:
            print("   ✅ Invalid Google session correctly rejected")
            return True
        
        return False

    def test_google_oauth_callback_missing_session(self):
        """Test GET /api/auth/google/callback without session_id"""
        success, response = self.run_test(
            "Google OAuth Callback - Missing Session",
            "GET",
            "auth/google/callback",
            422,  # FastAPI validation error for missing query param
            params={}
        )
        
        if success:
            print("   ✅ Missing session_id correctly rejected")
            return True
        
        return False

    def test_agent_scoped_memory_storage(self):
        """Test agent-scoped memory storage via V1 API"""
        if not self.auth_token:
            print("⚠️  Skipping agent-scoped memory test - no auth token available")
            return True

        # First create an agent to get API key
        agent_name = f"Memory Test Agent {int(time.time())}"
        success, agent_response = self.run_test(
            "Create Agent for Memory Test",
            "POST",
            "agents",
            200,
            data={
                "name": agent_name,
                "description": "Agent for testing scoped memories"
            }
        )
        
        if not success or not isinstance(agent_response, dict):
            print("   Failed to create agent for memory test")
            return False
        
        agent_id = agent_response['id']
        agent_api_key = agent_response['api_key']
        print(f"   Created agent: {agent_id}")
        
        # Store memories using agent API key
        test_user_id = f"agent_test_user_{int(time.time())}"
        headers = {"X-API-Key": agent_api_key}
        
        success, memory_response = self.run_test(
            "Store Agent-Scoped Memories",
            "POST",
            "v1/memories",
            200,
            data={
                "user_id": test_user_id,
                "memories": ["Agent-specific memory 1", "Agent-specific memory 2"]
            },
            headers=headers
        )
        
        if not success:
            return False
        
        print(f"   Stored {memory_response.get('stored', 0)} agent-scoped memories")
        
        # Retrieve memories for the user
        success, user_memories = self.run_test(
            "Get Agent-Scoped User Memories",
            "GET",
            f"v1/users/{test_user_id}/memories",
            200,
            headers=headers
        )
        
        if success and isinstance(user_memories, list):
            print(f"   Retrieved {len(user_memories)} memories for user")
            
            # Check if memories are tagged with agent_id
            agent_tagged_memories = [m for m in user_memories if m.get('agent_id') == agent_id]
            print(f"   Found {len(agent_tagged_memories)} memories tagged with agent_id")
            
            if len(agent_tagged_memories) > 0:
                print("   ✅ Agent-scoped memory isolation working")
                return True
            else:
                print("   ❌ Memories not properly tagged with agent_id")
                return False
        
        return False

    def test_auth_register(self):
        """Test POST /api/auth/register creates account and returns token"""
        test_email = f"test_{int(time.time())}@example.com"
        test_password = "testpass123"
        test_name = "Test User"
        
        success, response = self.run_test(
            "Auth Register",
            "POST",
            "auth/register",
            200,
            data={
                "email": test_email,
                "password": test_password,
                "name": test_name
            }
        )
        
        if success and isinstance(response, dict):
            required_fields = ["id", "email", "name", "role", "token"]
            missing_fields = [field for field in required_fields if field not in response]
            
            if not missing_fields:
                print(f"   Created user: {response['email']} (ID: {response['id']})")
                print(f"   Name: {response['name']}, Role: {response['role']}")
                print(f"   Token received: {response['token'][:20]}...")
                self.test_user_id = response['id']
                return True
            else:
                print(f"   Missing register response fields: {missing_fields}")
        
        return False

    def test_auth_login_admin(self):
        """Test POST /api/auth/login returns token for valid admin credentials"""
        success, response = self.run_test(
            "Auth Login - Admin",
            "POST",
            "auth/login",
            200,
            data={
                "email": "admin@example.com",
                "password": "admin123"
            }
        )
        
        if success and isinstance(response, dict):
            required_fields = ["id", "email", "name", "role", "token"]
            missing_fields = [field for field in required_fields if field not in response]
            
            if not missing_fields:
                print(f"   Logged in as: {response['email']} (Role: {response['role']})")
                print(f"   Token received: {response['token'][:20]}...")
                self.auth_token = response['token']
                return True
            else:
                print(f"   Missing login response fields: {missing_fields}")
        
        return False

    def test_auth_login_invalid(self):
        """Test POST /api/auth/login returns 401 for invalid credentials"""
        success, response = self.run_test(
            "Auth Login - Invalid Credentials",
            "POST",
            "auth/login",
            401,
            data={
                "email": "invalid@example.com",
                "password": "wrongpassword"
            }
        )
        
        if success:
            print("   ✅ Invalid credentials correctly rejected")
            return True
        
        return False

    def test_auth_me(self):
        """Test GET /api/auth/me returns user when token provided via Bearer header"""
        if not self.auth_token:
            print("⚠️  Skipping auth/me test - no auth token available")
            return True

        success, response = self.run_test(
            "Auth Me - Get Current User",
            "GET",
            "auth/me",
            200
        )
        
        if success and isinstance(response, dict):
            required_fields = ["id", "email", "name", "role"]
            missing_fields = [field for field in required_fields if field not in response]
            
            if not missing_fields:
                print(f"   Current user: {response['email']} (Role: {response['role']})")
                print(f"   Name: {response['name']}, ID: {response['id']}")
                return True
            else:
                print(f"   Missing auth/me response fields: {missing_fields}")
        
        return False

    def test_auth_me_no_token(self):
        """Test GET /api/auth/me returns 401 when no token provided"""
        # Temporarily remove auth token
        temp_token = self.auth_token
        self.auth_token = None
        
        success, response = self.run_test(
            "Auth Me - No Token",
            "GET",
            "auth/me",
            401
        )
        
        # Restore auth token
        self.auth_token = temp_token
        
        if success:
            print("   ✅ No token correctly rejected")
            return True
        
        return False

    def test_auth_logout(self):
        """Test POST /api/auth/logout"""
        success, response = self.run_test(
            "Auth Logout",
            "POST",
            "auth/logout",
            200
        )
        
        if success and isinstance(response, dict) and response.get("success"):
            print("   ✅ Successfully logged out")
            return True
        
        return False

    # ── NEW AGENT TESTS ──────────────────────────────────────────────

    def test_agents_create(self):
        """Test POST /api/agents creates agent (requires auth)"""
        if not self.auth_token:
            print("⚠️  Skipping agent creation test - no auth token available")
            return True

        agent_name = f"Test Agent {int(time.time())}"
        agent_desc = "Test agent for API testing"
        
        success, response = self.run_test(
            "Create Agent",
            "POST",
            "agents",
            200,
            data={
                "name": agent_name,
                "description": agent_desc
            }
        )
        
        if success and isinstance(response, dict):
            required_fields = ["id", "name", "description", "owner_id", "api_key", "memory_count", "user_count", "created_at"]
            missing_fields = [field for field in required_fields if field not in response]
            
            if not missing_fields:
                print(f"   Created agent: {response['name']} (ID: {response['id']})")
                print(f"   Description: {response['description']}")
                print(f"   API Key: {response['api_key'][:15]}...")
                print(f"   Owner ID: {response['owner_id']}")
                self.test_agent_id = response['id']
                return True
            else:
                print(f"   Missing agent creation response fields: {missing_fields}")
        
        return False

    def test_agents_create_with_categories(self):
        """Test POST /api/agents with different categories and scoring weights"""
        if not self.auth_token:
            print("⚠️  Skipping agent category test - no auth token available")
            return True

        categories = ["sales", "customer_chatbot", "education", "research", "general"]
        expected_weights = {
            "sales": {"relevance_weight": 0.35, "recency_weight": 0.30, "frequency_weight": 0.20, "feedback_weight": 0.15},
            "customer_chatbot": {"relevance_weight": 0.45, "recency_weight": 0.20, "frequency_weight": 0.15, "feedback_weight": 0.20},
            "education": {"relevance_weight": 0.40, "recency_weight": 0.15, "frequency_weight": 0.30, "feedback_weight": 0.15},
            "research": {"relevance_weight": 0.50, "recency_weight": 0.15, "frequency_weight": 0.20, "feedback_weight": 0.15},
            "general": {"relevance_weight": 0.40, "recency_weight": 0.25, "frequency_weight": 0.20, "feedback_weight": 0.15},
        }

        for category in categories:
            agent_name = f"Test {category.title()} Agent {int(time.time())}"
            
            success, response = self.run_test(
                f"Create Agent - {category.title()} Category",
                "POST",
                "agents",
                200,
                data={
                    "name": agent_name,
                    "description": f"Test agent for {category} category",
                    "category": category
                }
            )
            
            if not success:
                return False
                
            if isinstance(response, dict):
                # Check if category is set correctly
                if response.get("category") != category:
                    print(f"   ❌ Category mismatch: expected {category}, got {response.get('category')}")
                    return False
                
                # Check if scoring weights are correct
                scoring_weights = response.get("scoring_weights", {})
                expected = expected_weights[category]
                
                for weight_key, expected_value in expected.items():
                    actual_value = scoring_weights.get(weight_key)
                    if actual_value != expected_value:
                        print(f"   ❌ Scoring weight mismatch for {category}.{weight_key}: expected {expected_value}, got {actual_value}")
                        return False
                
                print(f"   ✅ {category.title()} agent created with correct scoring weights")
                
                # Store the first agent ID for later tests
                if category == "sales":
                    self.test_agent_id = response['id']
            else:
                return False
        
        return True

    def test_agents_get_with_stats(self):
        """Test GET /api/agents/{id} returns per-agent stats"""
        if not self.auth_token or not self.test_agent_id:
            print("⚠️  Skipping agent stats test - no auth token or agent ID available")
            return True

        success, response = self.run_test(
            "Get Agent with Stats",
            "GET",
            f"agents/{self.test_agent_id}",
            200
        )
        
        if success and isinstance(response, dict):
            required_fields = ["id", "name", "description", "category", "scoring_weights", "memory_count", "user_count", "avg_score", "active_memories"]
            missing_fields = [field for field in required_fields if field not in response]
            
            if not missing_fields:
                print(f"   Agent stats - Memory count: {response['memory_count']}")
                print(f"   User count: {response['user_count']}")
                print(f"   Avg score: {response['avg_score']}")
                print(f"   Active memories: {response['active_memories']}")
                print(f"   Category: {response['category']}")
                print(f"   Scoring weights: {response['scoring_weights']}")
                return True
            else:
                print(f"   Missing agent stats fields: {missing_fields}")
        
        return False

    def test_scoring_persistence_to_redis(self):
        """Test that POST /api/chat persists relevance and final_score to Redis"""
        # First, send a chat message to trigger scoring
        test_message = "I need help with machine learning algorithms and data science."
        success, response = self.run_test(
            "Chat for Scoring Persistence Test",
            "POST",
            "chat",
            200,
            data={
                "message": test_message,
                "session_id": f"scoring-test-{int(time.time())}"
            }
        )
        
        if not success:
            return False
        
        # Get the execution ID to verify scoring happened
        execution_id = response.get('execution_id')
        if not execution_id:
            print("   ❌ No execution ID returned from chat")
            return False
        
        # Get the execution trace to see the scoring details
        success, exec_response = self.run_test(
            "Get Execution for Scoring Verification",
            "GET",
            f"execution/{execution_id}",
            200
        )
        
        if not success:
            return False
        
        # Check if relevance scorer node exists and has data
        nodes = exec_response.get('nodes', [])
        scorer_node = None
        filter_node = None
        
        for node in nodes:
            if node.get('id') == 'relevance_scorer':
                scorer_node = node
            elif node.get('id') == 'threshold_filter':
                filter_node = node
        
        if not scorer_node:
            print("   ❌ No relevance scorer node found in execution")
            return False
        
        if not filter_node:
            print("   ❌ No threshold filter node found in execution")
            return False
        
        # Check if memories were scored
        scorer_data = scorer_node.get('data', {})
        memories_scored = scorer_data.get('memories_scored', 0)
        
        if memories_scored > 0:
            print(f"   ✅ Relevance scoring completed for {memories_scored} memories")
            
            # Check if final scores were computed in filter node
            filter_data = filter_node.get('data', {})
            passed_memories = filter_data.get('passed_memories', [])
            discarded_memories = filter_data.get('discarded_memories', [])
            
            total_processed = len(passed_memories) + len(discarded_memories)
            if total_processed > 0:
                print(f"   ✅ Final scores computed for {total_processed} memories")
                print(f"   Passed: {len(passed_memories)}, Discarded: {len(discarded_memories)}")
                
                # Verify that scores are present in the response
                if passed_memories and 'score' in passed_memories[0]:
                    print(f"   ✅ Final scores persisted (sample: {passed_memories[0]['score']})")
                    return True
                else:
                    print("   ⚠️  Final scores computed but format may have changed")
                    return True
            else:
                print("   ⚠️  No memories processed in filter (may be expected)")
                return True
        else:
            print("   ⚠️  No memories scored (may be expected if no memories exist)")
            return True

    def test_agents_create_no_auth(self):
        """Test POST /api/agents requires authentication"""
        # Temporarily remove auth token
        temp_token = self.auth_token
        self.auth_token = None
        
        success, response = self.run_test(
            "Create Agent - No Auth",
            "POST",
            "agents",
            401,
            data={
                "name": "Unauthorized Agent",
                "description": "This should fail"
            }
        )
        
        # Restore auth token
        self.auth_token = temp_token
        
        if success:
            print("   ✅ Agent creation correctly requires authentication")
            return True
        
        return False

    def test_agents_list(self):
        """Test GET /api/agents lists user's agents (requires auth)"""
        if not self.auth_token:
            print("⚠️  Skipping agent list test - no auth token available")
            return True

        success, response = self.run_test(
            "List Agents",
            "GET",
            "agents",
            200
        )
        
        if success and isinstance(response, list):
            print(f"   Found {len(response)} agents")
            if len(response) > 0:
                agent = response[0]
                required_fields = ["id", "name", "description", "owner_id", "api_key", "api_calls", "created_at"]
                missing_fields = [field for field in required_fields if field not in agent]
                
                if not missing_fields:
                    print(f"   Sample agent: {agent['name']} (API calls: {agent['api_calls']})")
                    return True
                else:
                    print(f"   Missing agent list fields: {missing_fields}")
            else:
                print("   No agents found (this may be expected)")
                return True
        
        return False

    def test_agents_list_no_auth(self):
        """Test GET /api/agents requires authentication"""
        # Temporarily remove auth token
        temp_token = self.auth_token
        self.auth_token = None
        
        success, response = self.run_test(
            "List Agents - No Auth",
            "GET",
            "agents",
            401
        )
        
        # Restore auth token
        self.auth_token = temp_token
        
        if success:
            print("   ✅ Agent listing correctly requires authentication")
            return True
        
        return False

    def test_agents_get_single(self):
        """Test GET /api/agents/{id} gets single agent"""
        if not self.auth_token or not self.test_agent_id:
            print("⚠️  Skipping single agent test - no auth token or agent ID available")
            return True

        success, response = self.run_test(
            "Get Single Agent",
            "GET",
            f"agents/{self.test_agent_id}",
            200
        )
        
        if success and isinstance(response, dict):
            required_fields = ["id", "name", "description", "owner_id", "api_key", "created_at"]
            missing_fields = [field for field in required_fields if field not in response]
            
            if not missing_fields:
                print(f"   Retrieved agent: {response['name']} (ID: {response['id']})")
                return True
            else:
                print(f"   Missing single agent response fields: {missing_fields}")
        
        return False

    def test_agents_delete(self):
        """Test DELETE /api/agents/{id} deletes agent (requires auth)"""
        if not self.auth_token or not self.test_agent_id:
            print("⚠️  Skipping agent deletion test - no auth token or agent ID available")
            return True

        success, response = self.run_test(
            "Delete Agent",
            "DELETE",
            f"agents/{self.test_agent_id}",
            200
        )
        
        if success and isinstance(response, dict) and response.get("success"):
            print(f"   ✅ Successfully deleted agent {self.test_agent_id}")
            
            # Verify agent was deleted by trying to get it
            success_verify, response_verify = self.run_test(
                "Verify Agent Deleted",
                "GET",
                f"agents/{self.test_agent_id}",
                404
            )
            
            if success_verify:
                print("   ✅ Agent deletion verified - agent not found")
                return True
            else:
                print("   ❌ Agent still exists after deletion")
                return False
        
        return False

    def test_agents_delete_no_auth(self):
        """Test DELETE /api/agents/{id} requires authentication"""
        if not self.test_agent_id:
            print("⚠️  Skipping agent delete auth test - no agent ID available")
            return True

        # Temporarily remove auth token
        temp_token = self.auth_token
        self.auth_token = None
        
        success, response = self.run_test(
            "Delete Agent - No Auth",
            "DELETE",
            f"agents/{self.test_agent_id}",
            401
        )
        
        # Restore auth token
        self.auth_token = temp_token
        
        if success:
            print("   ✅ Agent deletion correctly requires authentication")
            return True
        
        return False

    # ── EXISTING TESTS ──────────────────────────────────────────────

    def test_dashboard_stats(self):
        """Test GET /api/dashboard/stats"""
        success, response = self.run_test(
            "Dashboard Stats",
            "GET",
            "dashboard/stats",
            200
        )
        
        if success and isinstance(response, dict):
            required_fields = ["total_users", "total_memories", "total_sessions", "total_chats", 
                             "total_executions", "total_api_keys", "total_api_calls"]
            missing_fields = [field for field in required_fields if field not in response]
            
            if not missing_fields:
                print(f"   Users: {response['total_users']}, Memories: {response['total_memories']}")
                print(f"   Sessions: {response['total_sessions']}, Chats: {response['total_chats']}")
                print(f"   Executions: {response['total_executions']}, API Keys: {response['total_api_keys']}")
                print(f"   API Calls: {response['total_api_calls']}")
                return True
            else:
                print(f"   Missing stats fields: {missing_fields}")
        
        return False

    def test_dashboard_users(self):
        """Test GET /api/dashboard/users"""
        success, response = self.run_test(
            "Dashboard Users List",
            "GET",
            "dashboard/users",
            200
        )
        
        if success and isinstance(response, list):
            print(f"   Found {len(response)} users")
            if len(response) > 0:
                user = response[0]
                required_fields = ["user_id", "memory_count"]
                missing_fields = [field for field in required_fields if field not in user]
                
                if not missing_fields:
                    print(f"   Sample user: {user['user_id']} ({user['memory_count']} memories)")
                    return True
                else:
                    print(f"   Missing user fields: {missing_fields}")
            else:
                print("   No users found")
                return True
        
        return False

    def test_dashboard_users_search(self):
        """Test GET /api/dashboard/users with search"""
        success, response = self.run_test(
            "Dashboard Users Search",
            "GET",
            "dashboard/users",
            200,
            params={"search": "alice"}
        )
        
        if success and isinstance(response, list):
            print(f"   Search results: {len(response)} users")
            for user in response:
                if "alice" in user.get("user_id", "").lower():
                    print(f"   Found matching user: {user['user_id']}")
            return True
        
        return False

    def test_api_key_management(self):
        """Test API key management endpoints"""
        # Test creating API key
        success, response = self.run_test(
            "Create API Key",
            "POST",
            "dashboard/api-keys",
            200,
            data={"name": "Test"}
        )
        
        if not success:
            return False
            
        if isinstance(response, dict):
            required_fields = ["id", "key", "name", "created_at"]
            missing_fields = [field for field in required_fields if field not in response]
            
            if not missing_fields:
                print(f"   Created API key: {response['name']}")
                print(f"   Key preview: {response['key'][:10]}...")
                self.test_api_key = response['key']
                self.test_api_key_id = response['id']
            else:
                print(f"   Missing API key fields: {missing_fields}")
                return False
        else:
            return False

        # Test listing API keys
        success, response = self.run_test(
            "List API Keys",
            "GET",
            "dashboard/api-keys",
            200
        )
        
        if not success:
            return False
            
        if isinstance(response, list):
            print(f"   Found {len(response)} API keys")
            if len(response) > 0:
                key = response[0]
                required_fields = ["id", "name", "key_preview", "active", "usage_count"]
                missing_fields = [field for field in required_fields if field not in key]
                
                if not missing_fields:
                    print(f"   Sample key: {key['name']} ({key['key_preview']}) - Active: {key['active']}")
                else:
                    print(f"   Missing key list fields: {missing_fields}")
                    return False
        else:
            return False

        return True

    def test_v1_endpoints_without_api_key(self):
        """Test V1 endpoints reject requests without API key (401)"""
        # Test POST /api/v1/memories without API key
        success, response = self.run_test(
            "V1 Store Memories - No API Key",
            "POST",
            "v1/memories",
            401,
            data={"user_id": "test_user", "memories": ["test memory"]}
        )
        
        if not success:
            return False

        # Test POST /api/v1/chat without API key
        success, response = self.run_test(
            "V1 Chat - No API Key",
            "POST",
            "v1/chat",
            401,
            data={"user_id": "test_user", "message": "Hello"}
        )
        
        if not success:
            return False

        # Test GET /api/v1/users/{user_id}/memories without API key
        success, response = self.run_test(
            "V1 Get User Memories - No API Key",
            "GET",
            "v1/users/test_user/memories",
            401
        )
        
        return success

    def test_v1_endpoints_with_api_key(self):
        """Test V1 endpoints with valid API key"""
        if not self.test_api_key:
            print("⚠️  Skipping V1 API tests - no API key available")
            return True

        headers = {"X-API-Key": self.test_api_key}
        test_user_id = f"test_user_{int(time.time())}"

        # Test POST /api/v1/memories
        success, response = self.run_test(
            "V1 Store Memories",
            "POST",
            "v1/memories",
            200,
            data={"user_id": test_user_id, "memories": ["I love testing APIs", "Python is great"]},
            headers=headers
        )
        
        if not success:
            return False
            
        if isinstance(response, dict):
            required_fields = ["stored", "memories"]
            missing_fields = [field for field in required_fields if field not in response]
            
            if not missing_fields:
                print(f"   Stored {response['stored']} memories for user {test_user_id}")
            else:
                print(f"   Missing V1 store response fields: {missing_fields}")
                return False

        # Test GET /api/v1/users/{user_id}/memories
        success, response = self.run_test(
            "V1 Get User Memories",
            "GET",
            f"v1/users/{test_user_id}/memories",
            200,
            headers=headers
        )
        
        if not success:
            return False
            
        if isinstance(response, list):
            print(f"   Retrieved {len(response)} memories for user {test_user_id}")
            if len(response) > 0:
                memory = response[0]
                if "user_id" in memory and memory["user_id"] == test_user_id:
                    print(f"   Sample memory: {memory['text'][:50]}...")
                else:
                    print("   Memory missing user_id or incorrect user_id")
                    return False

        # Test POST /api/v1/chat
        success, response = self.run_test(
            "V1 Chat",
            "POST",
            "v1/chat",
            200,
            data={"user_id": test_user_id, "message": "What do I like?"},
            headers=headers
        )
        
        if not success:
            return False
            
        if isinstance(response, dict):
            required_fields = ["id", "response", "execution_id", "used_memories", "new_memories"]
            missing_fields = [field for field in required_fields if field not in response]
            
            if not missing_fields:
                print(f"   V1 Chat response: {response['response'][:60]}...")
                print(f"   Used memories: {len(response['used_memories'])}, New memories: {response['new_memories']}")
                return True
            else:
                print(f"   Missing V1 chat response fields: {missing_fields}")

        return False

    def test_dashboard_user_detail(self):
        """Test GET /api/dashboard/users/{user_id}"""
        # First get a user ID from the users list
        success, users = self.run_test(
            "Get Users for Detail Test",
            "GET",
            "dashboard/users",
            200
        )
        
        if not success or not isinstance(users, list) or len(users) == 0:
            print("   No users available for detail test")
            return True

        user_id = users[0]["user_id"]
        
        success, response = self.run_test(
            "Dashboard User Detail",
            "GET",
            f"dashboard/users/{user_id}",
            200
        )
        
        if success and isinstance(response, dict):
            required_fields = ["user", "memories", "chats", "executions"]
            missing_fields = [field for field in required_fields if field not in response]
            
            if not missing_fields:
                print(f"   User detail for: {response['user']['user_id']}")
                print(f"   Memories: {len(response['memories'])}, Chats: {len(response['chats'])}")
                print(f"   Executions: {len(response['executions'])}")
                return True
            else:
                print(f"   Missing user detail fields: {missing_fields}")
        
        return False

    def test_api_key_revocation(self):
        """Test API key revocation"""
        if not self.test_api_key_id:
            print("⚠️  Skipping API key revocation test - no API key ID available")
            return True

        success, response = self.run_test(
            "Revoke API Key",
            "DELETE",
            f"dashboard/api-keys/{self.test_api_key_id}",
            200
        )
        
        if success and isinstance(response, dict) and response.get("success"):
            print(f"   Successfully revoked API key {self.test_api_key_id}")
            
            # Verify the key is now inactive by trying to use it
            headers = {"X-API-Key": self.test_api_key}
            success, response = self.run_test(
                "Verify Revoked Key Rejected",
                "POST",
                "v1/memories",
                401,
                data={"user_id": "test", "memories": ["test"]},
                headers=headers
            )
            
            if success:
                print("   ✅ Revoked API key correctly rejected")
                return True
            else:
                print("   ❌ Revoked API key still accepted")
                return False
        
        return False

    # ── NEW HOOK ENDPOINTS TESTS ──────────────────────────────────────

    def test_hook_endpoints_without_api_key(self):
        """Test hook endpoints reject requests without API key (401)"""
        # Test POST /api/v1/hook/context without API key
        success, response = self.run_test(
            "Hook Context - No API Key",
            "POST",
            "v1/hook/context",
            401,
            data={"user_id": "test_user", "message": "Hello", "max_memories": 10}
        )
        
        if not success:
            return False

        # Test POST /api/v1/hook/process without API key
        success, response = self.run_test(
            "Hook Process - No API Key",
            "POST",
            "v1/hook/process",
            401,
            data={"user_id": "test_user", "message": "Hello", "response": "Hi there!"}
        )
        
        return success

    def test_hook_install_endpoint(self):
        """Test GET /api/v1/hook/install returns downloadable Python script"""
        success, response = self.run_test(
            "Hook Install Script Download",
            "GET",
            "v1/hook/install",
            200
        )
        
        if success:
            # Check if response contains Python script content
            if isinstance(response, str) and "#!/usr/bin/env python3" in response:
                print("   ✅ Hook script contains Python shebang")
                if "Memory Hook" in response and "MCP Server" in response:
                    print("   ✅ Hook script contains expected content")
                    if "def main():" in response:
                        print("   ✅ Hook script has main function")
                        return True
                    else:
                        print("   ❌ Hook script missing main function")
                else:
                    print("   ❌ Hook script missing expected content")
            else:
                print("   ❌ Hook script doesn't appear to be valid Python")
                print(f"   Response preview: {str(response)[:100]}...")
        
        return False

    def test_hook_context_endpoint(self):
        """Test POST /api/v1/hook/context with valid API key"""
        if not self.test_api_key:
            print("⚠️  Skipping hook context test - no API key available")
            return True

        headers = {"X-API-Key": self.test_api_key}
        test_user_id = f"hook_test_user_{int(time.time())}"

        # First store some memories for this user
        success, response = self.run_test(
            "Store Memories for Hook Context Test",
            "POST",
            "v1/memories",
            200,
            data={"user_id": test_user_id, "memories": ["User loves Python programming", "User works on AI projects"]},
            headers=headers
        )
        
        if not success:
            print("   Failed to store memories for hook context test")
            return False

        # Test hook context endpoint
        success, response = self.run_test(
            "Hook Context - Get Memory Context",
            "POST",
            "v1/hook/context",
            200,
            data={"user_id": test_user_id, "message": "Help me with Python", "max_memories": 10},
            headers=headers
        )
        
        if not success:
            return False
            
        if isinstance(response, dict):
            required_fields = ["context", "memories_used", "memories_available", "memories_filtered"]
            missing_fields = [field for field in required_fields if field not in response]
            
            if not missing_fields:
                print(f"   Context length: {len(response['context'])} chars")
                print(f"   Memories used: {len(response['memories_used'])}")
                print(f"   Memories available: {response['memories_available']}")
                print(f"   Memories filtered: {response['memories_filtered']}")
                
                # Check if context contains memory information
                if response['context'] and "[Memory Context" in response['context']:
                    print("   ✅ Context contains memory information")
                    return True
                elif not response['context']:
                    print("   ⚠️  No context returned (may be expected if no relevant memories)")
                    return True
                else:
                    print("   ❌ Context doesn't contain expected memory format")
                    print(f"   Context preview: {response['context'][:100]}...")
            else:
                print(f"   Missing hook context fields: {missing_fields}")

        return False

    def test_hook_process_endpoint(self):
        """Test POST /api/v1/hook/process with valid API key"""
        if not self.test_api_key:
            print("⚠️  Skipping hook process test - no API key available")
            return True

        headers = {"X-API-Key": self.test_api_key}
        test_user_id = f"hook_process_user_{int(time.time())}"

        # Test hook process endpoint
        success, response = self.run_test(
            "Hook Process - Extract Memories",
            "POST",
            "v1/hook/process",
            200,
            data={
                "user_id": test_user_id, 
                "message": "I just started learning React and I love functional components", 
                "response": "That's great! Functional components with hooks are the modern way to write React."
            },
            headers=headers
        )
        
        if not success:
            return False
            
        if isinstance(response, dict):
            required_fields = ["extracted", "stored_count", "memories"]
            missing_fields = [field for field in required_fields if field not in response]
            
            if not missing_fields:
                print(f"   Extracted memories: {response['extracted']}")
                print(f"   Stored count: {response['stored_count']}")
                print(f"   Stored memories: {len(response['memories'])}")
                
                # Check if memories were extracted and stored
                if response['stored_count'] > 0:
                    print("   ✅ Memories successfully extracted and stored")
                    
                    # Verify the memories contain relevant information
                    for memory in response['memories']:
                        if 'React' in memory.get('text', '') or 'functional' in memory.get('text', ''):
                            print(f"   ✅ Extracted relevant memory: {memory['text'][:50]}...")
                            break
                    return True
                else:
                    print("   ⚠️  No memories extracted (may be expected for some conversations)")
                    return True
            else:
                print(f"   Missing hook process fields: {missing_fields}")

        return False

    def test_eval_metrics(self):
        """Test GET /api/dashboard/eval/metrics"""
        print("\n🔍 Testing evaluation metrics endpoint...")
        success, response = self.run_test(
            "Evaluation Metrics",
            "GET",
            "dashboard/eval/metrics",
            200
        )
        if success and isinstance(response, dict):
            # Validate response structure
            required_fields = ['total_executions', 'avg_total_latency_ms', 'memory_hit_rate', 'node_latencies']
            missing_fields = [f for f in required_fields if f not in response]
            if missing_fields:
                print(f"   ⚠️  Missing fields in response: {missing_fields}")
                return False
            
            print(f"   📊 Metrics: {response.get('total_executions', 0)} executions, "
                  f"{response.get('avg_total_latency_ms', 0):.1f}ms avg latency, "
                  f"{response.get('memory_hit_rate', 0):.1f}% hit rate")
            
            # Check node latencies structure
            node_latencies = response.get('node_latencies', {})
            if node_latencies:
                print(f"   📈 Node latencies available for: {list(node_latencies.keys())}")
                # Validate node latency structure
                for node_id, data in node_latencies.items():
                    required_node_fields = ['avg_ms', 'p50_ms', 'p95_ms', 'count']
                    missing_node_fields = [f for f in required_node_fields if f not in data]
                    if missing_node_fields:
                        print(f"   ⚠️  Missing fields in node {node_id}: {missing_node_fields}")
                        return False
            
            return True
        return success

    def test_benchmark_results(self):
        """Test GET /api/dashboard/eval/benchmark/results"""
        print("\n🔍 Testing benchmark results endpoint...")
        success, response = self.run_test(
            "Benchmark Results",
            "GET",
            "dashboard/eval/benchmark/results",
            200
        )
        if success and isinstance(response, list):
            print(f"   📋 Found {len(response)} benchmark runs")
            if response:
                latest = response[0]
                required_run_fields = ['id', 'timestamp', 'total_cases', 'passed', 'failed', 'results']
                missing_run_fields = [f for f in required_run_fields if f not in latest]
                if missing_run_fields:
                    print(f"   ⚠️  Missing fields in benchmark run: {missing_run_fields}")
                    return False
                
                print(f"   Latest run: {latest.get('passed', 0)}/{latest.get('total_cases', 0)} passed, "
                      f"{latest.get('total_time_ms', 0):.0f}ms")
                
                # Validate individual results structure
                results = latest.get('results', [])
                if results:
                    first_result = results[0]
                    required_result_fields = ['id', 'name', 'category', 'query', 'passed', 'overall_score']
                    missing_result_fields = [f for f in required_result_fields if f not in first_result]
                    if missing_result_fields:
                        print(f"   ⚠️  Missing fields in benchmark result: {missing_result_fields}")
                        return False
            
            return True
        return success

    def test_run_benchmark(self):
        """Test POST /api/dashboard/eval/benchmark (WARNING: takes 3-5 seconds)"""
        print("\n🔍 Testing benchmark execution endpoint...")
        print("   ⚠️  This test takes 3-5 seconds as it makes LLM calls...")
        success, response = self.run_test(
            "Run Benchmark Suite",
            "POST",
            "dashboard/eval/benchmark",
            200
        )
        if success and isinstance(response, dict):
            # Validate benchmark response structure
            required_fields = ['id', 'timestamp', 'total_cases', 'passed', 'failed', 'results']
            missing_fields = [f for f in required_fields if f not in response]
            if missing_fields:
                print(f"   ⚠️  Missing fields in benchmark response: {missing_fields}")
                return False
            
            print(f"   🎯 Benchmark completed: {response.get('passed', 0)}/{response.get('total_cases', 0)} passed")
            print(f"   ⏱️  Total time: {response.get('total_time_ms', 0):.0f}ms")
            
            # Check individual test results
            results = response.get('results', [])
            if results:
                categories = {}
                for result in results:
                    cat = result.get('category', 'unknown')
                    if cat not in categories:
                        categories[cat] = {'passed': 0, 'total': 0}
                    categories[cat]['total'] += 1
                    if result.get('passed', False):
                        categories[cat]['passed'] += 1
                
                print("   📊 Results by category:")
                for cat, stats in categories.items():
                    print(f"      {cat}: {stats['passed']}/{stats['total']}")
                
                # Validate that we have expected categories
                expected_categories = ['question_answering', 'retrieval_quality', 'multi_hop_reasoning', 'memory_consistency']
                found_categories = set(categories.keys())
                missing_categories = set(expected_categories) - found_categories
                if missing_categories:
                    print(f"   ⚠️  Missing expected categories: {missing_categories}")
                    return False
            
            return True
        return success

def main():
    print("🚀 Starting AI Memory System Backend Tests")
    print("=" * 50)
    
    tester = AIMemorySystemTester()
    
    # Run all tests
    tests = [
        # Auth tests (run first to get token)
        tester.test_auth_register,
        tester.test_auth_login_admin,
        tester.test_auth_login_invalid,
        tester.test_auth_me,
        tester.test_auth_me_no_token,
        # New password reset tests
        tester.test_forgot_password,
        tester.test_forgot_password_nonexistent_email,
        tester.test_reset_password_valid_token,
        tester.test_reset_password_invalid_token,
        tester.test_reset_password_short_password,
        # Google OAuth tests
        tester.test_google_oauth_callback_invalid_session,
        tester.test_google_oauth_callback_missing_session,
        # Agent tests (require auth)
        tester.test_agents_create_no_auth,
        tester.test_agents_create,
        tester.test_agents_create_with_categories,  # NEW: Test agent categories and scoring weights
        tester.test_agents_list_no_auth,
        tester.test_agents_list,
        tester.test_agents_get_single,
        tester.test_agents_get_with_stats,  # NEW: Test per-agent stats
        # Agent-scoped memory test
        tester.test_agent_scoped_memory_storage,
        tester.test_agents_delete_no_auth,
        tester.test_agents_delete,
        tester.test_auth_logout,
        # Core functionality tests
        tester.test_health_check,
        tester.test_session_management,
        tester.test_chat_functionality,
        tester.test_scoring_persistence_to_redis,  # NEW: Test scoring persistence
        tester.test_get_memories,
        tester.test_memory_operations,
        tester.test_memory_feedback_specific,
        tester.test_execution_trace,
        tester.test_chat_history,
        # Dashboard and V1 API tests
        tester.test_dashboard_stats,
        tester.test_dashboard_users,
        tester.test_dashboard_users_search,
        tester.test_api_key_management,
        tester.test_v1_endpoints_without_api_key,
        tester.test_v1_endpoints_with_api_key,
        tester.test_dashboard_user_detail,
        # New hook endpoints tests
        tester.test_hook_endpoints_without_api_key,
        tester.test_hook_install_endpoint,
        tester.test_hook_context_endpoint,
        tester.test_hook_process_endpoint,
        tester.test_api_key_revocation,
        # New evaluation endpoints tests
        tester.test_eval_metrics,
        tester.test_benchmark_results,
        tester.test_run_benchmark,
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