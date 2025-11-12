"""
Client Training Script
Script to crawl a client's website and train the AI agent.
"""

import os
import sys
from dotenv import load_dotenv

from src.website_crawler import WebsiteCrawler
from src.content_processor import ContentProcessor
from src.client_manager import ClientManager
from src.ai_agent import OpenAIAgent, GeminiAgent

load_dotenv()


def train_client(client_id: str, max_pages: int = 50):
    """
    Train AI agent for a specific client.
    
    Args:
        client_id: Client ID to train
        max_pages: Maximum pages to crawl
    """
    client_manager = ClientManager()
    client_info = client_manager.get_client(client_id)
    
    if not client_info:
        print(f"Client {client_id} not found")
        return False
    
    print(f"\n=== Training AI for {client_info['name']} ===")
    print(f"Website: {client_info['website_url']}")
    print(f"AI Model: {client_info['ai_model']}")
    print()
    
    crawler = WebsiteCrawler(max_pages=max_pages)
    print("Step 1: Crawling website...")
    crawled_data = crawler.crawl_website(client_info['website_url'])
    
    if not crawled_data:
        print("No data crawled. Exiting.")
        return False
    
    processor = ContentProcessor()
    print("\nStep 2: Processing content...")
    documents = processor.process_crawled_data(crawled_data)
    
    print("\nStep 3: Chunking documents...")
    chunked_docs = processor.chunk_documents(documents)
    
    print("\nStep 4: Creating AI agent and training...")
    ai_model = client_info.get('ai_model', 'openai')
    vector_store_path = client_info.get('vector_store_path')
    
    if vector_store_path:
        os.makedirs(vector_store_path, exist_ok=True)
    
    if ai_model == 'openai':
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            print("Error: OPENAI_API_KEY not found in environment")
            return False
        
        from langchain_openai import OpenAIEmbeddings
        embeddings = OpenAIEmbeddings(api_key=api_key)
        
    elif ai_model == 'gemini':
        api_key = os.getenv('GEMINI_API_KEY')
        if not api_key:
            print("Error: GEMINI_API_KEY not found in environment")
            return False
        
        from langchain_google_genai import GoogleGenerativeAIEmbeddings
        embeddings = GoogleGenerativeAIEmbeddings(
            google_api_key=api_key,
            model="models/embedding-001"
        )
    else:
        print(f"Unknown AI model: {ai_model}")
        return False
    
    vectorstore = processor.create_vector_store(
        chunked_docs,
        embeddings,
        persist_directory=vector_store_path
    )
    
    client_manager.update_crawl_time(client_id)
    
    print(f"\n✓ Training completed successfully!")
    print(f"Vector store saved to: {vector_store_path}")
    print(f"Total chunks: {len(chunked_docs)}")
    
    return True


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage: python train_client.py <client_id> [max_pages]")
        print("\nExample: python train_client.py client1 50")
        sys.exit(1)
    
    client_id = sys.argv[1]
    max_pages = int(sys.argv[2]) if len(sys.argv) > 2 else 50
    
    success = train_client(client_id, max_pages)
    
    if not success:
        sys.exit(1)


if __name__ == "__main__":
    main()
