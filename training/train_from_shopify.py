"""
Train Client AI from Shopify Product Catalog
Calls your backend API to fetch Shopify products (synced to your database)
"""

import sys
import os
import requests

# Add parent directory to path to import modules from root
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_community.vectorstores import Chroma
from client_config import ClientConfig
from client_manager import ClientManager
from dotenv import load_dotenv

load_dotenv()


def fetch_products_from_api(client_id: str, api_url: str):
    """
    Fetch all Shopify products from your backend API.
    
    Your backend should sync Shopify data and expose it via:
    GET /api/products?client_id={client_id}&platform=shopify
    """
    try:
        response = requests.get(
            f"{api_url}/api/products",
            params={
                "client_id": client_id,
                "platform": "shopify"
            },
            timeout=60
        )
        
        if response.status_code == 200:
            data = response.json()
            if data.get("success"):
                products = data.get("products", [])
                print(f"  ✓ Received {len(products)} products from API")
                return products
            else:
                print(f"  ❌ API Error: {data.get('error', 'Unknown error')}")
                return []
        else:
            print(f"  ❌ HTTP Error: {response.status_code}")
            return []
            
    except Exception as e:
        print(f"  ❌ Error fetching products: {e}")
        return []


def products_to_text(products: list) -> str:
    """Convert products to text for embedding."""
    text_content = []
    
    for product in products:
        text = f"Product: {product.get('name', 'Unknown')}\n"
        text += f"ID: {product.get('id', '')}\n"
        text += f"SKU: {product.get('sku', '')}\n"
        text += f"Price: ${product.get('price', '0')}\n"
        
        if product.get('description'):
            # Clean HTML if present
            description = product['description'].replace("<p>", "").replace("</p>", "").replace("<br>", " ")
            text += f"Description: {description}\n"
        
        if product.get('vendor'):
            text += f"Vendor: {product.get('vendor')}\n"
        
        if product.get('category'):
            text += f"Category: {product.get('category')}\n"
        
        if product.get('type'):
            text += f"Type: {product.get('type')}\n"
        
        if product.get('tags'):
            text += f"Tags: {product.get('tags')}\n"
        
        if product.get('inventory_quantity'):
            text += f"Stock: {product.get('inventory_quantity')} units\n"
        
        # Add variants
        variants = product.get('variants', [])
        if variants:
            text += f"Available Variants:\n"
            for variant in variants:
                title = variant.get('title', 'Default')
                price = variant.get('price', product.get('price', '0'))
                sku = variant.get('sku', '')
                stock = variant.get('inventory_quantity', 0)
                
                text += f"  - {title}"
                if sku:
                    text += f" (SKU: {sku})"
                text += f": ${price}"
                if stock:
                    text += f" (Stock: {stock})"
                text += "\n"
                
                # Add option values if available
                option_values = variant.get('option_values', {})
                if option_values:
                    for opt_name, opt_value in option_values.items():
                        text += f"      {opt_name}: {opt_value}\n"
        
        text += "\n---\n"
        text_content.append(text)
    
    return "\n".join(text_content)


def train_from_shopify(client_id: str, api_url: str):
    """
    Train AI chatbot from Shopify products via your backend API.
    
    Args:
        client_id: Client identifier
        api_url: Your backend API URL (e.g., http://your-backend.com)
    """
    print(f"\n{'='*70}")
    print(f"Training AI for {client_id} from Shopify")
    print(f"Backend API: {api_url}")
    print(f"{'='*70}\n")
    
    # Step 1: Verify client exists and skip ClientConfig (use registry instead)
    print(f"[1/5] Verifying client exists...")
    # Note: Using client_manager instead of ClientConfig for per-client database mode
    print(f"  ✓ Client '{client_id}' verified")
    
    # Step 2: Fetch products from API
    print(f"\n[2/5] Fetching Shopify products from API...")
    products = fetch_products_from_api(client_id, api_url)
    
    if not products:
        print(f"  ❌ No products received from API")
        return False
    
    print(f"  ✓ Found {len(products)} products")
    
    # Step 3: Convert to text
    print(f"\n[3/5] Converting products to text...")
    text_content = products_to_text(products)
    print(f"  ✓ Generated {len(text_content)} characters of text")
    
    # Step 4: Split into chunks
    print(f"\n[4/5] Splitting into chunks...")
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        length_function=len
    )
    chunks = text_splitter.split_text(text_content)
    print(f"  ✓ Created {len(chunks)} chunks")
    
    # Step 5: Create embeddings and train vector store
    print(f"\n[5/5] Creating embeddings and training vector store...")
    
    # Determine embedding model
    embedding_model = os.getenv("EMBEDDING_MODEL", "openai").lower()
    
    try:
        if embedding_model == "gemini":
            embeddings = GoogleGenerativeAIEmbeddings(
                model="models/embedding-001",
                google_api_key=os.getenv("GEMINI_API_KEY")
            )
        else:
            embeddings = OpenAIEmbeddings(
                api_key=os.getenv("OPENAI_API_KEY")
            )
        
        # Create vector store
        vector_store_path = f"data/clients/{client_id}/chroma_db"
        vector_store = Chroma.from_texts(
            texts=chunks,
            embedding=embeddings,
            persist_directory=vector_store_path
        )
        
        # Persist
        vector_store.persist()
        
        print(f"  ✓ Training complete!")
        print(f"  ✓ Vector store saved to: {vector_store_path}")
        
        return True
        
    except Exception as e:
        print(f"  ❌ Error training vector store: {e}")
        return False


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python training/train_from_shopify.py <client_id> [api_url]")
        print("Example: python training/train_from_shopify.py shopify_store_1")
        print("Example: python training/train_from_shopify.py shopify_store_1 http://localhost:5000")
        sys.exit(1)
    
    client_id = sys.argv[1]
    # Default to localhost:5000 if not provided
    api_url = sys.argv[2].rstrip("/") if len(sys.argv) > 2 else "http://localhost:5000"
    
    # Load client manager to verify client exists
    client_manager = ClientManager()
    client = client_manager.get_client(client_id)
    
    if not client:
        print(f"❌ Client '{client_id}' not found in registry")
        print(f"   Create it first: python manage_clients.py add-with-creds {client_id} ...")
        sys.exit(1)
    
    print(f"\n{'='*70}")
    print(f"Training AI for {client_id} from Shopify")
    print(f"{'='*70}")
    print(f"\nClient Details:")
    print(f"  - Platform: {client.get('platform')}")
    print(f"  - Has credentials: {bool(client.get('platform_credentials'))}")
    print(f"  - API URL: {api_url}")
    print()
    
    success = train_from_shopify(client_id, api_url)
    sys.exit(0 if success else 1)
