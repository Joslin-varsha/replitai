"""
Test Script - Query your trained AI via API
"""

import requests
import json
import sys

API_URL = "http://localhost:5000"


def test_query(client_id: str, question: str):
    """Test querying the AI."""
    print(f"\n=== Testing AI Query ===")
    print(f"Client: {client_id}")
    print(f"Question: {question}\n")
    
    try:
        response = requests.post(
            f"{API_URL}/query",
            json={
                "client_id": client_id,
                "question": question
            }
        )
        response.raise_for_status()
        
        data = response.json()
        
        print("Response JSON:")
        print(json.dumps(data, indent=2))
        
        if data.get("success"):
            print(f"\n✅ Answer: {data['answer']}")
            if data.get("sources"):
                print(f"\n📚 Sources ({len(data['sources'])}):")
                for src in data["sources"]:
                    print(f"  - {src['title']}: {src['url']}")
        else:
            print(f"\n❌ Error: {data.get('error', 'Unknown error')}")
    except requests.exceptions.ConnectionError:
        print("❌ Error: Cannot connect to API server.")
        print("Make sure the server is running: python src/api.py")
    except Exception as e:
        print(f"❌ Error: {e}")


def list_clients():
    """List all clients."""
    print("\n=== Available Clients ===\n")
    
    try:
        response = requests.get(f"{API_URL}/clients")
        response.raise_for_status()
        data = response.json()
        
        if data.get("success") and data.get("clients"):
            for client in data["clients"]:
                print(f"ID: {client['client_id']}")
                print(f"Name: {client['name']}")
                print(f"Website: {client['website_url']}")
                print(f"AI Model: {client['ai_model']}")
                print(f"Last Trained: {client.get('last_crawled', 'Never')}")
                print("-" * 50)
        else:
            print("No clients found. Add one with:")
            print('python manage_clients.py add client1 "Store Name" "https://website.com" "+123456" openai')
    except requests.exceptions.ConnectionError:
        print("❌ Error: Cannot connect to API server.")
        print("Make sure the server is running: python src/api.py")
    except Exception as e:
        print(f"❌ Error: {e}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python test_api.py list                           # List all clients")
        print('  python test_api.py query client1 "Your question"  # Query AI')
        print("\nExamples:")
        print('  python test_api.py query demo "What products do you sell?"')
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == "list":
        list_clients()
    
    elif command == "query":
        if len(sys.argv) < 4:
            print("Error: Missing arguments")
            print('Usage: python test_api.py query client1 "Your question"')
            sys.exit(1)
        
        client_id = sys.argv[2]
        question = " ".join(sys.argv[3:])
        test_query(client_id, question)
    
    else:
        print(f"Unknown command: {command}")
        print("Available commands: list, query")
