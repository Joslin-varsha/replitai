"""
Train Client AI from Meta Product Database
Syncs Meta products to RAG vector store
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


def fetch_meta_products(meta_api_url: str = "http://localhost:8001/meta.php"):
    """Fetch all products from Meta database."""
    try:
        response = requests.get(
            meta_api_url,
            params={"action": "search", "q": "*", "limit": 1000},
            timeout=30
        )
        if response.status_code == 200:
            result = response.json()
            if result.get("success"):
                return result.get("results", [])
    except Exception as e:
        print(f"Error fetching Meta products: {e}")
    return []


def get_product_details(product_id: str, meta_api_url: str = "http://localhost:8001/meta.php"):
    """Fetch product details with variants."""
    try:
        response = requests.get(
            meta_api_url,
            params={"action": "product", "id": product_id},
            timeout=10
        )
        if response.status_code == 200:
            result = response.json()
            if result.get("success"):
                return result
    except Exception as e:
        print(f"Error fetching product {product_id}: {e}")
    return None


def products_to_text(products_data: list) -> str:
    """Convert Meta products to text for embedding."""
    text_content = []
    
    for product in products_data:
        # Basic product info
        text = f"Product: {product.get('name', 'Unknown')}\n"
        text += f"ID: {product.get('id', '')}\n"
        text += f"Price: ${product.get('price', 0)}\n"
        
        if product.get('description'):
            text += f"Description: {product.get('description')}\n"
        
        # Add variants info
        if product.get('variants_count', 0) > 0:
            text += f"Available Variants: {product.get('variants_count')}\n"
            if product.get('variants'):
                for variant in product['variants']:
                    text += f"  - {variant.get('variant_type')}: {variant.get('variant_value')} "
                    text += f"(${variant.get('price', 0)})\n"
        
        text += "\n---\n"
        text_content.append(text)
    
    return "\n".join(text_content)


def train_from_meta(client_id: str, meta_api_url: str = "http://localhost:8001/meta.php"):
    """
    Train AI chatbot from Meta product database.
    
    Args:
        client_id: Client identifier
        meta_api_url: Meta API endpoint URL
    """
    print(f"\n{'='*70}")
    print(f"Training AI for {client_id} from Meta Products")
    print(f"{'='*70}\n")
    
    # Step 1: Fetch all Meta products
    print(f"[1/4] Fetching Meta products...")
    products = fetch_meta_products(meta_api_url)
    
    if not products:
        print(f"❌ No products found in Meta database")
        return False
    
    print(f"  ✓ Found {len(products)} products")
    
    # Step 2: Get detailed info (variants) for each product
    print(f"\n[2/4] Fetching product details with variants...")
    detailed_products = []
    for idx, product in enumerate(products):
        product_id = product.get('id')
        details = get_product_details(product_id, meta_api_url)
        
        if details and details.get('success'):
            full_product = details.get('product', {})
            full_product['variants'] = details.get('variants', [])
            full_product['variants_count'] = details.get('variants_count', 0)
            detailed_products.append(full_product)
        else:
            detailed_products.append(product)
        
        if (idx + 1) % 10 == 0:
            print(f"  ... fetched {idx + 1}/{len(products)} products")
    
    print(f"  ✓ Fetched details for {len(detailed_products)} products")
    
    # Step 3: Convert to text for embedding
    print(f"\n[3/4] Converting products to text for embedding...")
    text_content = products_to_text(detailed_products)
    print(f"  ✓ Generated {len(text_content)} characters of text")
    
    # Step 4: Split into chunks
    print(f"\n[4/4] Creating vector database...")
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        length_function=len
    )
    
    chunks = text_splitter.split_text(text_content)
    print(f"  ✓ Created {len(chunks)} chunks")
    
    # Step 5: Create embeddings and store in vector DB
    print(f"\n[5/5] Storing in vector database...")
    
    # Get AI model from config
    config_manager = ClientConfig()
    config = config_manager.get_config(client_id)
    ai_model = config.get("ai_settings", {}).get("model", "openai")
    
    # Create vector store directory
    vector_store_path = f"./data/clients/{client_id}/chroma_db"
    os.makedirs(vector_store_path, exist_ok=True)
    
    try:
        if ai_model == "openai":
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                print(f"❌ OPENAI_API_KEY not set")
                return False
            
            embeddings = OpenAIEmbeddings(api_key=api_key)
            print(f"  ✓ Using OpenAI embeddings")
        else:
            api_key = os.getenv("GEMINI_API_KEY")
            if not api_key:
                print(f"❌ GEMINI_API_KEY not set")
                return False
            
            embeddings = GoogleGenerativeAIEmbeddings(google_api_key=api_key)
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
        print(f"  • Products: {len(detailed_products)}")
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
    if len(sys.argv) < 2:
        print("Usage: python train_from_meta.py <client_id> [meta_api_url]")
        print("Example: python train_from_meta.py acme_corp http://localhost:8001/meta.php")
        sys.exit(1)
    
    client_id = sys.argv[1]
    meta_api_url = sys.argv[2] if len(sys.argv) > 2 else "http://localhost:8001/meta.php"
    
    success = train_from_meta(client_id, meta_api_url)
    sys.exit(0 if success else 1)
