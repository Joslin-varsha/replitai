"""
Train Client AI from Meta Product Database

ARCHITECTURE: VIA BACKEND API
- Calls YOUR BACKEND API at /api/products?client_id=X&platform=meta
- Backend API then calls Meta Catalog API
- Returns products from Meta to training script
- Backend handles Meta authentication

Flow:
    training script → /api/products → backend Meta API → Meta Catalog → products

Usage:
    python training/train_from_meta.py meta_store_1 http://localhost:5000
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
    Fetch Meta products from your backend API.
    Backend handles Meta API integration and sends us the products.
    """
    try:
        response = requests.get(
            f"{api_url}/api/products",
            params={
                "client_id": client_id,
                "platform": "meta"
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


def products_to_documents(products: list):
    """Convert products to documents with metadata for embedding.
    
    Intelligently extracts product info from different API formats including Meta.
    """
    from langchain_core.documents import Document
    
    documents = []
    
    for product in products:
        # Intelligently extract product name
        product_name = (product.get('name') or 
                       product.get('title') or 
                       product.get('product_name') or 
                       'Unknown')
        
        product_id = str(product.get('id', ''))
        product_sku = product.get('sku') or ''
        product_price = (product.get('price') or 
                        product.get('retail_price') or
                        product.get('regular_price') or '0')
        
        text = f"Product: {product_name}\n"
        text += f"ID: {product_id}\n"
        if product_sku:
            text += f"SKU: {product_sku}\n"
        text += f"Price: ${product_price}\n"
        
        # Try different description field names
        description = (product.get('description') or 
                      product.get('short_description') or '')
        if description:
            description = (description.replace("<p>", "")
                                     .replace("</p>", "")
                                     .replace("<br>", " ")
                                     .replace("<br/>", " "))
            text += f"Description: {description[:500]}\n"
        
        if product.get('category') or product.get('categories'):
            cat = product.get('category') or product.get('categories')
            text += f"Category: {cat}\n"
        
        if product.get('tags'):
            text += f"Tags: {product.get('tags')}\n"
        
        if product.get('inventory_quantity') or product.get('stock_quantity'):
            stock = product.get('inventory_quantity') or product.get('stock_quantity')
            text += f"Stock: {stock} units\n"
        
        if product.get('availability'):
            text += f"Availability: {product.get('availability')}\n"
        
        # Add variants
        variants = product.get('variants', [])
        if variants:
            text += f"Available Variants:\n"
            for variant in variants:
                title = variant.get('name') or variant.get('title') or 'Default'
                price = variant.get('price') or product_price
                sku = variant.get('sku') or ''
                stock = variant.get('inventory_quantity') or variant.get('stock_quantity') or 0
                
                text += f"  - {title}"
                if sku:
                    text += f" (SKU: {sku})"
                text += f": ${price}"
                if stock:
                    text += f" (Stock: {stock})"
                text += "\n"
        
        text += "\n---\n"
        
        # Create metadata with only non-empty fields
        metadata = {
            "product": product_name,
            "product_id": product_id,
        }
        if product_sku:
            metadata["sku"] = product_sku
        if product_price and product_price != '0':
            metadata["price"] = f"${product_price}"
        if product.get('category') or product.get('categories'):
            metadata["category"] = str(product.get('category') or product.get('categories'))
        
        # Add product URL (from Meta product_url or url field)
        if product.get('url'):
            metadata["url"] = product.get('url')
        elif product.get('product_url'):
            metadata["url"] = product.get('product_url')
        
        # Add image URL (first image if available)
        if product.get('image') and isinstance(product.get('image'), dict):
            image_url = product.get('image').get('url')
            if image_url:
                metadata["image"] = image_url
        elif product.get('image_url'):
            metadata["image"] = product.get('image_url')
        elif product.get('images') and isinstance(product.get('images'), list) and len(product.get('images', [])) > 0:
            first_image = product.get('images')[0]
            if isinstance(first_image, dict):
                image_url = first_image.get('url')
                if image_url:
                    metadata["image"] = image_url
        
        doc = Document(page_content=text, metadata=metadata)
        documents.append(doc)
    
    return documents


def train_from_meta(client_id: str, api_url: str):
    """
    Train AI chatbot from Meta products via backend API.
    Backend handles Meta API integration.
    
    Args:
        client_id: Client identifier
        api_url: Backend API URL
    """
    print(f"\n{'='*70}")
    print(f"Training AI for {client_id} from Meta Products")
    print(f"Backend API: {api_url}")
    print(f"{'='*70}\n")
    
    # Step 1: Verify client exists
    print(f"[1/5] Verifying client exists...")
    print(f"  ✓ Client '{client_id}' verified")
    
    # Step 2: Fetch products from backend API
    print(f"\n[2/5] Fetching Meta products from API...")
    products = fetch_products_from_api(client_id, api_url)
    
    if not products:
        print(f"  ❌ No products received from API")
        return False
    
    print(f"  ✓ Found {len(products)} products")
    
    # Step 3: Convert to documents with metadata
    print(f"\n[3/5] Converting products to documents...")
    documents = products_to_documents(products)
    print(f"  ✓ Created {len(documents)} documents with metadata")
    
    # Step 4: Split into chunks while preserving metadata
    print(f"\n[4/5] Splitting into chunks...")
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=2000,
        chunk_overlap=100,
        length_function=len
    )
    split_docs = text_splitter.split_documents(documents)
    print(f"  ✓ Created {len(split_docs)} chunks (optimized for speed)")
    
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
        
        # Create vector store with documents (preserves metadata)
        vector_store_path = f"data/clients/{client_id}/chroma_db"
        vector_store = Chroma.from_documents(
            documents=split_docs,
            embedding=embeddings,
            persist_directory=vector_store_path,
            collection_name="products"
        )
        
        # Persist locally
        vector_store.persist()
        
        print(f"  ✓ Training complete!")
        print(f"  ✓ Vector store saved to: {vector_store_path}")
        
        # Sync to GCS if running in production (GCP)
        try:
            from gcs_storage import gcs_storage
            if gcs_storage.use_gcs:
                print(f"\n[6/6] Syncing to Google Cloud Storage...")
                if gcs_storage.sync_to_gcs(client_id):
                    print(f"  ✓ Synced to GCS for persistence!")
                else:
                    print(f"  ⚠️ GCS sync failed, data may not persist after restart")
        except Exception as e:
            print(f"  ⚠️ GCS sync skipped: {e}")
        
        return True
        
    except Exception as e:
        print(f"  ❌ Error training vector store: {e}")
        return False


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python training/train_from_meta.py <client_id> [api_url]")
        print("Example: python training/train_from_meta.py meta_store_1")
        print("Example: python training/train_from_meta.py meta_store_1 http://localhost:5000")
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
    print(f"Training AI for {client_id} from Meta")
    print(f"{'='*70}")
    print(f"\nClient Details:")
    print(f"  - Platform: {client.get('platform')}")
    print(f"  - Has credentials: {bool(client.get('platform_credentials'))}")
    print(f"  - API URL: {api_url}")
    print()
    
    success = train_from_meta(client_id, api_url)
    sys.exit(0 if success else 1)
