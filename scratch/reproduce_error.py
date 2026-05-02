import sys
import os
# Add the project root to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
from dotenv import load_dotenv
load_dotenv()

from chat_controller import ChatController

def test_selection_error():
    ctrl = ChatController()
    client_id = "test_client" # Need a valid client from data/clients_configs.json if possible
    user_id = "customer_123"
    message = "3rd"
    
    # Mock memory to have pending products
    conv_id = ctrl.memory.get_or_create_conversation(client_id, user_id)
    ctrl.memory.store_pending_products(conv_id, [
        {"title": "Product 1", "price": "100"},
        {"title": "Product 2", "price": "200"},
        {"title": "Product 3", "price": "300"}
    ], client_id=client_id)
    
    try:
        result = ctrl.chat(client_id, user_id, message)
        print(json.dumps(result, indent=2))
    except Exception as e:
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_selection_error()
