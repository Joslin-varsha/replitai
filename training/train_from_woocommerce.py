"""
Train Client AI from WooCommerce Product Catalog

ARCHITECTURE: DIRECT API
- Fetches products DIRECTLY from WooCommerce (not via backend)
- Uses stored credentials: site_url + consumer_key + consumer_secret
- No circular dependencies, no backend API calls needed

Usage:
    python training/train_from_woocommerce.py woo_store_1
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


def fetch_products_from_woocommerce(client_id: str):
    """
    Fetch products directly from WooCommerce API using stored credentials.
    Handles pagination to fetch ALL products (not just first page).
    """
    try:
        # Get client and credentials from manager
        manager = ClientManager()
        client = manager.get_client(client_id)
        
        if not client or not client.get("platform_credentials"):
            print(f"  ❌ No WooCommerce credentials found for client: {client_id}")
            return []
        
        creds = client.get("platform_credentials", {})
        site_url = creds.get("site_url")
        consumer_key = creds.get("consumer_key")
        consumer_secret = creds.get("consumer_secret")
        
        if not site_url or not consumer_key or not consumer_secret:
            print(f"  ❌ Missing WooCommerce credentials (site_url, consumer_key, or consumer_secret)")
            return []
        
        site_url = site_url.rstrip("/")
        print(f"  → Connecting to WooCommerce site: {site_url}")
        
        # Fetch products from WooCommerce REST API with pagination
        all_products = []
        page = 1
        per_page = 100  # Max allowed by WooCommerce
        
        while True:
            url = f"{site_url}/wp-json/wc/v3/products?page={page}&per_page={per_page}"
            
            response = requests.get(
                url,
                auth=(consumer_key, consumer_secret),
                timeout=30
            )
            
            if response.status_code == 200:
                products = response.json()
                
                if not products:
                    # No more products on this page
                    break
                
                all_products.extend(products)
                print(f"  → Fetched page {page}: {len(products)} products (total: {len(all_products)})")
                
                page += 1
            else:
                print(f"  ❌ WooCommerce API Error on page {page}: {response.status_code}")
                if response.text:
                    print(f"     {response.text[:200]}")
                break
        
        print(f"  ✓ Fetched {len(all_products)} total products from WooCommerce")
        return all_products
            
    except Exception as e:
        print(f"  ❌ Error fetching from WooCommerce: {e}")
        return []


def products_to_documents(products: list):
    """Convert products to documents with metadata for embedding.
    
    Intelligently extracts product info from WooCommerce API format.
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
        
        # WooCommerce uses 'price' field directly
        product_price = (product.get('price') or 
                        product.get('regular_price') or 
                        product.get('sale_price') or '0')
        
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
        
        # WooCommerce stores categories as objects
        if product.get('categories'):
            cats = product.get('categories')
            if isinstance(cats, list) and len(cats) > 0:
                cat_names = [c.get('name') for c in cats if isinstance(c, dict)]
                text += f"Category: {', '.join(cat_names)}\n"
        
        if product.get('tags'):
            text += f"Tags: {product.get('tags')}\n"
        
        # WooCommerce uses 'stock_quantity'
        if product.get('stock_quantity') is not None:
            text += f"Stock: {product.get('stock_quantity')} units\n"
        
        # Add variants (for variable products)
        variants = product.get('variations', []) or product.get('variants', [])
        if variants:
            text += f"Available Variants:\n"
            for variant in variants:
                title = variant.get('name') or variant.get('title') or 'Default'
                price = variant.get('price') or product_price
                sku = variant.get('sku') or ''
                stock = variant.get('stock_quantity') or variant.get('inventory_quantity') or 0
                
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
        
        if product.get('categories'):
            cats = product.get('categories')
            if isinstance(cats, list) and len(cats) > 0:
                cat_names = [c.get('name') for c in cats if isinstance(c, dict)]
                metadata["category"] = ', '.join(cat_names)
        
        # Add product URL (WooCommerce permalink)
        if product.get('permalink'):
            metadata["url"] = product.get('permalink')
        
        # Add image URL (first image if available)
        if product.get('image') and isinstance(product.get('image'), dict):
            image_src = product.get('image').get('src')
            if image_src:
                metadata["image"] = image_src
        elif product.get('images') and isinstance(product.get('images'), list) and len(product.get('images', [])) > 0:
            first_image = product.get('images')[0]
            if isinstance(first_image, dict):
                image_src = first_image.get('src')
                if image_src:
                    metadata["image"] = image_src
        
        doc = Document(page_content=text, metadata=metadata)
        documents.append(doc)
    
    return documents


def train_from_woocommerce(client_id: str, api_url: str = None):
    """
    Train AI chatbot from WooCommerce products.
    Fetches directly from WooCommerce API (no circular dependency).
    
    Args:
        client_id: Client identifier
        api_url: Ignored (kept for backwards compatibility)
    """
    print(f"\n{'='*70}")
    print(f"Training AI for {client_id} from WooCommerce")
    print(f"{'='*70}\n")
    
    # Step 1: Verify client exists
    print(f"[1/5] Verifying client exists...")
    print(f"  ✓ Client '{client_id}' verified")
    
    # Step 2: Fetch products directly from WooCommerce
    print(f"\n[2/5] Fetching WooCommerce products...")
    products = fetch_products_from_woocommerce(client_id)
    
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
        print("Usage: python training/train_from_woocommerce.py <client_id> [api_url]")
        print("Example: python training/train_from_woocommerce.py woo_store_1")
        print("Example: python training/train_from_woocommerce.py woo_store_1 http://localhost:5000")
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
    print(f"Training AI for {client_id} from WooCommerce")
    print(f"{'='*70}")
    print(f"\nClient Details:")
    print(f"  - Platform: {client.get('platform')}")
    print(f"  - Has credentials: {bool(client.get('platform_credentials'))}")
    print(f"  - API URL: {api_url}")
    print()
    
    success = train_from_woocommerce(client_id, api_url)
    sys.exit(0 if success else 1)
