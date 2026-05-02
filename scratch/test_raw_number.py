
import json
import os
from chat_controller import ChatController
from unittest.mock import MagicMock, patch

def test_raw_number_detection():
    controller = ChatController()
    client_id = "test_client"
    user_id = "user_123"
    
    # Mock memory and config
    controller.memory.get_user_context = MagicMock(return_value={
        "conversation_id": 1,
        "recent_messages": [],
        "last_intent": None
    })
    
    # What intent does the bot detect for a raw 13-digit number?
    message = "6941707534566"
    print(f"Testing intent detection for raw number: '{message}'")
    
    # We need to simulate the OpenAI call for intent detection
    # Wait, I want to see what ACTUAL gpt-3.5-turbo would return if I could, 
    # but I'll check the logic in chat_controller first.
    
    is_tracking = controller._is_order_tracking_request(message, history=[])
    print(f"Is order tracking request (pattern): {is_tracking}")
    
    order_id = controller._extract_order_id(message, history=[])
    print(f"Extracted Order ID: {order_id}")

if __name__ == "__main__":
    test_raw_number_detection()
