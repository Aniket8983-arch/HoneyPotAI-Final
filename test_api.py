"""
Test script for Agentic Honey-Pot API
Run: python test_api.py
"""

import requests
import json
import time

# Configuration
BASE_URL = "http://localhost:8000"
API_KEY = "your-secret-api-key"

def test_health():
    """Test health endpoint"""
    print("\n🔍 Testing Health Endpoint...")
    response = requests.get(f"{BASE_URL}/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    assert response.status_code == 200
    print("✅ Health check passed!")

def test_honeypot_single_message():
    """Test honeypot with a single scam message"""
    print("\n🔍 Testing Honeypot (Single Message)...")
    
    payload = {
        "sessionId": "test-session-001",
        "message": {
            "sender": "scammer",
            "text": "URGENT! Your bank account will be blocked in 24 hours. Click here to verify: http://bank-verify.fake/update",
            "timestamp": int(time.time() * 1000)
        },
        "conversationHistory": [],
        "metadata": {
            "channel": "SMS",
            "language": "English",
            "locale": "IN"
        }
    }
    
    response = requests.post(
        f"{BASE_URL}/api/honeypot",
        json=payload,
        headers={
            "Content-Type": "application/json",
            "x-api-key": API_KEY
        }
    )
    
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    assert response.status_code == 200
    assert response.json()["status"] == "success"
    print("✅ Single message test passed!")
    
    return response.json()

def test_honeypot_multi_turn():
    """Test honeypot with multi-turn conversation"""
    print("\n🔍 Testing Honeypot (Multi-turn Conversation)...")
    
    session_id = "test-session-002"
    conversation_history = []
    
    messages = [
        "Your bank account has suspicious activity. Verify immediately!",
        "Yes sir, share your UPI ID to secure your account.",
        "I am from SBI customer care. Share your PIN to verify.",
        "Sir, this is urgent. Your money will be lost if you don't act now!"
    ]
    
    for i, msg_text in enumerate(messages):
        print(f"\n  📤 Message {i+1}: {msg_text[:50]}...")
        
        payload = {
            "sessionId": session_id,
            "message": {
                "sender": "scammer",
                "text": msg_text,
                "timestamp": int(time.time() * 1000)
            },
            "conversationHistory": conversation_history,
            "metadata": {
                "channel": "SMS",
                "language": "English",
                "locale": "IN"
            }
        }
        
        response = requests.post(
            f"{BASE_URL}/api/honeypot",
            json=payload,
            headers={
                "Content-Type": "application/json",
                "x-api-key": API_KEY
            }
        )
        
        data = response.json()
        print(f"  📥 Agent: {data['reply']}")
        
        # Add to history
        conversation_history.append({
            "sender": "scammer",
            "text": msg_text,
            "timestamp": int(time.time() * 1000)
        })
        conversation_history.append({
            "sender": "user",
            "text": data['reply'],
            "timestamp": int(time.time() * 1000)
        })
        
        time.sleep(0.5)
    
    print("\n✅ Multi-turn conversation test passed!")
    return session_id

def test_session_status(session_id):
    """Test session status endpoint"""
    print(f"\n🔍 Testing Session Status for: {session_id}...")
    
    response = requests.get(
        f"{BASE_URL}/api/session/{session_id}",
        headers={"x-api-key": API_KEY}
    )
    
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    assert response.status_code == 200
    print("✅ Session status test passed!")

def test_unauthorized():
    """Test that unauthorized requests are rejected"""
    print("\n🔍 Testing Unauthorized Access...")
    
    payload = {
        "sessionId": "test-session-003",
        "message": {
            "sender": "scammer",
            "text": "Test message",
            "timestamp": int(time.time() * 1000)
        },
        "conversationHistory": []
    }
    
    # Without API key
    response = requests.post(
        f"{BASE_URL}/api/honeypot",
        json=payload,
        headers={"Content-Type": "application/json"}
    )
    
    print(f"Status (no API key): {response.status_code}")
    assert response.status_code == 422 or response.status_code == 401
    
    # With wrong API key
    response = requests.post(
        f"{BASE_URL}/api/honeypot",
        json=payload,
        headers={
            "Content-Type": "application/json",
            "x-api-key": "wrong-key"
        }
    )
    
    print(f"Status (wrong API key): {response.status_code}")
    assert response.status_code == 401
    print("✅ Unauthorized access test passed!")

def run_all_tests():
    """Run all tests"""
    print("=" * 60)
    print("🍯 AGENTIC HONEY-POT API TEST SUITE")
    print("=" * 60)
    
    try:
        test_health()
        test_honeypot_single_message()
        session_id = test_honeypot_multi_turn()
        test_session_status(session_id)
        test_unauthorized()
        
        print("\n" + "=" * 60)
        print("✅ ALL TESTS PASSED!")
        print("=" * 60)
        
    except requests.exceptions.ConnectionError:
        print("\n❌ ERROR: Could not connect to API")
        print("Make sure the server is running: python app.py")
    except AssertionError as e:
        print(f"\n❌ TEST FAILED: {e}")
    except Exception as e:
        print(f"\n❌ ERROR: {e}")

if __name__ == "__main__":
    run_all_tests()
