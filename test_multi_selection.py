"""
Test Multi-Product Multi-Selection Feature
Tests selecting multiple products at once (e.g., "2,3")
"""

from chat_controller import ChatController
from conversation_memory import ConversationMemory


def test_multi_product_multi_selection():
    """Test selecting multiple products with comma-separated numbers."""
    
    print("="*70)
    print("Testing Multi-Product Multi-Selection (2,3)")
    print("="*70)
    
    controller = ChatController()
    memory = ConversationMemory()
    
    client_id = "test-multi"
    user_id = "+9999999999"
    
    # Clear
    memory.clear_conversation(client_id, user_id)
    
    # Create test products
    test_products = [
        {
            "id": "BAT-001",
            "title": "Batman Classic",
            "variant": "Medium",
            "price": 29.99,
            "description": "Classic logo",
            "sku": "BAT-CL-M"
        },
        {
            "id": "BAT-002",
            "title": "Batman Logo",
            "variant": "Large",
            "price": 34.99,
            "description": "Large symbol",
            "sku": "BAT-LG-L"
        },
        {
            "id": "BAT-003",
            "title": "Batman Premium",
            "variant": "XL",
            "price": 39.99,
            "description": "Premium graphics",
            "sku": "BAT-PR-XL"
        }
    ]
    
    print("\n[TEST 1] Select multiple products (2,3)")
    print("-" * 70)
    
    conv_id = memory.get_or_create_conversation(client_id, user_id)
    memory.store_pending_products(conv_id, test_products)
    
    print("Customer: 2,3")
    response = controller.chat(client_id, user_id, "2,3")
    
    print(f"\nAI Response:")
    print(response["answer"])
    
    assert response["success"]
    assert "selected_products" in response
    assert len(response["selected_products"]) == 2
    assert response["selected_products"][0]["title"] == "Batman Logo"
    assert response["selected_products"][1]["title"] == "Batman Premium"
    print("✅ Selected 2 products correctly")
    
    # Check total price calculation
    assert "$74.98" in response["answer"] or "74.98" in response["answer"]
    print("✅ Total price calculated correctly: $74.98")
    
    print("\n[TEST 2] Select all products (1,2,3)")
    print("-" * 70)
    
    memory.clear_conversation(client_id, user_id)
    conv_id = memory.get_or_create_conversation(client_id, user_id)
    memory.store_pending_products(conv_id, test_products)
    
    print("Customer: 1,2,3")
    response = controller.chat(client_id, user_id, "1,2,3")
    
    print(f"\nAI Response:")
    print(response["answer"])
    
    assert len(response["selected_products"]) == 3
    print("✅ Selected all 3 products")
    
    # Check total
    total = 29.99 + 34.99 + 39.99
    assert f"{total:.2f}" in response["answer"]
    print(f"✅ Total price: ${total:.2f}")
    
    print("\n[TEST 3] Invalid multi-selection (2,5)")
    print("-" * 70)
    
    memory.clear_conversation(client_id, user_id)
    conv_id = memory.get_or_create_conversation(client_id, user_id)
    memory.store_pending_products(conv_id, test_products)
    
    print("Customer: 2,5")
    response = controller.chat(client_id, user_id, "2,5")
    
    print(f"\nAI Response: {response['answer']}")
    assert "Invalid" in response["answer"]
    print("✅ Invalid selection rejected")
    
    print("\n[TEST 4] Single selection still works (2)")
    print("-" * 70)
    
    memory.clear_conversation(client_id, user_id)
    conv_id = memory.get_or_create_conversation(client_id, user_id)
    memory.store_pending_products(conv_id, test_products)
    
    print("Customer: 2")
    response = controller.chat(client_id, user_id, "2")
    
    print(f"\nAI Response:")
    print(response["answer"])
    
    assert "selected_product" in response
    assert response["selected_product"]["title"] == "Batman Logo"
    print("✅ Single selection still works")
    
    # Clean up
    memory.clear_conversation(client_id, user_id)
    
    print("\n" + "="*70)
    print("✅ All Multi-Selection Tests Passed!")
    print("="*70)


if __name__ == "__main__":
    print("\n🚀 Testing Multi-Product Multi-Selection\n")
    
    try:
        test_multi_product_multi_selection()
        print("\n🎉 Tests completed successfully!")
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
