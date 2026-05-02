import os
import sys
from unittest.mock import MagicMock, patch

# Add the project root to sys.path
sys.path.append(os.getcwd())

# Mock pinecone to avoid orjson dependency issue
sys.modules['pinecone'] = MagicMock()
sys.modules['pinecone_storage'] = MagicMock()

from chat_controller import ChatController

def test_advanced_features():
    print("--- Testing Advanced Chatbot Features ---")
    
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
    
    # 1. Test Irrelevant Message (Store)
    print("\nTest 1: Irrelevant message (Store)")
    controller._detect_intent_with_ai = MagicMock(return_value=("irrelevant", {"total_tokens": 10}))
    response = controller.chat(client_id="test_store", user_id="user_1", message="What is the weather?", client_info={"platform": "shopify"})
    print(f"Response: {ascii(response.get('answer'))}")
    if "store's products" in response.get('answer'):
        print("[SUCCESS] Correct store-specific irrelevant message")

    # 2. Test Consecutive Irrelevant Messages (Handoff Trigger)
    print("\nTest 2: Consecutive irrelevant messages (Handoff trigger)")
    # Mock history with 2 previous irrelevant responses
    memory_mock.get_user_context.return_value["recent_messages"] = [
        {"role": "user", "content": "hello?"},
        {"role": "assistant", "content": "I'm specialized in helping with our store's products..."},
        {"role": "user", "content": "what time is it?"},
        {"role": "assistant", "content": "I'm specialized in helping with our store's products..."}
    ]
    response = controller.chat(client_id="test_store", user_id="user_1", message="where is paris?", client_info={"platform": "shopify"})
    print(f"Response: {ascii(response.get('answer'))}")
    if "human agent" in response.get('answer'):
        print("[SUCCESS] Handoff suggested after 3 consecutive failures")

    # 3. Test Irrelevant Message (Courses)
    print("\nTest 3: Irrelevant message (Courses)")
    memory_mock.get_user_context.return_value["recent_messages"] = []
    response = controller.chat(client_id="test_course", user_id="user_2", message="Hi", client_info={"platform": "education"})
    print(f"Response: {ascii(response.get('answer'))}")
    if "course details" in response.get('answer'):
        print("[SUCCESS] Correct course-specific irrelevant message")

    # 4. Test Spam
    print("\nTest 4: Spam message")
    controller._detect_intent_with_ai = MagicMock(return_value=("spam", {"total_tokens": 10}))
    response = controller.chat(client_id="test_store", user_id="user_1", message="FREE MONEY HERE LINK", client_info={"platform": "shopify"})
    print(f"Response is_empty: {response.get('is_empty')}")
    if response.get('is_empty') == True:
        print("[SUCCESS] Spam returned empty response")

if __name__ == "__main__":
    test_advanced_features()
