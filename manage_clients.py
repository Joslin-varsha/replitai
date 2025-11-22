"""
Client Management Script - Pre-register clients before using
Supports per-client database mode (separate DB for each client)
"""

import sys
from client_manager import ClientManager


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python manage_clients.py add <client_id> <name> <website_url> <whatsapp_number> [ai_model]")
        print("  python manage_clients.py list")
        print("  python manage_clients.py remove <client_id>")
        print("\nExamples:")
        print("  python manage_clients.py add walmart 'Walmart Store' 'https://walmart.com' '+1234567890' openai")
        print("  python manage_clients.py list")
        print("  python manage_clients.py remove walmart")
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
        
        print(f"\n✓ Client '{client_id}' added successfully!")
        print(f"\nClient Details:")
        print(f"  - Database: data/clients/{client_id}/conversations.db")
        print(f"  - Name: {name}")
        print(f"  - Website: {website_url}")
        print(f"  - WhatsApp: {whatsapp_number}")
        print(f"  - AI Model: {ai_model}")
        print(f"\nNext step: Train the AI agent")
        print(f"Run: python training/train_from_meta.py {client_id} http://your-backend.com")
    
    elif command == "list":
        clients = client_manager.list_clients()
        
        if not clients:
            print("No clients found.")
        else:
            print(f"\n=== Registered Clients ({len(clients)}) ===\n")
            for client in clients:
                # Handle both old and new format
                client_id = client.get('client_id') or client.get('id')
                name = client.get('name', 'N/A')
                website = client.get('website_url') or client.get('website', 'N/A')
                whatsapp = client.get('whatsapp_number') or client.get('whatsapp', 'N/A')
                ai_model = client.get('ai_model', 'openai')
                
                print(f"ID: {client_id}")
                print(f"Name: {name}")
                print(f"Website: {website}")
                print(f"WhatsApp: {whatsapp}")
                print(f"AI Model: {ai_model}")
                print(f"Database: data/clients/{client_id}/conversations.db")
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
            print(f"✓ Client '{client_id}' removed successfully!")
            print(f"Note: Database file data/clients/{client_id}/conversations.db still exists")
            print(f"To delete it manually: rm -rf data/clients/{client_id}/")
        else:
            print(f"Client '{client_id}' not found in registry.")
    
    else:
        print(f"Unknown command: {command}")
        print("Available commands: add, list, remove")
        sys.exit(1)


if __name__ == "__main__":
    main()
