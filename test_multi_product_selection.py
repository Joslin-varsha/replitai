"""
Test Multi-Product Selection Feature
Tests the numbered list product selection flow
"""

from chat_controller import ChatController
from conversation_memory import ConversationMemory
import json


def test_multi_product_selection():
    """Test the complete multi-product selection flow."""
    
    print("="*70)
    print("Testing Multi-Product Selection Feature")
    print("="*70)
    
    controller = ChatController()
    memory = ConversationMemory()
    
    client_id = "test-client"
    user_id = "+1234567890"
    
    # Clear any previous conversation
    memory.clear_conversation(client_id, user_id)
    
    print("\n[TEST 1] Customer searches for product with multiple results")
    print("-" * 70)
    
    # Simulate customer asking for a product that has multiple variants
    message1 = "I need a blue tshirt with batman design"
    print(f"Customer: {message1}")
    
    # Note: This will only work if you have:
    # 1. Client configured with function_calling enabled
    # 2. Products in the vector store that match
    # For demonstration, let's show how it should work
    
    print("\nExpected Flow:")
    print("1. AI calls search_products tool")
    print("2. Gets 3 Batman blue shirts")
    print("3. Formats as numbered list:")
    print("   1️⃣ Batman Classic Blue T-Shirt - $29.99")
    print("   2️⃣ Batman Logo Blue T-Shirt - $34.99")
    print("   3️⃣ Batman Graphic Blue Premium - $39.99")
    print("4. Stores products in conversation memory")
    print("5. Asks customer to choose by number")
    
    print("\n[TEST 2] Customer selects product by number")
    print("-" * 70)
    
    # Manually create pending products for testing
    test_products = [
        {
            "id": "BATMAN-001",
            "title": "Batman Classic Blue T-Shirt",
            "variant": "Medium / Blue",
            "price": 29.99,
            "description": "Classic Batman logo design",
            "sku": "BAT-CL-MD-BL"
        },
        {
            "id": "BATMAN-002",
            "title": "Batman Logo Blue T-Shirt",
            "variant": "Large / Blue",
            "price": 34.99,
            "description": "Large bat symbol on chest",
            "sku": "BAT-LG-L-BL"
        },
        {
            "id": "BATMAN-003",
            "title": "Batman Graphic Blue Premium",
            "variant": "XL / Blue",
            "price": 39.99,
            "description": "Premium quality with detailed graphics",
            "sku": "BAT-PR-XL-BL"
        }
    ]
    
    # Store as pending products
    conv_id = memory.get_or_create_conversation(client_id, user_id)
    memory.store_pending_products(conv_id, test_products)
    
    print("Stored 3 pending products in memory")
    print("\nCustomer: 2")
    
    # Test selection
    response = controller.chat(client_id, user_id, "2")
    
    print(f"\nAI Response:")
    print(response["answer"])
    print(f"\nSuccess: {response['success']}")
    
    if "selected_product" in response:
        print(f"Selected Product: {response['selected_product']['title']}")
    
    print("\n[TEST 3] Invalid selection")
    print("-" * 70)
    
    # Re-store products
    memory.store_pending_products(conv_id, test_products)
    
    print("Customer: abc")
    response = controller.chat(client_id, user_id, "abc")
    print(f"\nAI Response: {response['answer']}")
    
    print("\n[TEST 4] Selection by product name")
    print("-" * 70)
    
    # Re-store products
    memory.store_pending_products(conv_id, test_products)
    
    print("Customer: batman logo")
    response = controller.chat(client_id, user_id, "batman logo")
    print(f"\nAI Response: {response['answer']}")
    
    if "selected_product" in response:
        print(f"Selected Product: {response['selected_product']['title']}")
    
    print("\n" + "="*70)
    print("✅ Multi-Product Selection Tests Complete!")
    print("="*70)
    
    # Clean up
    memory.clear_conversation(client_id, user_id)


def test_pending_products_storage():
    """Test storing and retrieving pending products."""
    
    print("\n" + "="*70)
    print("Testing Pending Products Storage")
    print("="*70)
    
    memory = ConversationMemory()
    
    client_id = "test-storage"
    user_id = "+9999999999"
    
    # Clear
    memory.clear_conversation(client_id, user_id)
    
    conv_id = memory.get_or_create_conversation(client_id, user_id)
    
    # Test products
    products = [
        {"id": "P1", "title": "Product 1", "price": 10.99},
        {"id": "P2", "title": "Product 2", "price": 20.99},
    ]
    
    # Store
    memory.store_pending_products(conv_id, products)
    print(f"✓ Stored {len(products)} products")
    
    # Retrieve
    retrieved = memory.get_pending_products(conv_id)
    print(f"✓ Retrieved {len(retrieved)} products")
    
    assert len(retrieved) == 2
    assert retrieved[0]["id"] == "P1"
    print("✓ Products match")
    
    # Clear
    memory.clear_pending_products(conv_id)
    retrieved = memory.get_pending_products(conv_id)
    assert retrieved is None
    print("✓ Cleared successfully")
    
    # Clean up
    memory.clear_conversation(client_id, user_id)
    
    print("✅ Storage tests passed!")


if __name__ == "__main__":
    print("\n🚀 Running Multi-Product Selection Tests\n")
    
    try:
        test_pending_products_storage()
        test_multi_product_selection()
        
        print("\n🎉 All tests completed successfully!")
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
