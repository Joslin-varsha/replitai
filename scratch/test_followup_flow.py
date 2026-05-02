"""
Test the full follow-up conversation flow:
  hi -> show me t shirts -> 2 -> tell me more -> is it available? -> i want to buy this

Tests both the follow-up chain AND standalone messages.
"""

import os
import sys
import json

# Add root project directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from unittest.mock import MagicMock, patch
from chat_controller import ChatController


def make_controller_with_mock_memory():
    """Create a ChatController with a real SQLite store in a temp dir."""
    controller = ChatController()
    from conversation_memory import ConversationMemory, SQLiteMemoryStore
    import tempfile
    # Use a temp file within the project scratch dir for test isolation
    tmp_dir = os.path.join(os.path.dirname(__file__), "tmp_test")
    os.makedirs(tmp_dir, exist_ok=True)
    db_path = os.path.join(tmp_dir, "test_conv.db")
    # Remove old test DB if exists
    if os.path.exists(db_path):
        os.remove(db_path)
    store = SQLiteMemoryStore(db_path=db_path)
    store._init_db()  # Create tables
    controller.memory = ConversationMemory.__new__(ConversationMemory)
    controller.memory.store = store
    return controller


def mock_detect_intent(message, history=None):
    """Deterministic intent classification for testing."""
    msg = message.lower().strip()
    
    # If enriched with product name prefix, detect based on original intent
    if "tell me more" in msg:
        return "product_details", {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "model": "test"}
    if "is it available" in msg or "available" in msg:
        return "check_availability", {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "model": "test"}
    if "i want to buy" in msg or "want to buy" in msg:
        return "place_order", {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "model": "test"}
    
    if msg in ['hi', 'hello', 'hey']:
        return "greeting", {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "model": "test"}
    if "t shirt" in msg or "shirt" in msg or "show me" in msg:
        return "search_by_category", {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "model": "test"}
    if msg in ['2', '1', '3', '4']:
        return "confirmation", {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "model": "test"}
    
    return "search_by_attribute", {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "model": "test"}


# Fake products to simulate RAG results
FAKE_PRODUCTS = [
    {
        "id": "gid://shopify/Product/1001",
        "product": "Men's Black Abstract Printed T-Shirt",
        "title": "Men's Black Abstract Printed T-Shirt",
        "price": "689.00",
        "url": "https://example.com/products/black-abstract-tshirt",
        "description": "A stylish black t-shirt with abstract print. Made from 100% cotton. Available in S, M, L, XL.",
        "variant": "Default",
        "sku": "MBAT-001",
        "image_url": "https://example.com/images/black-abstract.jpg"
    },
    {
        "id": "gid://shopify/Product/1002",
        "product": "Women's Red Floral T-Shirt", 
        "title": "Women's Red Floral T-Shirt",
        "price": "799.00",
        "url": "https://example.com/products/red-floral-tshirt",
        "description": "Beautiful red floral print t-shirt for women. Soft polyester blend.",
        "variant": "Default",
        "sku": "WRFT-002",
        "image_url": "https://example.com/images/red-floral.jpg"
    },
    {
        "id": "gid://shopify/Product/1003",
        "product": "Unisex Blue Solid T-Shirt",
        "title": "Unisex Blue Solid T-Shirt",
        "price": "499.00",
        "url": "https://example.com/products/blue-solid-tshirt",
        "description": "Classic blue solid t-shirt. Comfortable fit for everyone.",
        "variant": "Default",
        "sku": "UBST-003",
        "image_url": "https://example.com/images/blue-solid.jpg"
    }
]


