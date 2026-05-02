import sys
import os
import json
from unittest.mock import MagicMock

# Add current directory to path
sys.path.append(os.getcwd())

from chat_controller import ChatController

def test_order_id_priority():
    print("Testing Order ID Priority over Product Selection...")
    
    controller = ChatController()
    
    # Mock Memory
    mock_memory = MagicMock()
    controller.memory = mock_memory
    
    # 1. Setup context with "waiting_for_order_id" and some pending products
    client_id = "shopify_store_1"
    user_id = "123"
    conversation_id = 1
    
    mock_memory.get_user_context.return_value = {
        "conversation_id": conversation_id,
        "last_intent": "waiting_for_order_id"
    }
    
    # Setup pending products (as if a search happened before)
    mock_memory.get_pending_products.return_value = [
        {"id": "p1", "title": "Product 1"},
        {"id": "p2", "title": "Product 2"},
        {"id": "p3", "title": "Product 3"}
    ]
    
    # Mock ClientManager to return a shopify client
    import client_manager
    mock_manager = MagicMock()
    client_manager.ClientManager = MagicMock(return_value=mock_manager)
    mock_manager.get_client.return_value = {
        "platform": "shopify",
        "platform_credentials": {"store_url": "test", "access_token": "test"}
    }
    
    # Mock Shopify Adapter
    import ecommerce_adapter
    mock_adapter = MagicMock()
    mock_adapter.get_order.return_value = {
        "id": "01010203020102",
        "status": "paid",
        "total": "99.99"
    }
    ecommerce_adapter.get_adapter = MagicMock(return_value=mock_adapter)
    
    # Test message: A long numeric ID like the user provided
    message = "01010203020102"
    
    print(f"User Message: {message}")
    result = controller.chat(client_id, user_id, message)
    
    print(f"Result Answer: {result.get('answer')}")
    
    if "Order #01010203020102 found" in result.get('answer', ''):
        print("✅ SUCCESS: Order ID prioritized over product selection!")
    elif "Invalid selection" in result.get('answer', ''):
        print("❌ FAILURE: Product selection still took priority!")
    else:
        print("❓ Unexpected result result")

if __name__ == "__main__":
    try:
        test_order_id_priority()
    except Exception as e:
        print(f"Test crashed: {e}")
        import traceback
        traceback.print_exc()
