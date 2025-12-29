"""
Train Client AI from Meta Product Database

ARCHITECTURE: VIA BACKEND API
- Calls YOUR BACKEND API at /api/products?client_id=X&platform=meta
- Backend API then calls Meta Catalog API
- Returns products from Meta to training script
- Backend handles Meta authentication

Flow:
    training script → /api/products → backend Meta API → Meta Catalog → products

Storage Architecture:
    - 1 embedding per product (no chunking)
    - Persist locally → Zip → Upload to GCS (async, non-blocking)

Usage:
    python training/train_from_meta.py meta_store_1 http://localhost:5000
"""

import sys
import os
import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from langchain_openai import OpenAIEmbeddings
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_community.vectorstores import Chroma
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
    """
    Convert products to documents with metadata for embedding.
    Creates 1 document per product (no chunking).
    """
    from langchain_core.documents import Document
    
    documents = []
    
    for product in products:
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
        
        if product.get('url'):
            metadata["url"] = product.get('url')
        elif product.get('product_url'):
            metadata["url"] = product.get('product_url')
        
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
    Uses 1 embedding per product (no chunking) for faster training.
    """
    import time
    total_start = time.time()
    
    print(f"\n{'='*70}")
    print(f"Training AI for {client_id} from Meta Products")
    print(f"Backend API: {api_url}")
    print(f"{'='*70}\n")
    
    print(f"[1/4] Verifying client exists...")
    print(f"  ✓ Client '{client_id}' verified")
    
    print(f"\n[2/4] Fetching Meta products from API...")
    step_start = time.time()
    products = fetch_products_from_api(client_id, api_url)
    fetch_time = time.time() - step_start
    
    if not products:
        print(f"  ❌ No products received from API")
        return False
    
    print(f"  ✓ Found {len(products)} products ({fetch_time:.2f}s)")
    
    print(f"\n[3/4] Converting products to documents (1 per product, no chunking)...")
    step_start = time.time()
    documents = products_to_documents(products)
    doc_time = time.time() - step_start
    print(f"  ✓ Created {len(documents)} documents ({doc_time:.2f}s)")
    
    print(f"\n[4/4] Creating embeddings and training vector store...")
    
    embedding_model = os.getenv("EMBEDDING_MODEL", "openai").lower()
    
    try:
        step_start = time.time()
        if embedding_model == "gemini":
            embeddings = GoogleGenerativeAIEmbeddings(
                model="models/embedding-001",
                google_api_key=os.getenv("GEMINI_API_KEY")
            )
            print(f"  → Using Gemini embeddings")
        else:
            embeddings = OpenAIEmbeddings(
                model="text-embedding-3-small",
                api_key=os.getenv("OPENAI_API_KEY")
            )
            print(f"  → Using OpenAI text-embedding-3-small (fast model)")
        init_time = time.time() - step_start
        print(f"  ✓ Embeddings initialized ({init_time:.2f}s)")
        
        vector_store_path = f"data/clients/{client_id}/chroma_db"
        
        import shutil
        if os.path.exists(vector_store_path):
            shutil.rmtree(vector_store_path)
        os.makedirs(vector_store_path, exist_ok=True)
        
        step_start = time.time()
        vector_store = Chroma.from_documents(
            documents=documents,
            embedding=embeddings,
            persist_directory=vector_store_path,
            collection_name="products"
        )
        embed_time = time.time() - step_start
        print(f"  ✓ Embeddings created ({embed_time:.2f}s) - {embed_time/len(documents):.2f}s per product")
        
        step_start = time.time()
        vector_store.persist()
        persist_time = time.time() - step_start
        print(f"  ✓ Vector store persisted ({persist_time:.2f}s)")
        
        total_time = time.time() - total_start
        print(f"\n{'='*70}")
        print(f"✅ Training Complete!")
        print(f"{'='*70}")
        print(f"  📊 Timing Summary:")
        print(f"     - Fetch products:    {fetch_time:.2f}s")
        print(f"     - Create documents:  {doc_time:.2f}s")
        print(f"     - Init embeddings:   {init_time:.2f}s")
        print(f"     - Generate vectors:  {embed_time:.2f}s ({len(documents)} products)")
        print(f"     - Persist to disk:   {persist_time:.2f}s")
        print(f"     - TOTAL:             {total_time:.2f}s")
        print(f"{'='*70}")
        
        try:
            from gcs_storage import gcs_storage
            if gcs_storage.use_gcs:
                print(f"\n[ASYNC] Starting background GCS upload...")
                gcs_storage.sync_to_gcs_async(client_id)
                print(f"  ✓ Training finished! GCS upload continues in background.")
        except Exception as e:
            print(f"  ⚠️ GCS sync skipped: {e}")
        
        return True
        
    except Exception as e:
        print(f"  ❌ Error training vector store: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python training/train_from_meta.py <client_id> [api_url]")
        print("Example: python training/train_from_meta.py meta_store_1")
        print("Example: python training/train_from_meta.py meta_store_1 http://localhost:5000")
        sys.exit(1)
    
    client_id = sys.argv[1]
    api_url = sys.argv[2].rstrip("/") if len(sys.argv) > 2 else "http://localhost:5000"
    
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
