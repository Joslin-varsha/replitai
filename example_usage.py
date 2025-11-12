"""
Example Usage Script
Demonstrates how to use the WhatsApp chatbot system.
"""

import os
from dotenv import load_dotenv

from src.website_crawler import WebsiteCrawler
from src.content_processor import ContentProcessor
from src.ai_agent import OpenAIAgent, GeminiAgent
from src.client_manager import ClientManager

load_dotenv()


def example_crawl_and_train():
    """Example: Crawl a website and train an AI agent."""
    print("=== Example: Crawl and Train ===\n")
    
    website_url = "https://example.com"
    
    print(f"1. Crawling {website_url}...")
    crawler = WebsiteCrawler(max_pages=10, delay=1.0)
    crawled_data = crawler.crawl_website(website_url)
    print(f"   Crawled {len(crawled_data)} pages\n")
    
    print("2. Processing content...")
    processor = ContentProcessor(chunk_size=1000, chunk_overlap=200)
    documents = processor.process_crawled_data(crawled_data)
    chunked_docs = processor.chunk_documents(documents)
    print(f"   Created {len(chunked_docs)} chunks\n")
    
    print("3. Training AI agent...")
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        agent = OpenAIAgent(api_key=api_key, persist_directory="./data/example_db")
        
        from langchain_openai import OpenAIEmbeddings
        embeddings = OpenAIEmbeddings(api_key=api_key)
        
        vectorstore = processor.create_vector_store(
            chunked_docs,
            embeddings,
            persist_directory="./data/example_db"
        )
        
        agent.update_vectorstore(vectorstore)
        print("   Training completed!\n")
        
        print("4. Testing the agent...")
        response = agent.answer_question("What is this website about?")
        print(f"   Q: What is this website about?")
        print(f"   A: {response['answer'][:200]}...\n")
    else:
        print("   OPENAI_API_KEY not found in environment\n")


def example_client_management():
    """Example: Manage clients."""
    print("=== Example: Client Management ===\n")
    
    client_manager = ClientManager()
    
    print("1. Adding a client...")
    client_manager.add_client(
        client_id="demo_client",
        name="Demo Store",
        website_url="https://demo-store.com",
        whatsapp_number="+1234567890",
        ai_model="openai"
    )
    
    print("\n2. Listing clients...")
    clients = client_manager.list_clients()
    for client in clients:
        print(f"   - {client['name']} ({client['client_id']})")
    
    print("\n3. Getting client by WhatsApp number...")
    client_info = client_manager.get_client_by_whatsapp("+1234567890")
    if client_info:
        print(f"   Found: {client_info['name']}")
    
    print("\n4. Removing client...")
    client_manager.remove_client("demo_client")
    print("   Client removed\n")


def example_ai_query():
    """Example: Query an AI agent."""
    print("=== Example: AI Query ===\n")
    
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("OPENAI_API_KEY not found. Please set it in .env file")
        return
    
    print("1. Loading AI agent...")
    agent = OpenAIAgent(api_key=api_key, persist_directory="./data/example_db")
    
    print("\n2. Asking questions...")
    questions = [
        "What products do you offer?",
        "What are your prices?",
        "How can I contact you?"
    ]
    
    for q in questions:
        print(f"\n   Q: {q}")
        response = agent.answer_question(q)
        print(f"   A: {response['answer'][:150]}...")


if __name__ == "__main__":
    print("WhatsApp AI Chatbot - Example Usage\n")
    print("=" * 50)
    print()
    
    print("Choose an example to run:")
    print("1. Crawl and Train")
    print("2. Client Management")
    print("3. AI Query (requires trained data)")
    print()
    
    choice = input("Enter choice (1-3): ")
    print()
    
    if choice == "1":
        example_crawl_and_train()
    elif choice == "2":
        example_client_management()
    elif choice == "3":
        example_ai_query()
    else:
        print("Invalid choice")
