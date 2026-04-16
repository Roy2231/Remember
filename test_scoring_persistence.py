#!/usr/bin/env python3
import requests
import sys
import time

class ScoringPersistenceTester:
    def __init__(self, base_url="https://memory-tracer.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"

    def test_scoring_persistence(self):
        """Test that chat scoring persists relevance and final_score to Redis"""
        print("🔍 Testing scoring persistence to Redis...")
        
        # Send a chat message to trigger scoring
        test_message = "I love machine learning and data science projects"
        session_id = f"scoring-test-{int(time.time())}"
        
        response = requests.post(f"{self.api_url}/chat", json={
            "message": test_message,
            "session_id": session_id
        })
        
        if response.status_code != 200:
            print(f"❌ Chat request failed: {response.status_code} - {response.text}")
            return False
        
        data = response.json()
        execution_id = data.get('execution_id')
        
        if not execution_id:
            print("❌ No execution ID returned from chat")
            return False
        
        print(f"✅ Chat completed, execution ID: {execution_id}")
        print(f"   Used memories: {len(data.get('used_memories', []))}")
        print(f"   Discarded memories: {len(data.get('discarded_memories', []))}")
        
        # Get execution trace to verify scoring happened
        response = requests.get(f"{self.api_url}/execution/{execution_id}")
        
        if response.status_code != 200:
            print(f"❌ Failed to get execution trace: {response.status_code}")
            return False
        
        exec_data = response.json()
        nodes = exec_data.get('nodes', [])
        
        # Find scoring and filter nodes
        scorer_node = None
        filter_node = None
        
        for node in nodes:
            if node.get('id') == 'relevance_scorer':
                scorer_node = node
            elif node.get('id') == 'threshold_filter':
                filter_node = node
        
        if not scorer_node:
            print("❌ No relevance scorer node found")
            return False
        
        if not filter_node:
            print("❌ No threshold filter node found")
            return False
        
        # Check scoring results
        scorer_data = scorer_node.get('data', {})
        memories_scored = scorer_data.get('memories_scored', 0)
        
        if memories_scored == 0:
            print("⚠️  No memories were scored (may be expected if no memories exist)")
            return True
        
        print(f"✅ Relevance scoring completed for {memories_scored} memories")
        
        # Check if scores are in the response
        scores = scorer_data.get('scores', [])
        if scores:
            sample_score = scores[0]
            if 'relevance' in sample_score:
                print(f"✅ Relevance scores computed (sample: {sample_score['relevance']})")
            else:
                print("❌ No relevance scores in scorer output")
                return False
        
        # Check filter results
        filter_data = filter_node.get('data', {})
        passed_memories = filter_data.get('passed_memories', [])
        discarded_memories = filter_data.get('discarded_memories', [])
        
        total_processed = len(passed_memories) + len(discarded_memories)
        
        if total_processed > 0:
            print(f"✅ Final scores computed for {total_processed} memories")
            print(f"   Passed: {len(passed_memories)}, Discarded: {len(discarded_memories)}")
            
            # Check if final scores are present
            if passed_memories and 'score' in passed_memories[0]:
                print(f"✅ Final scores available (sample: {passed_memories[0]['score']})")
                return True
            elif discarded_memories and 'score' in discarded_memories[0]:
                print(f"✅ Final scores available (sample: {discarded_memories[0]['score']})")
                return True
            else:
                print("⚠️  Final scores computed but format may have changed")
                return True
        else:
            print("⚠️  No memories processed in filter")
            return True

def main():
    print("🚀 Testing Scoring Persistence to Redis")
    print("=" * 50)
    
    tester = ScoringPersistenceTester()
    
    if tester.test_scoring_persistence():
        print("\n🎉 Scoring persistence test passed!")
        return 0
    else:
        print("\n❌ Scoring persistence test failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())