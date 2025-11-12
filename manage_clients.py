"""
Client Management Script
Script to add, list, and remove clients.
"""

import sys
from src.client_manager import ClientManager


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python manage_clients.py add <client_id> <name> <website_url> <whatsapp_number> [ai_model]")
        print("  python manage_clients.py list")
        print("  python manage_clients.py remove <client_id>")
        print("\nExamples:")
        print("  python manage_clients.py add client1 'ABC Store' 'https://abcstore.com' '+1234567890' openai")
        print("  python manage_clients.py list")
        print("  python manage_clients.py remove client1")
        sys.exit(1)
    
    command = sys.argv[1]
    client_manager = ClientManager()
    
    if command == "add":
        if len(sys.argv) < 6:
            print("Error: Missing arguments for add command")
            print("Usage: python manage_clients.py add <client_id> <name> <website_url> <whatsapp_number> [ai_model]")
            sys.exit(1)
        
        client_id = sys.argv[2]
        name = sys.argv[3]
        website_url = sys.argv[4]
        whatsapp_number = sys.argv[5]
        ai_model = sys.argv[6] if len(sys.argv) > 6 else "openai"
        
        client_manager.add_client(
            client_id=client_id,
            name=name,
            website_url=website_url,
            whatsapp_number=whatsapp_number,
            ai_model=ai_model
        )
        
        print(f"\n✓ Client added successfully!")
        print(f"\nNext step: Train the AI agent")
        print(f"Run: python train_client.py {client_id}")
    
    elif command == "list":
        clients = client_manager.list_clients()
        
        if not clients:
            print("No clients found.")
        else:
            print(f"\n=== Clients ({len(clients)}) ===\n")
            for client in clients:
                print(f"ID: {client['client_id']}")
                print(f"Name: {client['name']}")
                print(f"Website: {client['website_url']}")
                print(f"WhatsApp: {client['whatsapp_number']}")
                print(f"AI Model: {client['ai_model']}")
                print(f"Last Crawled: {client.get('last_crawled', 'Never')}")
                print("-" * 50)
    
    elif command == "remove":
        if len(sys.argv) < 3:
            print("Error: Missing client_id")
            print("Usage: python manage_clients.py remove <client_id>")
            sys.exit(1)
        
        client_id = sys.argv[2]
        success = client_manager.remove_client(client_id)
        
        if success:
            print(f"✓ Client {client_id} removed successfully!")
        else:
            print(f"Client {client_id} not found.")
    
    else:
        print(f"Unknown command: {command}")
        print("Available commands: add, list, remove")
        sys.exit(1)


if __name__ == "__main__":
    main()
