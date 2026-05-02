import os
import sys
from unittest.mock import MagicMock, patch

# Add the project root to sys.path
sys.path.append(os.getcwd())

# Mock pinecone and storage to avoid environment dependency
sys.modules['pinecone'] = MagicMock()
sys.modules['pinecone_storage'] = MagicMock()

from chat_controller import ChatController

def test_not_found_handoff_flow():
    print("--- Testing 'No Products Found' Handoff Flow ---")
    
    # Mock memory
    memory_mock = MagicMock()
    # Initial context
    memory_mock.get_user_context.return_value = {
        "conversation_id": "test_not_found",
        "recent_messages": [],
        "last_intent": None
    }
    memory_mock.get_pending_products.return_value = None

    # Initialize controller
    controller = ChatController()
    controller.memory = memory_mock
    
    # --- TURN 1: Search for nothing ---
    print("\nTurn 1: Search for non-existent product")
    # Mock RAG to return "not found"
    with patch.object(ChatController, '_process_with_rag') as mock_rag:
        mock_rag.return_value = {
            "answer": "❌ Sorry, we don't have that product in our store right now.",
            "sources": [],
            "usage": {"total_tokens": 50}
        }
        
        response = controller.chat(
            client_id="test_store", 
            user_id="user_1", 
            message="search for flying cars", 
            client_info={"platform": "shopify"}
        )
        
        print(f"Response: {ascii(response.get('answer'))}")
        if "human agent" in response.get('answer'):
            print("[SUCCESS] Handoff offer included in 'not found' response")
        
        # Verify state update was called
        # update_conversation_summary(conversation_id, summary, last_intent, client_id)
        memory_mock.update_conversation_summary.assert_called_with("test_not_found", None, "waiting_for_not_found_handoff", client_id="test_store")

    # --- TURN 2: Say YES ---
    print("\nTurn 2: User says YES")
    # Update mock context for Turn 2
    memory_mock.get_user_context.return_value = {
        "conversation_id": "test_not_found",
        "recent_messages": [{"role": "assistant", "content": "...human agent...?"}],
        "last_intent": "waiting_for_not_found_handoff"
    }
    
    response = controller.chat(
        client_id="test_store", 
        user_id="user_1", 
        message="Yes please", 
        client_info={"platform": "shopify"}
    )
    
    print(f"Response: {ascii(response.get('answer'))}")
    print(f"Handoff flag: {response.get('handoff_to_agent')}")
    if response.get('handoff_to_agent') == True and "customer service team" in response.get('answer'):
        print("[SUCCESS] Successfully triggered human handoff")

    # --- TURN 3: Say NO ---
    print("\nTurn 3: User says NO")
    # Reset mock for Turn 3 (fresh state)
    memory_mock.get_user_context.return_value = {
        "conversation_id": "test_not_found",
        "recent_messages": [{"role": "assistant", "content": "...human agent...?"}],
        "last_intent": "waiting_for_not_found_handoff"
    }
    
    response = controller.chat(
        client_id="test_store", 
        user_id="user_1", 
        message="No thanks", 
        client_info={"platform": "shopify"}
    )
    
    print(f"Response: {ascii(response.get('answer'))}")
    if response.get('handoff_to_agent') != True and "else can I help" in response.get('answer'):
        print("[SUCCESS] Successfully continued with AI after user said NO")

if __name__ == "__main__":
    test_not_found_handoff_flow()
