import os
import sys
import json
from unittest.mock import MagicMock, patch

# Add the project root to sys.path
sys.path.append(os.getcwd())

# Mock pinecone to avoid orjson dependency issue
sys.modules['pinecone'] = MagicMock()
sys.modules['pinecone_storage'] = MagicMock()

from chat_controller import ChatController

def test_comparison_flow():
    print("--- Testing Multi-Product Comparison Flow ---")
    
    # Mock dependencies
    memory_mock = MagicMock()
    # Mock pending products from a previous search
    pending_products = [
        {"product": "Take The Risk Red T-Shirt", "price": "$20", "url": "https://example.com/red"},
        {"product": "Women's Custom T-Shirt", "price": "$25", "url": "https://example.com/women"},
        {"product": "Gym T-shirt", "price": "$15", "url": "https://example.com/gym"},
        {"product": "Blue Shirt", "price": "$30", "url": "https://example.com/blue"}
    ]
    
    memory_mock.get_user_context.return_value = {
        "conversation_id": "test_conv",
        "last_intent": "searching_products",
        "recent_messages": [
            {"role": "user", "content": "show t shirts"},
            {"role": "assistant", "content": "Here are some picks: 1. Red, 2. Women, 3. Gym, 4. Blue", "metadata": {"sources": pending_products}}
        ]
    }
    memory_mock.get_pending_products.return_value = pending_products

    # Initialize controller with mocks
    controller = ChatController()
    controller.memory = memory_mock
    controller._detect_intent_with_ai = MagicMock(return_value=("product_comparison", {"prompt_tokens": 0}))
    
    # Mock RAG agent to verify received message
    with patch.object(controller, '_process_with_rag') as rag_mock:
        rag_mock.return_value = {
            "success": True, 
            "answer": "Comparing Red and Women's T-Shirts...", 
            "sources": pending_products[:2]
        }
        
        # Simulate user asking to compare 1 and 2
        print("User says: 'compare 1 and 2'")
        response = controller.chat(client_id="test_client", user_id="test_user", message="compare 1 and 2")
        
        # Verify that the message sent to RAG was enriched with actual names
        called_msg = rag_mock.call_args[0][1]
        print(f"Enriched message sent to RAG: '{called_msg}'")
        
        if "Take The Risk Red T-Shirt" in called_msg and "Women's Custom T-Shirt" in called_msg:
            print("✅ SUCCESS: Comparison query was correctly enriched with product titles!")
        else:
            print("❌ FAILED: Comparison query was NOT correctly enriched.")
            print(f"Actually got: {called_msg}")

if __name__ == "__main__":
    test_comparison_flow()