def mock_process_with_rag(client_id, message, intent="product_search", conversation_history=None, ai_model="openai", client_info=None):
    """Simulate RAG returning product results for t-shirt search."""
    answer = "🔥 *Here are some great picks:*\n\n"
    answer += "1️⃣ *Men's Black Abstract Printed T-Shirt* - ₹689.00\n🔗 https://example.com/products/black-abstract-tshirt 👈\n"
    answer += "2️⃣ *Women's Red Floral T-Shirt* - ₹799.00\n🔗 https://example.com/products/red-floral-tshirt 👈\n"
    answer += "3️⃣ *Unisex Blue Solid T-Shirt* - ₹499.00\n🔗 https://example.com/products/blue-solid-tshirt 👈\n"
    answer += "\n👉 Which one do you like?"
    
    return {
        "answer": answer,
        "sources": FAKE_PRODUCTS,
        "usage": {"prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150, "model": "test"},
        "tools_used": []
    }


def test_followup_flow():
    """Test the complete follow-up conversation flow."""
    print("=" * 80)
    print("  TESTING FOLLOW-UP CONVERSATION FLOW")
    print("=" * 80)
    
    controller = make_controller_with_mock_memory()
    client_id = "test_client"
    user_id = "test_user_1"
    
    # Mock external dependencies
    with patch.object(controller, '_detect_intent_with_ai', side_effect=mock_detect_intent), \
         patch.object(controller, '_process_with_rag', side_effect=mock_process_with_rag), \
         patch.object(controller, '_get_merged_config', return_value={
             "platform": "shopify",
             "platform_credentials": {"store_url": "https://example.myshopify.com"},
             "ai_model": "openai",
             "ai_settings": {"function_calling_enabled": False},
             "client_name": "Test Store"
         }):
        
        messages = [
            ("hi", "greeting"),
            ("show me t shirts", "search + product list"),
            ("2", "select product #2"),
            ("tell me more", "product details follow-up"),
            ("is it available?", "availability follow-up"),
            ("i want to buy this", "place order follow-up"),
        ]
        
        results = []
        for msg, description in messages:
            print(f"\n{'─' * 60}")
            print(f"  USER: \"{msg}\"  ({description})")
            print(f"{'─' * 60}")
            
            result = controller.chat(client_id, user_id, msg)
            results.append(result)
            
            print(f"  SUCCESS: {result.get('success', False)}")
            print(f"  ANSWER: {result.get('answer', 'NO ANSWER')[:200]}")
            if result.get('sources'):
                print(f"  SOURCES: {len(result['sources'])} product(s)")
            print()
        
        # === VALIDATION ===
        print("\n" + "=" * 80)
        print("  VALIDATION RESULTS")
        print("=" * 80)
        
        all_passed = True
        
        # 1. "hi" -> greeting
        r = results[0]
        passed = r['success'] and len(r['answer']) > 10  # Any non-empty greeting is valid
        print(f"\n  1. 'hi' -> Greeting: {'✅ PASS' if passed else '❌ FAIL'}")
        if not passed: 
            print(f"     Got: {r['answer'][:100]}")
            all_passed = False
        
        # 2. "show me t shirts" -> product list with 3 products
        r = results[1]
        passed = r['success'] and len(r.get('sources', [])) == 3
        print(f"  2. 'show me t shirts' -> Products shown: {'✅ PASS' if passed else '❌ FAIL'}")
        if not passed:
            print(f"     Sources: {len(r.get('sources', []))}, Answer: {r['answer'][:100]}")
            all_passed = False
        
        # 3. "2" -> Selected product #2 (Women's Red Floral T-Shirt)
        r = results[2]
        passed = r['success'] and "Red Floral" in r['answer']
        print(f"  3. '2' -> Selected Red Floral: {'✅ PASS' if passed else '❌ FAIL'}")
        if not passed:
            print(f"     Answer: {r['answer'][:200]}")
            all_passed = False
        
        # 4. "tell me more" -> Details about the SELECTED product (Red Floral)
        r = results[3]
        passed = r['success'] and "Red Floral" in r['answer']
        print(f"  4. 'tell me more' -> Details of Red Floral: {'✅ PASS' if passed else '❌ FAIL'}")
        if not passed:
            print(f"     Answer: {r['answer'][:200]}")
            all_passed = False
        
        # 5. "is it available?" -> Availability of the SELECTED product (Red Floral)
        r = results[4]
        passed = r['success'] and "Red Floral" in r['answer']
        print(f"  5. 'is it available?' -> Availability of Red Floral: {'✅ PASS' if passed else '❌ FAIL'}")
        if not passed:
            print(f"     Answer: {r['answer'][:200]}")
            all_passed = False
        
        # 6. "i want to buy this" -> Place order for the SELECTED product (Red Floral)
        r = results[5]
        passed = r['success'] and ("Red Floral" in r['answer'] or "checkout" in r['answer'].lower() or "order" in r['answer'].lower())
        print(f"  6. 'i want to buy this' -> Order Red Floral: {'✅ PASS' if passed else '❌ FAIL'}")
        if not passed:
            print(f"     Answer: {r['answer'][:200]}")
            all_passed = False
        
        print(f"\n{'=' * 80}")
        print(f"  OVERALL: {'✅ ALL TESTS PASSED' if all_passed else '❌ SOME TESTS FAILED'}")
        print(f"{'=' * 80}")
        
        return all_passed


def test_standalone_messages():
    """Test that messages also work correctly when sent alone (no prior context)."""
    print("\n\n" + "=" * 80)
    print("  TESTING STANDALONE MESSAGES (no prior context)")
    print("=" * 80)
    
    controller = make_controller_with_mock_memory()
    client_id = "test_client"
    
    with patch.object(controller, '_detect_intent_with_ai', side_effect=mock_detect_intent), \
         patch.object(controller, '_process_with_rag', side_effect=mock_process_with_rag), \
         patch.object(controller, '_get_merged_config', return_value={
             "platform": "shopify",
             "platform_credentials": {"store_url": "https://example.myshopify.com"},
             "ai_model": "openai",
             "ai_settings": {"function_calling_enabled": False},
             "client_name": "Test Store"
         }):
        
        all_passed = True
        
        # Each test uses a DIFFERENT user to ensure no shared context
        
        # 1. Standalone "tell me more" (no product selected) — should go to RAG search
        user = "standalone_1"
        r = controller.chat(client_id, user, "tell me more")
        passed = r['success']
        print(f"\n  1. Standalone 'tell me more': {'✅ PASS' if passed else '❌ FAIL'}")
        print(f"     Answer: {r['answer'][:150]}")
        if not passed: all_passed = False
        
        # 2. Standalone "is it available?" (no product selected) — should ask for product ID
        user = "standalone_2"
        r = controller.chat(client_id, user, "is it available?")
        passed = r['success']
        print(f"  2. Standalone 'is it available?': {'✅ PASS' if passed else '❌ FAIL'}")
        print(f"     Answer: {r['answer'][:150]}")
        if not passed: all_passed = False
        
        # 3. Standalone "i want to buy this" (no product selected) — should do a search
        user = "standalone_3"
        r = controller.chat(client_id, user, "i want to buy this")
        passed = r['success']
        print(f"  3. Standalone 'i want to buy this': {'✅ PASS' if passed else '❌ FAIL'}")
        print(f"     Answer: {r['answer'][:150]}")
        if not passed: all_passed = False
        
        # 4. Standalone "hi" — greeting
        user = "standalone_4"
        r = controller.chat(client_id, user, "hi")
        passed = r['success'] and len(r['answer']) > 10
        print(f"  4. Standalone 'hi': {'✅ PASS' if passed else '❌ FAIL'}")
        print(f"     Answer: {r['answer'][:150]}")
        if not passed: all_passed = False
        
        print(f"\n{'=' * 80}")
        print(f"  STANDALONE OVERALL: {'✅ ALL PASSED' if all_passed else '❌ SOME FAILED'}")
        print(f"{'=' * 80}")
        
        return all_passed


if __name__ == "__main__":
    followup_ok = test_followup_flow()
    standalone_ok = test_standalone_messages()
    
    print(f"\n\n{'🎉 ALL TESTS PASSED!' if (followup_ok and standalone_ok) else '⚠️  SOME TESTS FAILED - SEE ABOVE'}")
