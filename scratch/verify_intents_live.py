
import os
import sys
from unittest.mock import MagicMock

# Add project root to sys.path
sys.path.append(os.path.abspath('.'))

# Mock external dependencies that might cause issues during local testing
sys.modules['pinecone'] = MagicMock()
sys.modules['pinecone_storage'] = MagicMock()

from chat_controller import ChatController

def test_intent(controller, message, expected_description):
    print(f"\nTESTING: \"{message}\" ({expected_description})")
    try:
        # We only want to see what intent is detected
        intent, usage = controller._detect_intent_with_ai(message)
        print(f"DETECTED INTENT: {intent}")
        return intent
    except Exception as e:
        print(f"ERROR: {e}")
        return None

def run_audit():
    controller = ChatController()
    
    test_cases = [
        ("Hi there!", "Greeting"),
        ("What do you sell?", "Store Inquiry"),
        ("Show me men's shoes", "Search by Category"),
        ("Red t-shirts under 500", "Search by Attribute"),
        ("Tell me more about the Batman shirt", "Product Details"),
        ("Is the white hoodie in stock?", "Check Availability"),
        ("362301485286 available?", "Direct ID Check"),
        ("Compare the laptop A and laptop B", "Product Comparison"),
        ("I want to buy this", "Place Order"),
        ("Where is my order?", "Order Tracking"),
        ("Track order #12345", "Direct Tracking"),
        ("I want to talk to a human", "Handover (Explicit)"),
        ("My product is broken", "Handover (Complaint)"),
        ("What's your return policy?", "General Question"),
        ("Any discounts today?", "Latest Offers"),
        ("1st one", "Confirmation/Selection"),
        ("What's the news?", "Irrelevant"),
        ("asdfghjkl", "Fallback/Gibberish")
    ]
    
    print("="*50)
    print("INTENT DETECTION AUDIT")
    print("="*50)
    
    results = []
    for msg, desc in test_cases:
        intent = test_intent(controller, msg, desc)
        results.append((msg, desc, intent))
    
    print("\n" + "="*50)
    print("SUMMARY")
    print("="*50)
    for msg, desc, intent in results:
        print(f"{desc:<20} | Message: {msg[:20]:<20} | Intent: {intent}")

if __name__ == "__main__":
    if not os.getenv("OPENAI_API_KEY"):
        print("Error: OPENAI_API_KEY environment variable not set.")
    else:
        run_audit()
