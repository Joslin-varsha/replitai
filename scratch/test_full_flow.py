import sys
import os
import io
import json

# Ensure stdout can handle UTF-8 even on Windows
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# Add the project root to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

from chat_controller import ChatController

def test_full_flow():
    ctrl = ChatController()
    client_id = "shopify_store_1"
    user_id = "test_user_999"
    
    # 1. Start with greeting
    print("\n--- TURN 1: Greeting ---")
    r1 = ctrl.chat(client_id, user_id, "Hi!")
    print(f"User: Hi!\nAI: {r1.get('answer')}")
    
    # 2. Search for product (Simulate finding products)
    print("\n--- TURN 2: Product Search ---")
    r2 = ctrl.chat(client_id, user_id, "Show me some red shirts")
    # We expect some response here. Since we mock, it might be a general answer or rag result.
    print(f"User: Show me some red shirts\nAI: {r2.get('answer')}")
    
    # 3. Simulate Selection (3rd one)
    # First we need to inject pending products into memory
    context = ctrl.memory.get_user_context(client_id, user_id)
    conv_id = context["conversation_id"]
    ctrl.memory.store_pending_products(conv_id, [
        {"title": "Red Cotton Shirt", "price": "20"},
        {"title": "Red Silk Shirt", "price": "40"},
        {"title": "Red Sport T-Shirt", "price": "15"}
    ], client_id=client_id)
    
    print("\n--- TURN 3: Product Selection (Memory Check) ---")
    r3 = ctrl.chat(client_id, user_id, "3rd one")
    print(f"User: 3rd one\nAI: {r3.get('answer')}")
    
    # 4. Order Tracking (Context Check)
    # First, let's pretend the bot gave an order ID 12345 in history
    ctrl.memory.add_message(conv_id, "assistant", "Your order #12345 has been shipped!", client_id=client_id, metadata={"order_id": "12345"})
    
    print("\n--- TURN 4: Order Status Follow-up (Context Check) ---")
    # User just asks "when?" or "where?"
    r4 = ctrl.chat(client_id, user_id, "when?")
    print(f"User: when?\nAI: {r4.get('answer')}")

if __name__ == "__main__":
    test_full_flow()
