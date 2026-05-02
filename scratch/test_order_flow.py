
import json
import os
from chat_controller import ChatController
from unittest.mock import MagicMock, patch

def test_long_invalid_id_persistence():
    controller = ChatController()
    client_id = "test_client"
    user_id = "user_123"
    
    # Mock memory and config
    controller.memory.get_user_context = MagicMock(return_value={
        "conversation_id": 1,
        "recent_messages": [],
        "last_intent": "waiting_for_order_id"
    })
    controller.memory.add_message = MagicMock()
    controller.memory.update_conversation_summary = MagicMock()
    controller.memory.get_pending_products = MagicMock(return_value=[])
    controller._get_merged_config = MagicMock(return_value={
        "platform": "shopify",
        "ai_model": "openai"
    })
    
    # Simulate providing a LONG INVALID Order ID
    print("User provides LONG INVALID Order ID '6941707534566'")
    with patch.object(controller, '_handle_order_tracking') as mock_handle:
        mock_handle.return_value = {"answer": "❌ Order #6941707534566 not found on Shopify."}
        
        response = controller.chat(client_id, user_id, "6941707534566")
        print(f"Bot response: {response['answer']}")
        
        # Verify state was NOT cleared
        calls = controller.memory.update_conversation_summary.call_args_list
        state_cleared = any(call.args[1] is None and call.args[2] is None for call in calls)
        print(f"State cleared: {state_cleared}")
        
    # Simulate providing the CORRECT ID next
    print("\nUser provides CORRECT Order ID '111222333'")
    with patch.object(controller, '_handle_order_tracking') as mock_handle:
        mock_handle.return_value = {"answer": "✅ Order #111222333 found! Status: Processing"}
        
        response = controller.chat(client_id, user_id, "111222333")
        print(f"Bot response: {response['answer']}")
        
        # Verify state WAS cleared
        calls = controller.memory.update_conversation_summary.call_args_list
        state_cleared = any(call.args[1] is None and call.args[2] is None for call in calls)
        print(f"State cleared (final): {state_cleared}")

if __name__ == "__main__":
    test_long_invalid_id_persistence()
