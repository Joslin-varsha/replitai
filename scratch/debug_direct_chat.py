"""Debug the chat controller NoneType error directly."""
import sys
import os
import traceback
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, 'd:/mutichatgit')

from dotenv import load_dotenv
load_dotenv()

from chat_controller import ChatController

client_info = {
    "client_id": "meta_store_1",
    "platform": "meta",
    "platform_credentials": None,
    "ai_model": "openai"
}

controller = ChatController()

try:
    print("Testing chat directly...")
    result = controller.chat(
        client_id="meta_store_1",
        user_id="customer_456",
        message="products",
        client_info=client_info
    )
    print("SUCCESS!")
    print(result)
except Exception as e:
    print("CRASHED!")
    traceback.print_exc()
