
import json
import os
from chat_controller import ChatController
from unittest.mock import MagicMock, patch

def test_history_pollution_fix():
    controller = ChatController()
    client_id = "test_client"
    user_id = "user_123"
    
    # 1. Setup history with an old Order ID in metadata
    history = [
        {"role": "user", "content": "track order 6941707534566"},
        {"role": "assistant", "content": "✅ Order #6941707534566 found!", "metadata": {"order_id": "6941707534566"}}
    ]
    
    # 2. Test a new request: "i want to track my order"
    message = "i want to track my order"
    print(f"Testing new request: '{message}'")
    
    order_id = controller._extract_order_id(message, history=history)
    print(f"Extracted Order ID (should be None): {order_id}")
    
    # 3. Test a follow-up: "status?"
    message_followup = "status?"
    print(f"\nTesting follow-up: '{message_followup}'")
    
    order_id_followup = controller._extract_order_id(message_followup, history=history)
    print(f"Extracted Order ID (should be 6941707534566): {order_id_followup}")

if __name__ == "__main__":
    test_history_pollution_fix()
