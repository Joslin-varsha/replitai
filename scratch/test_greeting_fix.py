
import sys
import os
sys.path.append('.')
from chat_controller import ChatController
from unittest.mock import MagicMock

def test_greeting_no_order_id():
    print("Testing Greeting vs Order ID Collision...")
    controller = ChatController()
    
    # Test case 1: "hello" should NOT be an order ID
    msg1 = "hello"
    # We check the condition: len >= 5 and ' ' not in and any(isdigit())
    order_id1 = controller._extract_order_id(msg1)
    
    # Check the "guess" logic explicitly
    if not order_id1 and len(msg1.strip()) >= 5 and ' ' not in msg1.strip() and any(c.isdigit() for c in msg1):
        order_id1 = msg1.strip()
    
    print(f"Message: '{msg1}' -> Extracted ID: '{order_id1}'")
    if order_id1 == "hello":
        print("  ❌ FAILED: 'hello' was caught as an ID!")
    else:
        print("  ✅ PASSED: 'hello' was correctly ignored.")

    # Test case 2: "order123" SHOULD be an order ID
    msg2 = "order123"
    order_id2 = controller._extract_order_id(msg2)
    if not order_id2 and len(msg2.strip()) >= 5 and ' ' not in msg2.strip() and any(c.isdigit() for c in msg2):
        order_id2 = msg2.strip()
        
    print(f"Message: '{msg2}' -> Extracted ID: '{order_id2}'")
    if order_id2:
        print("  ✅ PASSED: 'order123' was correctly caught.")
    else:
        print("  ❌ FAILED: 'order123' was missed!")

    # Test case 3: "12345" SHOULD be an order ID
    msg3 = "12345"
    order_id3 = controller._extract_order_id(msg3)
    if not order_id3 and len(msg3.strip()) >= 5 and ' ' not in msg3.strip() and any(c.isdigit() for c in msg3):
        order_id3 = msg3.strip()
    
    print(f"Message: '{msg3}' -> Extracted ID: '{order_id3}'")
    if order_id3 == "12345":
        print("  ✅ PASSED: '12345' was correctly caught.")
    else:
        print("  ❌ FAILED: '12345' was missed!")

if __name__ == "__main__":
    test_greeting_no_order_id()
