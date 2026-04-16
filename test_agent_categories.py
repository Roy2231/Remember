#!/usr/bin/env python3
import requests
import sys
import json
import time

class AgentCategoryTester:
    def __init__(self, base_url="https://memory-tracer.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.auth_token = None
        self.test_agent_ids = []

    def login_admin(self):
        """Login as admin to get auth token"""
        response = requests.post(f"{self.api_url}/auth/login", json={
            "email": "admin@example.com",
            "password": "admin123"
        })
        
        if response.status_code == 200:
            data = response.json()
            self.auth_token = data.get('token')
            print(f"✅ Logged in as admin, token: {self.auth_token[:20]}...")
            return True
        else:
            print(f"❌ Admin login failed: {response.status_code} - {response.text}")
            return False

    def test_agent_categories(self):
        """Test creating agents with different categories"""
        if not self.auth_token:
            print("❌ No auth token available")
            return False

        categories = ["sales", "customer_chatbot", "education", "research", "general"]
        expected_weights = {
            "sales": {"relevance_weight": 0.35, "recency_weight": 0.30, "frequency_weight": 0.20, "feedback_weight": 0.15},
            "customer_chatbot": {"relevance_weight": 0.45, "recency_weight": 0.20, "frequency_weight": 0.15, "feedback_weight": 0.20},
            "education": {"relevance_weight": 0.40, "recency_weight": 0.15, "frequency_weight": 0.30, "feedback_weight": 0.15},
            "research": {"relevance_weight": 0.50, "recency_weight": 0.15, "frequency_weight": 0.20, "feedback_weight": 0.15},
            "general": {"relevance_weight": 0.40, "recency_weight": 0.25, "frequency_weight": 0.20, "feedback_weight": 0.15},
        }

        headers = {'Authorization': f'Bearer {self.auth_token}', 'Content-Type': 'application/json'}
        
        for category in categories:
            print(f"\n🔍 Testing {category} category...")
            
            agent_data = {
                "name": f"Test {category.title()} Agent {int(time.time())}",
                "description": f"Test agent for {category} category",
                "category": category
            }
            
            response = requests.post(f"{self.api_url}/agents", json=agent_data, headers=headers)
            
            if response.status_code != 200:
                print(f"❌ Failed to create {category} agent: {response.status_code} - {response.text}")
                return False
            
            data = response.json()
            agent_id = data.get('id')
            self.test_agent_ids.append(agent_id)
            
            # Check category
            if data.get('category') != category:
                print(f"❌ Category mismatch: expected {category}, got {data.get('category')}")
                return False
            
            # Check scoring weights
            scoring_weights = data.get('scoring_weights', {})
            expected = expected_weights[category]
            
            for weight_key, expected_value in expected.items():
                actual_value = scoring_weights.get(weight_key)
                if actual_value != expected_value:
                    print(f"❌ Scoring weight mismatch for {category}.{weight_key}: expected {expected_value}, got {actual_value}")
                    return False
            
            print(f"✅ {category.title()} agent created with correct category and scoring weights")
            print(f"   Agent ID: {agent_id}")
            print(f"   Scoring weights: {scoring_weights}")
        
        return True

    def test_agent_stats(self):
        """Test getting agent stats"""
        if not self.auth_token or not self.test_agent_ids:
            print("❌ No auth token or agent IDs available")
            return False

        headers = {'Authorization': f'Bearer {self.auth_token}'}
        agent_id = self.test_agent_ids[0]  # Use first agent
        
        print(f"\n🔍 Testing agent stats for {agent_id}...")
        
        response = requests.get(f"{self.api_url}/agents/{agent_id}", headers=headers)
        
        if response.status_code != 200:
            print(f"❌ Failed to get agent stats: {response.status_code} - {response.text}")
            return False
        
        data = response.json()
        required_fields = ["memory_count", "user_count", "avg_score", "active_memories"]
        
        for field in required_fields:
            if field not in data:
                print(f"❌ Missing field in agent stats: {field}")
                return False
        
        print(f"✅ Agent stats retrieved successfully:")
        print(f"   Memory count: {data['memory_count']}")
        print(f"   User count: {data['user_count']}")
        print(f"   Avg score: {data['avg_score']}")
        print(f"   Active memories: {data['active_memories']}")
        
        return True

    def test_custom_category(self):
        """Test creating agent with custom category"""
        if not self.auth_token:
            print("❌ No auth token available")
            return False

        headers = {'Authorization': f'Bearer {self.auth_token}', 'Content-Type': 'application/json'}
        
        print(f"\n🔍 Testing custom category...")
        
        agent_data = {
            "name": f"Custom Category Agent {int(time.time())}",
            "description": "Test agent for custom category",
            "category": "custom_analytics"
        }
        
        response = requests.post(f"{self.api_url}/agents", json=agent_data, headers=headers)
        
        if response.status_code != 200:
            print(f"❌ Failed to create custom category agent: {response.status_code} - {response.text}")
            return False
        
        data = response.json()
        
        # Custom category should default to "general" scoring weights
        if data.get('category') != "general":
            print(f"❌ Custom category should default to 'general', got: {data.get('category')}")
            return False
        
        print(f"✅ Custom category agent created (defaults to general)")
        print(f"   Category: {data.get('category')}")
        print(f"   Scoring weights: {data.get('scoring_weights')}")
        
        self.test_agent_ids.append(data.get('id'))
        return True

    def cleanup(self):
        """Delete test agents"""
        if not self.auth_token:
            return
        
        headers = {'Authorization': f'Bearer {self.auth_token}'}
        
        for agent_id in self.test_agent_ids:
            try:
                response = requests.delete(f"{self.api_url}/agents/{agent_id}", headers=headers)
                if response.status_code == 200:
                    print(f"✅ Deleted test agent {agent_id}")
                else:
                    print(f"⚠️  Failed to delete agent {agent_id}: {response.status_code}")
            except Exception as e:
                print(f"⚠️  Error deleting agent {agent_id}: {e}")

def main():
    print("🚀 Testing Agent Categories and Scoring Weights")
    print("=" * 50)
    
    tester = AgentCategoryTester()
    
    # Login first
    if not tester.login_admin():
        print("❌ Cannot proceed without admin login")
        return 1
    
    success = True
    
    # Test agent categories
    if not tester.test_agent_categories():
        success = False
    
    # Test agent stats
    if not tester.test_agent_stats():
        success = False
    
    # Test custom category
    if not tester.test_custom_category():
        success = False
    
    # Cleanup
    tester.cleanup()
    
    print("\n" + "=" * 50)
    if success:
        print("🎉 All agent category tests passed!")
        return 0
    else:
        print("❌ Some agent category tests failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())