import sys
import os
import json
from unittest.mock import MagicMock, patch

# Add current directory to path
sys.path.append(os.getcwd())

from chat_controller import ChatController

def verify_intent_logic():
    print("Verifying Chat Logic Fixes...")
    controller = ChatController()
    
    # Mock dependencies
    controller.memory = MagicMock()
    controller.config_manager = MagicMock()
    
    client_id = "shopify_store_1"
    user_id = "user_123"
    conversation_id = 1
    
    # Mock context
    controller.memory.get_user_context.return_value = {
        "conversation_id": conversation_id,
        "last_intent": None
    }
    
    # --- TEST CASE 1: The "Selection Trap" Fix ---
    print("\n1. Testing Selection Trap Fix (Long ID after product search)...")
    
    # Simulate pending products in memory
    controller.memory.get_pending_products.return_value = [{"title": "Product A"}, {"title": "Product B"}]
    
    # Message is a long order ID (1017)
    message = "1017"
    
    # Since it's > 9, _handle_product_selection should now return None
    # and let the flow continue to intent detection
    with patch.object(controller, '_detect_intent_with_ai') as mock_detect:
        mock_detect.return_value = ("searching_order", {"total_cost": 0})
        
        with patch.object(controller, '_handle_order_tracking') as mock_track:
            mock_track.return_value = {"answer": "Order found!"}
            
            result = controller.chat(client_id, user_id, message)
            
            print(f"Result Answer: {result.get('answer')}")
            if "Order found!" in result.get('answer'):
                print("✅ SUCCESS: Long ID was handled by tracking logic, not selection trap.")
            else:
                print("❌ FAILURE: Selection trap still caught the ID.")

    # --- TEST CASE 2: State Clearing ---
    print("\n2. Testing State Clearing on new intent...")
    
    # Reset mocks
    controller.memory.get_pending_products.return_value = [{"title": "Product A"}]
    controller.memory.clear_pending_products = MagicMock()
    
    with patch.object(controller, '_detect_intent_with_ai') as mock_detect:
        mock_detect.return_value = ("searching_products", {"total_cost": 0})
        
        # We need to reach the intent detection block
        with patch.object(controller, '_process_intent') as mock_process:
            mock_process.return_value = {"answer": "Searching..."}
            
            controller.chat(client_id, user_id, "New search")
            
            # Check if clear_pending_products was called
            if controller.memory.clear_pending_products.called:
                print("✅ SUCCESS: Pending products cleared when new search intent detected.")
            else:
                print("❌ FAILURE: State not cleared.")

if __name__ == "__main__":
    verify_intent_logic()
