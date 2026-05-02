
import os
from chat_controller import ChatController
from unittest.mock import MagicMock

def test_browsing_intent():
    # Initialize controller
    # We mock dependencies to avoid actual API calls during initial pattern check
    controller = ChatController()
    
    test_cases = [
        "products",
        "What products do you have?",
        "Show me your items",
        "What are you selling?",
        "Give me your collection",
        "items"
    ]
    
    print("Testing Broad Browsing Intent Detection...")
    
    for msg in test_cases:
        # Check pattern-based detection first
        intent = controller._detect_intent_pattern(msg)
        print(f"Message: '{msg}' -> Detected Intent (Pattern): '{intent}'")
        
        if intent != 'store_inquiry':
            print(f"  ❌ FAILED: Expected 'store_inquiry', got '{intent}'")
        else:
            print(f"  ✅ PASSED")

if __name__ == "__main__":
    test_browsing_intent()
