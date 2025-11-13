"""
Test conversational order collection
Demonstrates how AI naturally asks for customer details step-by-step
"""

import requests
import json

API_URL = "http://localhost:5000"

def chat(client_id, phone_number, message):
    """Send a chat message and get response."""
    response = requests.post(
        f"{API_URL}/chat",
        json={
            "client_id": client_id,
            "phone_number": phone_number,
            "message": message
        }
    )
    result = response.json()
    print(f"\nUser: {message}")
    print(f"AI: {result.get('answer', 'Error')}")
    if result.get('tools_used'):
        print(f"Tools: {[t['name'] for t in result['tools_used']]}")
    return result

def clear_conversation(client_id, phone_number):
    """Clear conversation history."""
    requests.post(
        f"{API_URL}/chat/clear",
        json={
            "client_id": client_id,
            "phone_number": phone_number
        }
    )
    print("Conversation cleared\n")

def demo_natural_conversation():
    """
    Demo: Natural conversation where AI guides the user
    """
    print("=" * 80)
    print("DEMO 1: Natural Conversational Order Collection")
    print("=" * 80)
    
    client_id = "demo"
    phone = "+1234567890"
    
    clear_conversation(client_id, phone)
    
    # Step 1: Customer shows interest
    chat(client_id, phone, "I want to buy a blue t-shirt")
    
    # Wait for AI to ask for name, then provide it
    input("\nPress Enter to continue with name...")
    chat(client_id, phone, "My name is Sarah Johnson")
    
    # Wait for AI to ask for email
    input("\nPress Enter to continue with email...")
    chat(client_id, phone, "sarah.johnson@email.com")
    
    # Wait for AI to ask for phone
    input("\nPress Enter to continue with phone...")
    chat(client_id, phone, "+1-555-0123")
    
    # Wait for AI to ask for address
    input("\nPress Enter to continue with address...")
    chat(client_id, phone, "456 Oak Avenue, Los Angeles, 90001, USA")
    
    # AI should now have all details and ask for confirmation
    input("\nPress Enter to confirm order...")
    chat(client_id, phone, "Yes, place the order")
    
    print("\n✅ Demo 1 Complete!")

def demo_all_at_once():
    """
    Demo: User provides all details at once
    """
    print("\n" + "=" * 80)
    print("DEMO 2: All Details Provided at Once")
    print("=" * 80)
    
    client_id = "demo"
    phone = "+9876543210"
    
    clear_conversation(client_id, phone)
    
    # Provide everything in one message
    message = """I want to order the Classic Blue Tee. 
My name is John Smith, email john@example.com, phone +1234567890.
Ship to 123 Main Street, New York, 10001, USA"""
    
    chat(client_id, phone, message)
    
    print("\n✅ Demo 2 Complete!")

def demo_progressive_with_search():
    """
    Demo: Search for product first, then collect details
    """
    print("\n" + "=" * 80)
    print("DEMO 3: Product Search + Progressive Collection")
    print("=" * 80)
    
    client_id = "demo"
    phone = "+5555555555"
    
    clear_conversation(client_id, phone)
    
    # Step 1: Search for products
    chat(client_id, phone, "What blue shirts do you have?")
    
    input("\nPress Enter to select a product...")
    
    # Step 2: Select product
    chat(client_id, phone, "I want the first one")
    
    # AI will now start collecting details
    input("\nAI will now ask for your details. Press Enter to continue...")
    
    chat(client_id, phone, "My name is Alice Brown")
    chat(client_id, phone, "alice.brown@company.com")
    chat(client_id, phone, "+1-444-5678")
    chat(client_id, phone, "789 Pine Street, Chicago, 60601, USA")
    chat(client_id, phone, "Confirm")
    
    print("\n✅ Demo 3 Complete!")

if __name__ == "__main__":
    print("""
╔══════════════════════════════════════════════════════════════════════╗
║         Conversational Order Collection Demo                         ║
║                                                                       ║
║  This script demonstrates 3 ways to collect customer details:        ║
║  1. Natural conversation (AI guides step-by-step)                    ║
║  2. All details at once                                              ║
║  3. Search product first, then collect details                       ║
╚══════════════════════════════════════════════════════════════════════╝
""")
    
    try:
        print("\n🔍 Choose a demo:")
        print("1. Natural conversation (recommended)")
        print("2. All details at once")
        print("3. Product search + progressive collection")
        print("4. Run all demos")
        
        choice = input("\nEnter choice (1-4): ").strip()
        
        if choice == "1":
            demo_natural_conversation()
        elif choice == "2":
            demo_all_at_once()
        elif choice == "3":
            demo_progressive_with_search()
        elif choice == "4":
            demo_natural_conversation()
            demo_all_at_once()
            demo_progressive_with_search()
        else:
            print("Invalid choice")
            
    except KeyboardInterrupt:
        print("\n\n👋 Demo interrupted")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("\nMake sure:")
        print("1. Server is running (python api.py)")
        print("2. Client 'demo' is configured")
        print("3. Shopify credentials are set up")
