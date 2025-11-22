"""
Train Client AI from Shopify Product Catalog
Syncs Shopify products to RAG vector store
"""

import sys
import os
import requests
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_community.vectorstores import Chroma
from client_config import ClientConfig
from dotenv import load_dotenv

load_dotenv()


def fetch_shopify_products(store_name: str, api_key: str, api_secret: str):
    """Fetch all products from Shopify."""
    products = []
    base_url = f"https://{store_name}.myshopify.com/admin/api/2024-01"
    headers = {
        "X-Shopify-Access-Token": api_key,
        "Content-Type": "application/json"
    }
    
    try:
        url = f"{base_url}/products.json"
        params = {"limit": 250}
        
        while url:
            response = requests.get(url, headers=headers, params=params, timeout=30)
            if response.status_code == 200:
                data = response.json()
                products.extend(data.get("products", []))
                
                # Check for next page
                link_header = response.headers.get("Link", "")
                url = None
                if "rel=\"next\"" in link_header:
                    parts = link_header.split(",")
                    for part in parts:
                        if "rel=\"next\"" in part:
                            url = part.split(";")[0].strip().strip("<>")
                            break
                params = {}  # Reset params for next iteration
            else:
                print(f"Error: {response.status_code}")
                break
        
        return products
    except Exception as e:
        print(f"Error fetching Shopify products: {e}")
        return []


def products_to_text(products: list) -> str:
    """Convert Shopify products to text for embedding."""
    text_content = []
    
    for product in products:
        text = f"Product: {product.get('title', 'Unknown')}\n"
        text += f"ID: {product.get('id', '')}\n"
        
        if product.get('body_html'):
            description = product['body_html'].replace("<p>", "").replace("</p>", "").replace("<br>", " ")
            text += f"Description: {description}\n"
        
        if product.get('vendor'):
            text += f"Vendor: {product.get('vendor')}\n"
        
        if product.get('product_type'):
            text += f"Type: {product.get('product_type')}\n"
        
        if product.get('tags'):
            text += f"Tags: {product.get('tags')}\n"
        
        # Add variants
        variants = product.get('variants', [])
        if variants:
            text += f"Available Variants:\n"
            for variant in variants:
                text += f"  - {variant.get('title', 'Default')}: ${variant.get('price', '0')}"
                if variant.get('inventory_quantity'):
                    text += f" (Stock: {variant.get('inventory_quantity')})"
                text += "\n"
        
        text += "\n---\n"
        text_content.append(text)
    
    return "\n".join(text_content)


def train_from_shopify(client_id: str, store_name: str, api_key: str, api_secret: str):
    """
    Train AI chatbot from Shopify product catalog.
    
    Args:
        client_id: Client identifier
        store_name: Shopify store name
        api_key: Shopify API key
        api_secret: Shopify API secret (not used for REST API but kept for consistency)
    """
    print(f"\n{'='*70}")
    print(f"Training AI for {client_id} from Shopify")
    print(f"{'='*70}\n")
    
    # Step 1: Fetch all Shopify products
    print(f"[1/4] Fetching Shopify products...")
    products = fetch_shopify_products(store_name, api_key, api_secret)
    
    if not products:
        print(f"❌ No products found in Shopify store")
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
        print("Usage: python train_from_shopify.py <client_id> <store_name> <api_key>")
        print("Example: python train_from_shopify.py acme_corp mystore shpua_...")
        sys.exit(1)
    
    client_id = sys.argv[1]
    store_name = sys.argv[2]
    api_key = sys.argv[3]
    
    success = train_from_shopify(client_id, store_name, api_key, "")
    sys.exit(0 if success else 1)
