"""
Test Script for Agentic AI Features
"""

import requests
import json
import sys


API_URL = "http://localhost:5000"


def test_chat(client_id: str, user_id: str, message: str):
    """Test the agentic chat endpoint."""
    print(f"\n{'='*60}")
    print(f"Testing Agentic Chat")
    print(f"{'='*60}")
    print(f"Client: {client_id}")
    print(f"User: {user_id}")
    print(f"Message: {message}\n")
    
    try:
        response = requests.post(
            f"{API_URL}/chat",
            json={
                "client_id": client_id,
                "user_id": user_id,
                "message": message
            },
            timeout=30
        )
        response.raise_for_status()
        
        data = response.json()
        
        print("Response JSON:")
        print(json.dumps(data, indent=2))
        
        if data.get("success"):
            print(f"\n✅ Answer: {data['answer']}")
            
            if data.get("tools_used"):
                print(f"\n🛠️  Tools Used ({len(data['tools_used'])}):")
                for tool in data["tools_used"]:
                    print(f"  - {tool['name']}")
                    print(f"    Arguments: {tool.get('arguments', {})}")
                    print(f"    Success: {tool.get('success', False)}")
            
            if data.get("sources"):
                print(f"\n📚 Sources ({len(data['sources'])}):")
                for src in data["sources"]:
                    print(f"  - {src.get('title', 'N/A')}: {src.get('url', 'N/A')}")
            
            print(f"\n💬 Conversation ID: {data.get('conversation_id')}")
        else:
            print(f"\n❌ Error: {data.get('error', 'Unknown error')}")
            
    except requests.exceptions.ConnectionError:
        print("❌ Error: Cannot connect to API server.")
        print("Make sure the server is running: python api.py")
    except Exception as e:
        print(f"❌ Error: {e}")


def test_conversation_flow(client_id: str, user_id: str):
    """Test a conversation flow with multiple messages."""
    print(f"\n{'='*60}")
    print("Testing Conversation Flow (Memory)")
    print(f"{'='*60}\n")
    
    messages = [
        "Hello! What products do you offer?",
        "Can you tell me about your shipping policy?",
        "What's the status of order #12345?"
    ]
    
    for i, msg in enumerate(messages, 1):
        print(f"\n--- Message {i} ---")
        test_chat(client_id, user_id, msg)
        input("\nPress Enter to continue...")


def clear_conversation(client_id: str, user_id: str):
    """Clear conversation history."""
    print(f"\n{'='*60}")
    print("Clearing Conversation History")
    print(f"{'='*60}\n")
    
    try:
        response = requests.delete(f"{API_URL}/chat/{client_id}/{user_id}")
        data = response.json()
        
        if data.get("success"):
            print("✅ Conversation history cleared")
        else:
            print(f"❌ Error: {data.get('error')}")
    except Exception as e:
        print(f"❌ Error: {e}")


def show_client_info(client_id: str):
    """Show client configuration."""
    print(f"\n{'='*60}")
    print("Client Information")
    print(f"{'='*60}\n")
    
    try:
        response = requests.get(f"{API_URL}/client/{client_id}")
        data = response.json()
        
        if data.get("success"):
            client = data["client"]
            print(f"ID: {client.get('client_id')}")
            print(f"Name: {client.get('name')}")
            print(f"Website: {client.get('website_url')}")
            print(f"AI Model: {client.get('ai_model')}")
            print(f"Vector Store: {client.get('vector_store_path')}")
        else:
            print(f"❌ Client not found")
    except Exception as e:
        print(f"❌ Error: {e}")


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python test_agentic.py chat <client_id> <user_id> \"message\"")
        print("  python test_agentic.py flow <client_id> <user_id>")
        print("  python test_agentic.py clear <client_id> <user_id>")
        print("  python test_agentic.py info <client_id>")
        print("\nExamples:")
        print('  python test_agentic.py chat demo "+123" "What is order status for #12345?"')
        print('  python test_agentic.py flow demo "+123"')
        print('  python test_agentic.py clear demo "+123"')
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == "chat":
        if len(sys.argv) < 5:
            print("Error: Missing arguments")
            print('Usage: python test_agentic.py chat <client_id> <user_id> "message"')
            sys.exit(1)
        
        client_id = sys.argv[2]
        user_id = sys.argv[3]
        message = " ".join(sys.argv[4:])
        test_chat(client_id, user_id, message)
    
    elif command == "flow":
        if len(sys.argv) < 4:
            print("Error: Missing arguments")
            print("Usage: python test_agentic.py flow <client_id> <user_id>")
            sys.exit(1)
        
        client_id = sys.argv[2]
        user_id = sys.argv[3]
        test_conversation_flow(client_id, user_id)
    
    elif command == "clear":
        if len(sys.argv) < 4:
            print("Error: Missing arguments")
            print("Usage: python test_agentic.py clear <client_id> <user_id>")
            sys.exit(1)
        
        client_id = sys.argv[2]
        user_id = sys.argv[3]
        clear_conversation(client_id, user_id)
    
    elif command == "info":
        if len(sys.argv) < 3:
            print("Error: Missing client_id")
            print("Usage: python test_agentic.py info <client_id>")
            sys.exit(1)
        
        client_id = sys.argv[2]
        show_client_info(client_id)
    
    else:
        print(f"Unknown command: {command}")
        print("Available commands: chat, flow, clear, info")
        sys.exit(1)


if __name__ == "__main__":
    main()
