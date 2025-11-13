"""
Automated Full Flow Test Script
Tests complete customer journey with real interactions
"""

import requests
import time
import sys

API_URL = "http://localhost:5000"


def chat(user_id, message):
    """Send a chat message and display response."""
    print(f"\n{'='*70}")
    print(f"💬 User: {message}")
    print(f"{'='*70}")
    
    response = requests.post(
        f"{API_URL}/chat",
        json={
            "client_id": "demo",
            "user_id": user_id,
            "message": message
        }
    )
    
    data = response.json()
    
    if data.get("success"):
        print(f"\n🤖 Bot: {data['answer']}")
        
        if data.get("tools_used"):
            print(f"\n🛠️  Tools Used:")
            for tool in data["tools_used"]:
                print(f"   - {tool['name']}({tool.get('arguments', {})})")
                print(f"     Success: {tool.get('success')}")
        
        print()
    else:
        print(f"\n❌ Error: {data.get('error')}")
    
    time.sleep(1)
    return data


def test_product_flow():
    """Test product search and details flow."""
    print("\n" + "="*70)
    print("TEST 1: PRODUCT SEARCH & DETAILS FLOW")
    print("="*70)
    
    user_id = "+TEST_PRODUCTS"
    
    # Step 1: Greeting
    chat(user_id, "Hi! I'm looking for a gift")
    
    # Step 2: Product search
    chat(user_id, "Do you have any t-shirts?")
    
    # Step 3: Ask about pricing (memory test)
    chat(user_id, "What's the price of the cheapest one?")
    
    # Step 4: Get more details
    chat(user_id, "Tell me more about it")
    
    print("\n✅ Product flow test complete!")


def test_order_flow(order_id=None):
    """Test order status and tracking flow."""
    print("\n" + "="*70)
    print("TEST 2: ORDER STATUS & TRACKING FLOW")
    print("="*70)
    
    if not order_id:
        print("\n⚠️  No order ID provided. Using demo order #1014")
        print("   For real testing, provide a real Shopify order ID:")
        print("   python test_full_flow.py order 5738289152")
        order_id = "1014"
    
    user_id = "+TEST_ORDERS"
    
    # Step 1: Check order status
    chat(user_id, f"What's the status of my order #{order_id}?")
    
    # Step 2: Ask for tracking (memory test - AI should remember order number)
    chat(user_id, "Can I get the tracking number?")
    
    # Step 3: Ask when it will arrive
    chat(user_id, "When will it be delivered?")
    
    print("\n✅ Order flow test complete!")


def test_return_flow(order_id=None):
    """Test return/refund flow."""
    print("\n" + "="*70)
    print("TEST 3: RETURN/REFUND FLOW")
    print("="*70)
    
    if not order_id:
        order_id = "1014"
    
    user_id = "+TEST_RETURNS"
    
    # Step 1: Initiate return
    chat(user_id, f"I want to return my order #{order_id}")
    
    # Step 2: Provide reason
    chat(user_id, "The size doesn't fit")
    
    print("\n✅ Return flow test complete!")


def test_memory():
    """Test conversation memory across multiple topics."""
    print("\n" + "="*70)
    print("TEST 4: CONVERSATION MEMORY")
    print("="*70)
    
    user_id = "+TEST_MEMORY"
    
    chat(user_id, "Hello!")
    chat(user_id, "What products do you have?")
    chat(user_id, "Do you have headphones?")
    chat(user_id, "What's the price of the cheapest one?")  # Should remember headphones
    chat(user_id, "Is it wireless?")  # Should remember which product
    
    print("\n✅ Memory test complete!")


def test_mixed_flow(order_id=None):
    """Test mixing products and orders in one conversation."""
    print("\n" + "="*70)
    print("TEST 5: MIXED CONVERSATION (Products + Orders)")
    print("="*70)
    
    if not order_id:
        order_id = "1014"
    
    user_id = "+TEST_MIXED"
    
    chat(user_id, "Hi, I have two questions")
    chat(user_id, "First, do you have blue shirts?")
    chat(user_id, f"Second, can you check order #{order_id}?")
    chat(user_id, "Is that order delayed?")  # Memory: should remember order
    chat(user_id, "And are those shirts in stock?")  # Memory: should remember shirts
    
    print("\n✅ Mixed flow test complete!")


def main():
    """Run all tests or specific test."""
    print("\n" + "="*70)
    print("🧪 FULL FLOW AUTOMATED TEST SUITE")
    print("="*70)
    
    # Check if server is running
    try:
        response = requests.get(f"{API_URL}/")
        print(f"✅ Server is running: {response.json()['name']}")
    except:
        print("❌ Error: Server not running!")
        print("   Start server: python api.py")
        return
    
    if len(sys.argv) > 1:
        test_type = sys.argv[1]
        order_id = sys.argv[2] if len(sys.argv) > 2 else None
        
        if test_type == "products":
            test_product_flow()
        elif test_type == "orders":
            test_order_flow(order_id)
        elif test_type == "returns":
            test_return_flow(order_id)
        elif test_type == "memory":
            test_memory()
        elif test_type == "mixed":
            test_mixed_flow(order_id)
        else:
            print(f"Unknown test: {test_type}")
            print("Available: products, orders, returns, memory, mixed")
    else:
        # Run all tests
        print("\n🚀 Running all tests...\n")
        test_product_flow()
        test_order_flow()
        test_return_flow()
        test_memory()
        test_mixed_flow()
        
        print("\n" + "="*70)
        print("✅ ALL TESTS COMPLETE!")
        print("="*70)
        print("\nCheck your console logs (where you run python api.py)")
        print("to see detailed tool calls and Shopify API responses.")


if __name__ == "__main__":
    main()
