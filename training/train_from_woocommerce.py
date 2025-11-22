"""
Train Client AI from WooCommerce Product Catalog
Syncs WooCommerce products to RAG vector store
"""

import sys
import os
import requests
from requests.auth import HTTPBasicAuth
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_community.vectorstores import Chroma
from client_config import ClientConfig
from dotenv import load_dotenv

load_dotenv()


def fetch_woocommerce_products(api_url: str, consumer_key: str, consumer_secret: str):
    """Fetch all products from WooCommerce."""
    products = []
    api_url = api_url.rstrip("/")
    auth = HTTPBasicAuth(consumer_key, consumer_secret)
    
    try:
        page = 1
        per_page = 100
        
        while True:
            url = f"{api_url}/wp-json/wc/v3/products"
            params = {"per_page": per_page, "page": page}
            
            response = requests.get(url, auth=auth, params=params, timeout=30)
            
            if response.status_code == 200:
                page_products = response.json()
                if not page_products:
                    break
                
                products.extend(page_products)
                page += 1
            else:
                print(f"Error: {response.status_code}")
                break
        
        return products
    except Exception as e:
        print(f"Error fetching WooCommerce products: {e}")
        return []


def products_to_text(products: list) -> str:
    """Convert WooCommerce products to text for embedding."""
    text_content = []
    
    for product in products:
        text = f"Product: {product.get('name', 'Unknown')}\n"
        text += f"ID: {product.get('id', '')}\n"
        text += f"Price: ${product.get('price', '0')}\n"
        
        if product.get('short_description'):
            description = product['short_description'].replace("<p>", "").replace("</p>", "").replace("<br>", " ")
            text += f"Description: {description}\n"
        
        if product.get('description'):
            description = product['description'].replace("<p>", "").replace("</p>", "").replace("<br>", " ")
            if len(description) < 500:
                text += f"Details: {description}\n"
        
        if product.get('categories'):
            categories = ", ".join([cat.get('name', '') for cat in product['categories']])
            text += f"Categories: {categories}\n"
        
        if product.get('tags'):
            tags = ", ".join([tag.get('name', '') for tag in product['tags']])
            text += f"Tags: {tags}\n"
        
        # Add variants/attributes
        if product.get('attributes'):
            text += f"Options:\n"
            for attr in product['attributes']:
                text += f"  - {attr.get('name', '')}: {', '.join(attr.get('options', []))}\n"
        
        text += "\n---\n"
        text_content.append(text)
    
    return "\n".join(text_content)


def train_from_woocommerce(client_id: str, api_url: str, consumer_key: str, consumer_secret: str):
    """
    Train AI chatbot from WooCommerce product catalog.
    
    Args:
        client_id: Client identifier
        api_url: WooCommerce store URL
        consumer_key: WooCommerce consumer key
        consumer_secret: WooCommerce consumer secret
    """
    print(f"\n{'='*70}")
    print(f"Training AI for {client_id} from WooCommerce")
    print(f"{'='*70}\n")
    
    # Step 1: Fetch all WooCommerce products
    print(f"[1/4] Fetching WooCommerce products...")
    products = fetch_woocommerce_products(api_url, consumer_key, consumer_secret)
    
    if not products:
        print(f"❌ No products found in WooCommerce store")
        return False
    
    print(f"  ✓ Found {len(products)} products")
    
    # Step 2: Convert to text for embedding
    print(f"\n[2/4] Converting products to text for embedding...")
    text_content = products_to_text(products)
    print(f"  ✓ Generated {len(text_content)} characters of text")
    
    # Step 3: Split into chunks
    print(f"\n[3/4] Splitting into chunks...")
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        length_function=len
    )
    
    chunks = text_splitter.split_text(text_content)
    print(f"  ✓ Created {len(chunks)} chunks")
    
    # Step 4: Create embeddings and store in vector DB
    print(f"\n[4/4] Creating vector database...")
    
    # Get AI model from config
    config_manager = ClientConfig()
    config = config_manager.get_config(client_id)
    ai_model = config.get("ai_settings", {}).get("model", "openai")
    
    # Create vector store directory
    vector_store_path = f"./data/clients/{client_id}/chroma_db"
    os.makedirs(vector_store_path, exist_ok=True)
    
    try:
        if ai_model == "openai":
            api_key_env = os.getenv("OPENAI_API_KEY")
            if not api_key_env:
                print(f"❌ OPENAI_API_KEY not set")
                return False
            
            embeddings = OpenAIEmbeddings(api_key=api_key_env)
            print(f"  ✓ Using OpenAI embeddings")
        else:
            api_key_env = os.getenv("GEMINI_API_KEY")
            if not api_key_env:
                print(f"❌ GEMINI_API_KEY not set")
                return False
            
            embeddings = GoogleGenerativeAIEmbeddings(google_api_key=api_key_env)
            print(f"  ✓ Using Gemini embeddings")
        
        # Create vector store
        vector_store = Chroma.from_texts(
            texts=chunks,
            embedding=embeddings,
            persist_directory=vector_store_path
        )
        
        print(f"  ✓ Vector store created: {vector_store_path}")
        print(f"  ✓ Stored {len(chunks)} chunks in ChromaDB")
        
        print(f"\n{'='*70}")
        print(f"✅ Training complete!")
        print(f"{'='*70}\n")
        print(f"Summary:")
        print(f"  • Products: {len(products)}")
        print(f"  • Chunks: {len(chunks)}")
        print(f"  • Vector Store: {vector_store_path}")
        print(f"  • Model: {ai_model}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error creating vector store: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Usage: python train_from_woocommerce.py <client_id> <api_url> <consumer_key> <consumer_secret>")
        print("Example: python train_from_woocommerce.py acme_corp https://mystore.com ck_... cs_...")
        sys.exit(1)
    
    client_id = sys.argv[1]
    api_url = sys.argv[2]
    consumer_key = sys.argv[3]
    consumer_secret = sys.argv[4] if len(sys.argv) > 4 else ""
    
    success = train_from_woocommerce(client_id, api_url, consumer_key, consumer_secret)
    sys.exit(0 if success else 1)
