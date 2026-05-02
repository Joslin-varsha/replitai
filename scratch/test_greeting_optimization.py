import os
import sys
from unittest.mock import MagicMock, patch

# Add the project root to sys.path
sys.path.append(os.getcwd())

# Mock pinecone to avoid orjson dependency issue
sys.modules['pinecone'] = MagicMock()
sys.modules['pinecone_storage'] = MagicMock()

from chat_controller import ChatController

def test_greeting_optimization():
    print("--- Testing Greeting Optimization ---")
    
    # Mock dependencies
    memory_mock = MagicMock()
    memory_mock.get_user_context.return_value = {
        "conversation_id": "test_conv",
        "recent_messages": []
    }
    memory_mock.get_pending_products.return_value = None

    # Initialize controller
    controller = ChatController()
    controller.memory = memory_mock
    
    # We want to verify that _detect_intent_with_ai is NOT called for "hi"
    controller._detect_intent_with_ai = MagicMock()
    
    # Mock _get_greeting_response
    controller._get_greeting_response = MagicMock(return_value="Hello! How can I help you today?")

    # Case 1: Simple "hi" (First time)
    print("\nCase 1: User says 'hi' (First time)")
    response = controller.chat(client_id="test_client", user_id="test_user", message="hi")
    print(f"Response answer: {repr(response.get('answer'))}, is_empty: {response.get('is_empty')}")

    # Case 2: Simple "hi" (Repeat)
    print("\nCase 2: User says 'hi' (Repeat)")
    memory_mock.get_user_context.return_value["recent_messages"] = [{"role": "user", "content": "hi"}]
    response = controller.chat(client_id="test_client", user_id="test_user", message="hi")
    
    if response.get("is_empty") and response.get("answer") == "":
        print("[SUCCESS] Duplicate message returned empty response")
    else:
        print("[FAILED] Duplicate message did NOT return empty response")
    print(f"Response answer: {repr(response.get('answer'))}, is_empty: {response.get('is_empty')}")

    # Case 3: Junk message "x"
    print("\nCase 3: User says 'x' (Junk)")
    memory_mock.get_user_context.return_value["recent_messages"] = []
    response = controller.chat(client_id="test_client", user_id="test_user", message="x")
    
    if response.get("is_empty") and response.get("answer") == "":
        print("[SUCCESS] Junk message returned empty response")
    else:
        print("[FAILED] Junk message did NOT return empty response")
    print(f"Response answer: {repr(response.get('answer'))}, is_empty: {response.get('is_empty')}")

if __name__ == "__main__":
    test_greeting_optimization()
