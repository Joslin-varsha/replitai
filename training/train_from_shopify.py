"""
Train Client AI from Shopify Product Catalog

ARCHITECTURE: DIRECT API
- Fetches products DIRECTLY from Shopify (not via backend)
- Uses stored credentials: store_url + access_token
- No circular dependencies, no backend API calls needed

Usage:
    python training/train_from_shopify.py shopify_store_1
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


def fetch_products_from_shopify(client_id: str):
    """
    Fetch products directly from Shopify API using stored credentials.
    Handles pagination to fetch ALL products (not just first page).
    """
    try:
        # Get client and credentials from manager
        manager = ClientManager()
        client = manager.get_client(client_id)
        
        if not client or not client.get("platform_credentials"):
            print(f"  ❌ No Shopify credentials found for client: {client_id}")
            return []
        
        creds = client.get("platform_credentials", {})
        store_url = creds.get("store_url")
        access_token = creds.get("access_token")
        
        if not store_url or not access_token:
            print(f"  ❌ Missing Shopify credentials (store_url or access_token)")
            return []
        
        # Extract store name from store_url (e.g., ujz3xw-fj from ujz3xw-fj.myshopify.com)
        store_name = store_url.replace("https://", "").replace(".myshopify.com", "")
        
        print(f"  → Connecting to Shopify store: {store_name}")
        
        # Fetch products from Shopify REST API with cursor-based pagination
        headers = {
            "X-Shopify-Access-Token": access_token
        }
        
        all_products = []
        limit = 250  # Max allowed by Shopify
        since_id = None
        batch = 1
        
        while True:
            # Shopify uses cursor-based pagination with since_id, not page numbers
            url = f"https://{store_name}.myshopify.com/admin/api/2024-01/products.json?limit={limit}"
            if since_id:
                url += f"&since_id={since_id}"
            
            response = requests.get(url, headers=headers, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                products = data.get("products", [])
                
                if not products:
                    # No more products
                    break
                
                all_products.extend(products)
                print(f"  → Fetched batch {batch}: {len(products)} products (total: {len(all_products)})")
                
                # Get last product ID for cursor-based pagination
                since_id = products[-1]['id']
                batch += 1
            else:
                print(f"  ❌ Shopify API Error: {response.status_code}")
                if response.text:
                    print(f"     {response.text[:200]}")
                break
        
        print(f"  ✓ Fetched {len(all_products)} total products from Shopify")
        return all_products
            
    except Exception as e:
        print(f"  ❌ Error fetching from Shopify: {e}")
        return []


def products_to_documents(products: list, store_url: str = None):
    """Convert products to documents with metadata for embedding.
    
    Intelligently extracts product info from different API formats:
    - Shopify: title, variants with prices/skus
    - WooCommerce: name/title, price field
    - Generic: name or title, any available fields
    
    Args:
        products: List of product dictionaries
        store_url: Store URL for constructing product URLs (Shopify only)
    """
    from langchain_core.documents import Document
    
    documents = []
    
    for product in products:
        # Intelligently extract product name (try different field names)
        product_name = (product.get('title') or 
                       product.get('name') or 
                       product.get('product_name') or 
                       'Unknown')
        
        product_id = str(product.get('id', ''))
        
        # Try to get first variant's price/sku if top-level not available
        variants = product.get('variants', [])
        first_variant = variants[0] if variants else {}
        
        product_sku = (product.get('sku') or 
                      first_variant.get('sku') or 
                      '')
        
        product_price = (product.get('price') or 
                        first_variant.get('price') or 
                        '0')
        
        text = f"Product: {product_name}\n"
        text += f"ID: {product_id}\n"
        if product_sku:
            text += f"SKU: {product_sku}\n"
        text += f"Price: ${product_price}\n"
        
        # Try different description field names
        description = (product.get('description') or 
                      product.get('body_html') or 
                      product.get('short_description') or '')
        if description:
            # Clean HTML if present
            description = (description.replace("<p>", "")
                                     .replace("</p>", "")
                                     .replace("<br>", " ")
                                     .replace("<br/>", " "))
            text += f"Description: {description[:500]}\n"
        
        if product.get('vendor'):
            text += f"Vendor: {product.get('vendor')}\n"
        
        if product.get('category') or product.get('categories'):
            cat = product.get('category') or product.get('categories')
            text += f"Category: {cat}\n"
        
        if product.get('type') or product.get('product_type'):
            prod_type = product.get('type') or product.get('product_type')
            text += f"Type: {prod_type}\n"
        
        if product.get('tags'):
            text += f"Tags: {product.get('tags')}\n"
        
        if product.get('inventory_quantity') or product.get('stock_quantity'):
            stock = product.get('inventory_quantity') or product.get('stock_quantity')
            text += f"Stock: {stock} units\n"
        
        # Add variants
        if variants:
            text += f"Available Variants:\n"
            for variant in variants:
                title = variant.get('title') or 'Default'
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
        
        # Create document with metadata (only include non-empty fields)
        metadata = {
            "product": product_name,
            "product_id": product_id,
        }
        if product_sku:
            metadata["sku"] = product_sku
        if product_price and product_price != '0':
            metadata["price"] = f"${product_price}"
        if product.get('vendor'):
            metadata["vendor"] = product.get('vendor')
        if product.get('category') or product.get('categories'):
            metadata["category"] = str(product.get('category') or product.get('categories'))
        
        # Add product URL (Shopify format: store.myshopify.com/products/handle)
        if product.get('handle') and store_url:
            store_name = (store_url or "").replace("https://", "").replace(".myshopify.com", "")
            if store_name:
                metadata["url"] = f"https://{store_name}.myshopify.com/products/{product.get('handle')}"
        
        # Add image URL (first image if available)
        if product.get('image') and isinstance(product.get('image'), dict):
            image_src = product.get('image').get('src')
            if image_src:
                metadata["image"] = image_src
        elif product.get('images') and isinstance(product.get('images'), list) and len(product.get('images', [])) > 0:
            image_src = product.get('images')[0].get('src', '') if isinstance(product.get('images')[0], dict) else ''
            if image_src:
                metadata["image"] = image_src
        
        doc = Document(page_content=text, metadata=metadata)
        documents.append(doc)
    
    return documents


def train_from_shopify(client_id: str, api_url: str = None):
    """
    Train AI chatbot from Shopify products.
    Fetches directly from Shopify API (no circular dependency).
    
    Args:
        client_id: Client identifier
        api_url: Ignored (kept for backwards compatibility)
    """
    print(f"\n{'='*70}")
    print(f"Training AI for {client_id} from Shopify")
    print(f"{'='*70}\n")
    
    # Step 1: Verify client exists
    print(f"[1/5] Verifying client exists...")
    print(f"  ✓ Client '{client_id}' verified")
    
    # Step 2: Fetch products directly from Shopify
    print(f"\n[2/5] Fetching Shopify products...")
    products = fetch_products_from_shopify(client_id)
    
    if not products:
        print(f"  ❌ No products received from API")
        return False
    
    print(f"  ✓ Found {len(products)} products")
    
    # Step 3: Convert to documents with metadata
    print(f"\n[3/5] Converting products to documents...")
    # Get store URL from client config for URL construction
    manager = ClientManager()
    client = manager.get_client(client_id)
    store_url = client.get("platform_credentials", {}).get("store_url") if client else None
    documents = products_to_documents(products, store_url)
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
