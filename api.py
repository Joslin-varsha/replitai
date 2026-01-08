"""
WhatsApp AI Chatbot API - SaaS Ready
Multi-tenant system with complete data isolation
Just send: client_id, user_id, message → Get response
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks, UploadFile, File, Form, Request
from pydantic import BaseModel, Field, validator
from typing import Optional, Dict, Any, List
import os
import sys
import requests
from dotenv import load_dotenv

from chat_controller import ChatController
from client_manager import get_client_from_headers, validate_client_headers, ensure_client_directory
from gcs_storage import gcs_storage
from pinecone_storage import pinecone_storage

# Add training scripts to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'training'))

# Load .env file - reads PORTAL_API_URL and all other keys
load_dotenv()

app = FastAPI(title="WhatsApp AI Chatbot", version="3.0.0")
chat_controller = ChatController()


@app.on_event("startup")
async def startup_event():
    """
    Startup event - vectors stored in Pinecone cloud, no local restore needed.
    """
    print("[STARTUP] Server ready - using Pinecone cloud for vectors")


class ChatRequest(BaseModel):
    """Chat Request - client_id comes from X-Client-ID header."""
    user_id: str = Field(..., description="Customer/WhatsApp ID (e.g., '+1234567890')", min_length=1)
    message: str = Field(..., description="Customer message", min_length=1)
    
    @validator('user_id', 'message')
    def no_empty_strings(cls, v):
        if not v or not v.strip():
            raise ValueError('Cannot be empty')
        return v.strip()


class CreateClientRequest(BaseModel):
    """Request to create a new client with platform and credentials."""
    client_id: str = Field(..., description="Unique client identifier (e.g., 'shopify_store_1')", min_length=1)
    name: str = Field(..., description="Client business name", min_length=1)
    website_url: str = Field(..., description="Client's website URL", min_length=1)
    whatsapp_number: str = Field(..., description="Contact WhatsApp number", min_length=1)
    platform: Optional[str] = Field(None, description="Platform type (shopify, woocommerce, meta, custom)")
    ai_model: str = Field("openai", description="AI model (openai or gemini)")
    platform_credentials: Optional[Dict[str, str]] = Field(None, description="Platform-specific credentials")
    
    @validator('client_id', 'name', 'website_url', 'whatsapp_number')
    def no_empty_strings(cls, v):
        if not v or not v.strip():
            raise ValueError('Cannot be empty')
        return v.strip()


class CreateClientResponse(BaseModel):
    """Response when creating a new client."""
    success: bool
    client_id: str = ""
    message: str = ""
    platform: Optional[str] = None
    has_credentials: bool = False
    error: Optional[str] = None


class ChatResponse(BaseModel):
    """Chat response with metadata."""
    success: bool
    answer: str
    sources: List[Dict] = []
    error: Optional[str] = None


class SyncResponse(BaseModel):
    """Response for sync endpoint."""
    success: bool
    client_id: str = ""
    message: str = ""
    products_received: int = 0
    error: Optional[str] = None


class TrainResponse(BaseModel):
    """Response when training a client."""
    success: bool
    client_id: str = ""
    platform: Optional[str] = None
    message: str = ""
    error: Optional[str] = None


class CompanyInfoRequest(BaseModel):
    """Request to upload company info for training."""
    client_id: str = Field(..., description="Client identifier", min_length=1)
    company_info: str = Field(..., description="Company information text", min_length=10)
    
    @validator('client_id', 'company_info')
    def no_empty_strings(cls, v):
        if not v or not v.strip():
            raise ValueError('Cannot be empty')
        return v.strip()


class CompanyInfoResponse(BaseModel):
    """Response for company info upload."""
    success: bool
    client_id: str = ""
    message: str = ""
    error: Optional[str] = None


@app.get("/")
async def root():
    """API status - SaaS Ready."""
    return {
        "name": "WhatsApp AI Chatbot (SaaS)",
        "version": "3.0.0",
        "status": "running",
        "endpoints": {
            "POST /client/create": "Create new client with platform & credentials",
            "GET /clients": "List all registered clients",
            "POST /train/{client_id}": "Train products (auto-detects platform)",
            "POST /api/sync": "Sync products from portal API",
            "POST /api/upload-company-info": "Upload company info (JSON text)",
            "POST /api/upload-company-file": "Upload company info file (.txt)",
            "POST /chat": "Send chat message",
            "GET /debug/{client_id}": "Debug training status for client"
        },
        "data_isolation": "multi-tenant with complete client/user isolation"
    }


@app.get("/debug/gcs-status")
async def gcs_status():
    """Check GCS storage status - helpful for debugging Cloud Run persistence."""
    result = {
        "is_gcp": False,
        "use_gcs": False,
        "bucket_name": None,
        "bucket_accessible": False,
        "env_vars": {
            "K_CONFIGURATION": os.getenv("K_CONFIGURATION"),
            "GCS_BUCKET": os.getenv("GCS_BUCKET"),
            "GAE_APPLICATION": os.getenv("GAE_APPLICATION"),
            "CLOUD_RUN_JOB_NAME": os.getenv("CLOUD_RUN_JOB_NAME")
        },
        "errors": []
    }
    
    try:
        if gcs_storage:
            result["is_gcp"] = gcs_storage.is_gcp
            result["use_gcs"] = gcs_storage.use_gcs
            result["bucket_name"] = gcs_storage.bucket_name
            
            if gcs_storage.use_gcs and gcs_storage.bucket:
                try:
                    blobs = list(gcs_storage.bucket.list_blobs(max_results=5))
                    result["bucket_accessible"] = True
                    result["sample_files"] = [b.name for b in blobs]
                except Exception as e:
                    result["errors"].append(f"Bucket access error: {str(e)}")
        else:
            result["errors"].append("gcs_storage module not loaded")
    except Exception as e:
        result["errors"].append(f"GCS status error: {str(e)}")
    
    return result


@app.get("/debug/{client_id}")
async def debug_client(client_id: str):
    """Debug endpoint to check training status for a client (Pinecone)."""
    
    result = {
        "client_id": client_id,
        "storage": "pinecone",
        "pinecone_connected": False,
        "products_count": 0,
        "company_info_count": 0,
        "training_log": None,
        "errors": [],
        "all_namespaces": {}
    }
    
    try:
        if pinecone_storage and pinecone_storage.index:
            result["pinecone_connected"] = True
            
            try:
                index_stats = pinecone_storage.index.describe_index_stats()
                all_namespaces = index_stats.get('namespaces', {})
                result["all_namespaces"] = {k: v.get('vector_count', 0) for k, v in all_namespaces.items()}
                result["total_vectors"] = index_stats.get('total_vector_count', 0)
                
                result["products_count"] = all_namespaces.get(client_id, {}).get('vector_count', 0)
                result["company_info_count"] = all_namespaces.get(f"{client_id}_company", {}).get('vector_count', 0)
                result["pinecone_enabled"] = True
            except Exception as e:
                result["errors"].append(f"Pinecone stats error: {str(e)}")
        else:
            result["errors"].append("Pinecone not connected")
        
        log_path = f"data/clients/{client_id}/training_log.txt"
        if os.path.exists(log_path):
            with open(log_path, 'r', encoding='utf-8') as f:
                result["training_log"] = f.read()[-2000:]
        
        return result
        
    except Exception as e:
        result["errors"].append(f"Debug error: {str(e)}")
        return result


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest, req: Request) -> ChatResponse:
    """
    Main Chat API - SaaS Ready!
    
    Headers Required:
    - X-Client-ID: Your business/store ID (e.g., "myshop", "walmart")
    - X-Client-Name: Business name
    - X-AI-Model: (optional) "openai" or "gemini"
    - X-Platform: (optional) "meta", "shopify", or "woocommerce"
    
    Body:
    - user_id: Customer/WhatsApp ID (e.g., "+1234567890")
    - message: Customer message
    
    Response:
    - AI response with conversation memory
    - Product search results (if trained)
    """
    try:
        is_valid, error = validate_client_headers(req)
        if not is_valid:
            return ChatResponse(
                success=False,
                answer=f"Error: {error}",
                error=error
            )
        
        client = get_client_from_headers(req)
        client_id = client["client_id"]
        
        result = chat_controller.chat(
            client_id=client_id,
            user_id=request.user_id,
            message=request.message
        )
        
        if result.get("success"):
            return ChatResponse(
                success=True,
                answer=result["answer"],
                sources=result.get("sources", [])
            )
        else:
            return ChatResponse(
                success=False,
                answer=result.get("answer", "Error processing request"),
                error=result.get("error")
            )
    
    except Exception as e:
        return ChatResponse(
            success=False,
            answer="I'm sorry, I encountered an error. Please try again.",
            error=str(e)
        )


def _run_training(client_id: str, platform: str, api_url: str, credentials: dict = None, ai_model: str = "openai"):
    """Background task: Run training without blocking API."""
    try:
        print(f"\n[TRAIN] Starting training for {client_id}")
        print(f"[TRAIN] Platform: {platform}, AI Model: {ai_model}")
        print(f"[TRAIN] Credentials provided: {bool(credentials)}")
        if credentials:
            print(f"[TRAIN] Credential keys: {list(credentials.keys())}")
        
        if platform == "shopify" and credentials:
            # Use header-based credentials for Shopify
            products = _fetch_shopify_products(credentials)
            if products:
                print(f"[TRAIN] Fetched {len(products)} products from Shopify")
                _train_products_to_pinecone(client_id, products, "shopify", ai_model)
            else:
                print(f"[TRAIN] No products fetched from Shopify for {client_id}")
        elif platform == "woocommerce" and credentials:
            # Use header-based credentials for WooCommerce
            products = _fetch_woocommerce_products(credentials)
            if products:
                print(f"[TRAIN] Fetched {len(products)} products from WooCommerce")
                _train_products_to_pinecone(client_id, products, "woocommerce", ai_model)
            else:
                print(f"[TRAIN] No products fetched from WooCommerce for {client_id}")
        elif platform == "meta":
            from training.train_from_meta import train_from_meta
            train_from_meta(client_id, api_url)
        elif platform == "custom":
            from training.train_from_excel import train_from_excel
            train_from_excel(client_id)
        else:
            print(f"[TRAIN] No credentials provided for {platform}, using legacy training")
            if platform == "shopify":
                from training.train_from_shopify import train_from_shopify
                train_from_shopify(client_id, api_url)
            elif platform == "woocommerce":
                from training.train_from_woocommerce import train_from_woocommerce
                train_from_woocommerce(client_id, api_url)
    except Exception as e:
        print(f"❌ Background training error for {client_id}: {e}")
        import traceback
        traceback.print_exc()


@app.post("/train", response_model=TrainResponse)
async def train_client(req: Request, background_tasks: BackgroundTasks, api_url: str = "http://localhost:5000") -> TrainResponse:
    """
    Train AI for a client (runs in background).
    
    Headers Required:
    - X-Client-ID: Client identifier
    - X-Platform: Platform type (meta, shopify, woocommerce)
    
    Returns immediately while training runs in background.
    """
    try:
        is_valid, error = validate_client_headers(req)
        if not is_valid:
            return TrainResponse(
                success=False,
                client_id="",
                error=error
            )
        
        client = get_client_from_headers(req)
        client_id = client["client_id"]
        platform = client["platform"]
        
        ensure_client_directory(client_id)
        
        credentials = client.get("platform_credentials")
        ai_model = client.get("ai_model", "openai")
        background_tasks.add_task(_run_training, client_id, platform, api_url, credentials, ai_model)
        
        return TrainResponse(
            success=True,
            client_id=client_id,
            platform=platform,
            message=f"Training started for {client_id} ({platform})."
        )
    
    except Exception as e:
        return TrainResponse(
            success=False,
            client_id="",
            error=f"Error: {str(e)}"
        )


@app.get("/api/products")
async def get_products(req: Request):
    """
    Get products info.
    
    Headers Required:
    - X-Client-ID: Client identifier
    - X-Platform: Platform type
    
    Note: Platform credentials should be sent via your portal API.
    """
    try:
        is_valid, error = validate_client_headers(req)
        if not is_valid:
            return {"success": False, "error": error}
        
        client = get_client_from_headers(req)
        client_id = client["client_id"]
        platform = client["platform"]
        
        return {
            "success": True,
            "client_id": client_id,
            "platform": platform,
            "products": [],
            "note": "Use /api/sync to fetch and train products from portal API"
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


def _fetch_shopify_products(credentials: dict) -> list:
    """Fetch ALL products from Shopify API with pagination."""
    try:
        store_url = credentials.get("store_url")
        access_token = credentials.get("access_token")
        
        if not store_url or not access_token:
            print("❌ Missing Shopify credentials")
            return []
        
        store_name = store_url.replace("https://", "").replace(".myshopify.com", "").replace("/", "")
        headers = {"X-Shopify-Access-Token": access_token}
        base_url = f"https://{store_name}.myshopify.com/admin/api/2024-01/products.json"
        
        all_products = []
        page_info = None
        page = 1
        
        while True:
            if page_info:
                url = f"{base_url}?limit=250&page_info={page_info}"
            else:
                url = f"{base_url}?limit=250"
            
            response = requests.get(url, headers=headers, timeout=30)
            
            if response.status_code != 200:
                print(f"❌ Shopify error {response.status_code}: {response.text[:200]}")
                break
            
            data = response.json()
            products = data.get("products", [])
            for p in products:
                p['_store_name'] = store_name
            all_products.extend(products)
            print(f"[Shopify] Page {page}: {len(products)} products (total: {len(all_products)})")
            
            if len(products) < 250:
                break
            
            link_header = response.headers.get("Link", "")
            if 'rel="next"' in link_header:
                import re
                match = re.search(r'page_info=([^>&]+)', link_header)
                if match:
                    page_info = match.group(1)
                    page += 1
                else:
                    break
            else:
                break
        
        print(f"[Shopify] Total: {len(all_products)} products fetched")
        return all_products
    except Exception as e:
        print(f"❌ Error fetching Shopify products: {e}")
        return []


def _fetch_woocommerce_products(credentials: dict) -> list:
    """Fetch ALL products from WooCommerce API with pagination."""
    try:
        site_url = credentials.get("store_url") or credentials.get("site_url")
        consumer_key = credentials.get("consumer_key")
        consumer_secret = credentials.get("consumer_secret")
        
        if not all([site_url, consumer_key, consumer_secret]):
            print(f"❌ Missing WooCommerce credentials: store_url={bool(site_url)}, key={bool(consumer_key)}, secret={bool(consumer_secret)}")
            return []
        
        base_url = f"{site_url}/wp-json/wc/v3/products"
        auth = (consumer_key, consumer_secret)
        
        all_products = []
        page = 1
        per_page = 100
        
        while True:
            url = f"{base_url}?page={page}&per_page={per_page}"
            response = requests.get(url, auth=auth, timeout=30)
            
            if response.status_code != 200:
                print(f"❌ WooCommerce error {response.status_code}: {response.text[:200]}")
                break
            
            products = response.json()
            if not products:
                break
                
            all_products.extend(products)
            print(f"[WooCommerce] Page {page}: {len(products)} products (total: {len(all_products)})")
            
            if len(products) < per_page:
                break
            
            page += 1
        
        print(f"[WooCommerce] Total: {len(all_products)} products fetched")
        return all_products
    except Exception as e:
        print(f"❌ Error fetching WooCommerce products: {e}")
        return []


def _train_products_to_pinecone(client_id: str, products: list, platform: str, ai_model: str = "openai"):
    """Convert products to documents and train to Pinecone."""
    try:
        from pinecone_storage import pinecone_storage
        import time
        
        print(f"\n{'='*60}")
        print(f"Training {len(products)} products for {client_id} ({platform})")
        print(f"AI Model: {ai_model}")
        print(f"{'='*60}")
        
        # Convert products to documents based on platform
        documents = []
        for product in products:
            import re
            if platform == "shopify":
                # Shopify product format - extract all useful fields
                product_id = str(product.get("id", ""))
                name = product.get("title", "")
                handle = product.get("handle", "")
                description = product.get("body_html", "").replace("<br>", "\n").replace("</p>", "\n")
                description = re.sub('<[^<]+?>', '', description).strip()
                
                variants = product.get("variants", [])
                first_variant = variants[0] if variants else {}
                price = first_variant.get("price", "0")
                compare_at_price = first_variant.get("compare_at_price", "")
                sku = first_variant.get("sku", "")
                inventory_quantity = first_variant.get("inventory_quantity") or 0
                currency = "USD"
                
                vendor = product.get("vendor", "")
                product_type = product.get("product_type", "")
                tags = product.get("tags", "")
                
                images = product.get("images", [])
                image = images[0].get("src", "") if images else ""
                
                store_name = product.get('_store_name', '')
                url = f"https://{store_name}.myshopify.com/products/{handle}" if handle and store_name else ""
                
                status = product.get("status", "active")
                try:
                    availability = "in stock" if status == "active" and int(inventory_quantity or 0) > 0 else "out of stock"
                    on_sale = bool(compare_at_price and float(compare_at_price or 0) > float(price or 0))
                except (ValueError, TypeError):
                    availability = "in stock" if status == "active" else "out of stock"
                    on_sale = False
                
            elif platform == "woocommerce":
                # WooCommerce product format - extract all useful fields
                product_id = str(product.get("id", ""))
                name = product.get("name", "")
                description = product.get("description", "").replace("<br>", "\n").replace("</p>", "\n")
                description = re.sub('<[^<]+?>', '', description).strip()
                short_desc = product.get("short_description", "")
                short_desc = re.sub('<[^<]+?>', '', short_desc).strip()
                
                price = product.get("price", "0")
                regular_price = product.get("regular_price", "")
                sale_price = product.get("sale_price", "")
                compare_at_price = regular_price if sale_price else ""
                sku = product.get("sku", "")
                currency = "USD"
                
                categories = product.get("categories", [])
                product_type = categories[0].get("name", "") if categories else ""
                tags_list = product.get("tags", [])
                tags = ", ".join([t.get("name", "") for t in tags_list])
                vendor = ""
                
                images = product.get("images", [])
                image = images[0].get("src", "") if images else ""
                
                url = product.get("permalink", "")
                
                stock_status = product.get("stock_status", "instock")
                inventory_quantity = product.get("stock_quantity") or 0
                availability = "in stock" if stock_status == "instock" else "out of stock"
                on_sale = product.get("on_sale", False) or False
            else:
                continue
            
            # Build comprehensive page content for better search
            page_content = f"Product: {name}\nID: {product_id}\nPrice: {currency} {price}"
            if compare_at_price:
                page_content += f"\nOriginal Price: {currency} {compare_at_price}"
            if product_type:
                page_content += f"\nCategory: {product_type}"
            if vendor:
                page_content += f"\nBrand: {vendor}"
            if tags:
                page_content += f"\nTags: {tags}"
            if description:
                page_content += f"\nDescription: {description[:500]}"
            page_content += f"\nAvailability: {availability}"
            if on_sale:
                page_content += "\nOn Sale: Yes"
            
            documents.append({
                "page_content": page_content,
                "metadata": {
                    "product_id": str(product_id or ""),
                    "name": str(name or ""),
                    "price": str(price or "0"),
                    "compare_at_price": str(compare_at_price) if compare_at_price else "",
                    "currency": str(currency or "USD"),
                    "sku": str(sku or ""),
                    "category": str(product_type or ""),
                    "vendor": str(vendor or ""),
                    "tags": str(tags or ""),
                    "image": str(image or ""),
                    "url": str(url or ""),
                    "availability": str(availability or ""),
                    "on_sale": "true" if on_sale else "false",
                    "source": str(platform or "")
                }
            })
        
        if not documents:
            print(f"[TRAIN] No documents created from products")
            return
        
        print(f"[TRAIN] Created {len(documents)} documents")
        
        # Generate embeddings based on AI model
        start = time.time()
        if ai_model == "gemini":
            from langchain_google_genai import GoogleGenerativeAIEmbeddings
            embeddings_model = GoogleGenerativeAIEmbeddings(
                model="models/embedding-001",
                google_api_key=os.getenv("GEMINI_API_KEY")
            )
            print(f"[TRAIN] Using Gemini embeddings")
        else:
            from langchain_openai import OpenAIEmbeddings
            embeddings_model = OpenAIEmbeddings(
                model="text-embedding-3-small",
                dimensions=1024,
                api_key=os.getenv("OPENAI_API_KEY")
            )
            print(f"[TRAIN] Using OpenAI embeddings (dim=1024)")
        
        texts = [doc['page_content'] for doc in documents]
        embeddings = embeddings_model.embed_documents(texts)
        print(f"[TRAIN] Generated {len(embeddings)} embeddings ({time.time()-start:.2f}s)")
        
        # Clear old vectors and upsert new ones
        pinecone_storage.delete_namespace(client_id, include_company=False)
        success = pinecone_storage.upsert_products(client_id, documents, embeddings)
        
        if success:
            print(f"[TRAIN] ✓ Uploaded {len(documents)} products to Pinecone")
        else:
            print(f"[TRAIN] ✗ Failed to upload to Pinecone")
        
        print(f"{'='*60}\n")
        
    except Exception as e:
        print(f"[TRAIN] Error: {e}")
        import traceback
        traceback.print_exc()


def _fetch_meta_products(credentials: dict) -> list:
    """Fetch products from Meta catalog API."""
    try:
        access_token = credentials.get("access_token")
        catalog_id = credentials.get("catalog_id")
        
        if not access_token or not catalog_id:
            print("❌ Missing Meta credentials")
            return []
        
        url = f"https://graph.facebook.com/v18.0/{catalog_id}/products"
        params = {
            "access_token": access_token,
            "fields": "id,name,description,price,image_url,availability"
        }
        
        response = requests.get(url, params=params, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            return data.get("data", [])
        else:
            print(f"❌ Meta error {response.status_code}: {response.text[:200]}")
            return []
    except Exception as e:
        print(f"❌ Error fetching Meta products: {e}")
        return []


@app.post("/api/sync")
async def sync_products(req: Request, background_tasks: BackgroundTasks):
    """
    Sync and train products from external portal API.
    
    Headers Required:
    - X-Client-ID: Your client identifier
    
    FLOW:
    1. Portal calls: POST /api/sync with X-Client-ID header
    2. We call portal API with client_id
    3. Portal API sends products in response
    4. We train the AI
    
    Returns:
    - success: True/False
    - products_received: Number of products received
    - message: Status message
    """
    try:
        is_valid, error = validate_client_headers(req)
        if not is_valid:
            return SyncResponse(
                success=False,
                client_id="",
                error=error
            )
        
        client = get_client_from_headers(req)
        client_id = client["client_id"]
        ensure_client_directory(client_id)
        
        # Get portal API URL from .env file
        portal_api_url = os.getenv("PORTAL_API_URL")
        
        if not portal_api_url:
            print(f"[ERROR] PORTAL_API_URL not found in .env file!")
            return SyncResponse(
                success=False,
                client_id=client_id,
                error="PORTAL_API_URL not configured in .env file. Add: PORTAL_API_URL=http://localhost/meta_commerce/getresult.php"
            )
        
        # Call portal API to get products
        try:
            print(f"[SYNC] Calling portal API: {portal_api_url}?client_id={client_id}")
            response = requests.get(
                portal_api_url,
                params={"client_id": client_id},
                timeout=60
            )
            
            if response.status_code != 200:
                return SyncResponse(
                    success=False,
                    client_id=client_id,
                    error=f"Portal API returned {response.status_code}: {response.text[:200]}"
                )
            
            data = response.json()
            
            if not data.get("success"):
                return SyncResponse(
                    success=False,
                    client_id=client_id,
                    error=f"Portal API error: {data.get('error', 'Unknown error')}"
                )
            
            products = data.get("products", [])
            
            if not products:
                return SyncResponse(
                    success=False,
                    client_id=client_id,
                    error="No products received from portal API"
                )
            
            print(f"[SYNC] Received {len(products)} products from portal")
            
            # Validate products have required fields
            for product in products:
                if not product.get("product_id") or not product.get("catalogid"):
                    return SyncResponse(
                        success=False,
                        client_id=client_id,
                        error="Product must have 'product_id' and 'catalogid' fields"
                    )
            
            # Start background training with received products
            background_tasks.add_task(
                _train_from_portal_products,
                client_id,
                products
            )
            
            return SyncResponse(
                success=True,
                client_id=client_id,
                products_received=len(products),
                message=f"Received {len(products)} products. Training started in background."
            )
        
        except requests.exceptions.Timeout:
            return SyncResponse(
                success=False,
                client_id=client_id,
                error="Portal API request timed out"
            )
        except requests.exceptions.RequestException as e:
            return SyncResponse(
                success=False,
                client_id=client_id,
                error=f"Failed to call portal API: {str(e)}"
            )
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        return SyncResponse(
            success=False,
            client_id=client_id,
            error=f"Sync error: {str(e)}"
        )


@app.post("/api/upload-company-info", response_model=CompanyInfoResponse)
async def upload_company_info(request: CompanyInfoRequest, background_tasks: BackgroundTasks):
    """
    Upload company information for training.
    
    This endpoint allows you to upload company details, FAQs, policies, etc.
    The information will be trained into the AI so it can answer customer questions.
    
    Parameters:
    - client_id: Your client identifier
    - company_info: Text containing company information
    
    Example request:
    {
        "client_id": "meta_store_1",
        "company_info": "Company Name: Mayilo Fashion\\n\\nAbout Us:\\nWe are a trendy clothing brand...\\n\\nReturn Policy:\\n7-day returns accepted...\\n\\nShipping:\\nFree shipping above Rs. 499...\\n\\nContact:\\nsupport@mayilo.in\\n+91-XXXXXXXXXX\\n\\nStore Hours:\\n9 AM - 9 PM"
    }
    
    Returns:
    - success: True/False
    - message: Status message
    """
    try:
        client_id = request.client_id
        company_info = request.company_info
        
        if not client_id:
            return CompanyInfoResponse(
                success=False,
                client_id=client_id,
                error="client_id is required"
            )
        
        ensure_client_directory(client_id)
        
        # Save company info to file
        client_dir = f"data/clients/{client_id}"
        os.makedirs(client_dir, exist_ok=True)
        
        company_file = f"{client_dir}/company_info.txt"
        with open(company_file, 'w', encoding='utf-8') as f:
            f.write(company_info)
        
        print(f"[COMPANY INFO] Saved company info for {client_id}: {len(company_info)} chars")
        
        # Start background training
        background_tasks.add_task(
            _train_company_info_background,
            client_id,
            company_info
        )
        
        return CompanyInfoResponse(
            success=True,
            client_id=client_id,
            message=f"Company info saved ({len(company_info)} chars). Training started in background."
        )
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        return CompanyInfoResponse(
            success=False,
            client_id=request.client_id,
            error=f"Error: {str(e)}"
        )


@app.post("/api/upload-company-file", response_model=CompanyInfoResponse)
async def upload_company_file(
    client_id: str = Form(..., description="Client identifier"),
    file: UploadFile = File(..., description="Company info text file (.txt)"),
    background_tasks: BackgroundTasks = None
):
    """
    Upload company information file for training.
    
    This endpoint allows you to upload a .txt file containing company details, FAQs, policies, etc.
    The information will be trained into the AI so it can answer customer questions.
    
    Parameters:
    - client_id: Your client identifier (form field)
    - file: Text file (.txt) with company information
    
    Example using curl:
    ```
    curl -X POST "https://your-url/api/upload-company-file" \
      -F "client_id=meta_store_1" \
      -F "file=@company_info.txt"
    ```
    
    Example using Postman:
    - Method: POST
    - URL: /api/upload-company-file
    - Body: form-data
      - client_id: meta_store_1
      - file: [select your .txt file]
    
    Returns:
    - success: True/False
    - message: Status message
    """
    try:
        # Validate file type
        if not file.filename.endswith('.txt'):
            return CompanyInfoResponse(
                success=False,
                client_id=client_id,
                error="Only .txt files are supported. Please upload a text file."
            )
        
        ensure_client_directory(client_id)
        
        # Read file content
        content = await file.read()
        
        # Try to decode with different encodings
        try:
            company_info = content.decode('utf-8')
        except UnicodeDecodeError:
            try:
                company_info = content.decode('latin-1')
            except:
                return CompanyInfoResponse(
                    success=False,
                    client_id=client_id,
                    error="Could not read file. Please ensure it's a valid text file."
                )
        
        if not company_info.strip():
            return CompanyInfoResponse(
                success=False,
                client_id=client_id,
                error="File is empty. Please upload a file with content."
            )
        
        # Save company info to file
        client_dir = f"data/clients/{client_id}"
        os.makedirs(client_dir, exist_ok=True)
        
        company_file = f"{client_dir}/company_info.txt"
        with open(company_file, 'w', encoding='utf-8') as f:
            f.write(company_info)
        
        print(f"[COMPANY FILE] Uploaded file '{file.filename}' for {client_id}: {len(company_info)} chars")
        
        # Start background training
        background_tasks.add_task(
            _train_company_info_background,
            client_id,
            company_info
        )
        
        return CompanyInfoResponse(
            success=True,
            client_id=client_id,
            message=f"File '{file.filename}' uploaded ({len(company_info)} chars). Training started in background."
        )
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        return CompanyInfoResponse(
            success=False,
            client_id=client_id,
            error=f"Error: {str(e)}"
        )


def _train_company_info_background(client_id: str, company_info: str):
    """Train company info in background."""
    try:
        from langchain_text_splitters import RecursiveCharacterTextSplitter
        from langchain_openai import OpenAIEmbeddings
        from langchain_community.vectorstores import Chroma
        from client_config import ClientConfig
        
        print(f"\n{'='*60}")
        print(f"Training Company Info for {client_id}")
        print(f"{'='*60}\n")
        
        # Step 1: Split into chunks
        print(f"[1/3] Splitting company info into chunks...")
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=500,
            chunk_overlap=100,
            length_function=len
        )
        
        chunks = text_splitter.split_text(company_info)
        print(f"  ✓ Created {len(chunks)} chunks")
        
        # Step 2: Create embeddings
        print(f"[2/3] Creating embeddings...")
        
        # Get API key
        api_key = os.getenv("OPENAI_API_KEY")
        embeddings = OpenAIEmbeddings(api_key=api_key)
        
        # Step 3: Store in ChromaDB
        print(f"[3/3] Storing in vector database...")
        chroma_path = f"data/clients/{client_id}/chroma_db"
        os.makedirs(chroma_path, exist_ok=True)
        
        # Add metadata to identify company info
        metadatas = [{"type": "company_info", "source": "api_upload"} for _ in chunks]
        
        vector_store = Chroma.from_texts(
            texts=chunks,
            embedding=embeddings,
            metadatas=metadatas,
            persist_directory=chroma_path,
            collection_name="company_info"
        )
        
        print(f"  ✓ Vectors stored in: {chroma_path}")
        
        # Step 4: Sync to GCS (async, non-blocking)
        if gcs_storage.use_gcs:
            print(f"[4/4] Starting background GCS upload...")
            gcs_storage.sync_to_gcs_async(client_id)
            print(f"  ✓ Training complete! GCS upload continues in background.")
        else:
            print(f"[4/4] Local environment - skipping GCS sync")
        
        print(f"\n✅ Company Info Training Complete for {client_id}!")
        print(f"{'='*60}\n")
        
    except Exception as e:
        print(f"❌ Error training company info: {e}")
        import traceback
        traceback.print_exc()


def _train_from_portal_products(client_id: str, products: list):
    """Train products received from portal API in background.
    
    Uses Pinecone for vector storage (no local ChromaDB/GCS):
    - 1 embedding per product (no chunking)
    - text-embedding-3-small model (~5x faster)
    - Direct upsert to Pinecone cloud
    """
    import time
    total_start = time.time()
    
    try:
        log_file = f"data/clients/{client_id}/training_log.txt"
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        
        with open(log_file, "w", encoding="utf-8") as f:
            f.write("")
        
        def log_msg(msg):
            print(msg)
            with open(log_file, "a", encoding="utf-8") as f:
                f.write(msg + "\n")
        
        log_msg(f"\n{'='*60}")
        log_msg(f"Training AI for {client_id} (Pinecone Cloud)")
        log_msg(f"{'='*60}\n")
        
        try:
            from langchain_openai import OpenAIEmbeddings
            from langchain_google_genai import GoogleGenerativeAIEmbeddings
            import json
            log_msg(f"  → Imports loaded successfully")
        except Exception as import_err:
            log_msg(f"  ❌ Import error: {import_err}")
            raise
        
        if not pinecone_storage or not pinecone_storage.enabled:
            log_msg(f"  ❌ Pinecone not enabled. API_KEY set: {bool(os.getenv('PINECONE_API_KEY'))}, HOST set: {bool(os.getenv('PINECONE_HOST'))}")
            return
        
        log_msg(f"  → Pinecone connected: {pinecone_storage.enabled}")
        
        log_msg(f"[1/3] Processing {len(products)} products...")
        step_start = time.time()
        
        documents = []
        for product in products:
            product_name = product.get('name', 'Unknown')
            product_id = str(product.get('product_id', ''))
            catalogid = str(product.get('catalogid', ''))
            price = product.get('price', '0')
            description = product.get('description', '')
            image = product.get('image', '')
            category = product.get('category', '')
            currency = product.get('currency', 'USD')
            
            text = f"Product: {product_name}\n"
            text += f"ID: {product_id}\n"
            text += f"Price: {currency} {price}\n"
            
            if description:
                text += f"Description: {description[:500]}\n"
            if category:
                text += f"Category: {category}\n"
            
            for key, value in product.items():
                if key not in ['product_id', 'catalogid', 'name', 'price', 'description', 'image', 'category', 'currency']:
                    if value:
                        text += f"{key.title()}: {value}\n"
            
            documents.append({
                'page_content': text,
                'metadata': {
                    'product_id': product_id,
                    'name': product_name,
                    'price': str(price),
                    'currency': currency,
                    'category': category,
                    'catalogid': catalogid,
                    'image': image,
                    'source': 'portal_api'
                }
            })
        
        doc_time = time.time() - step_start
        log_msg(f"  ✓ Created {len(documents)} documents ({doc_time:.2f}s)")
        
        log_msg(f"[2/3] Generating embeddings...")
        step_start = time.time()
        
        ai_model = "openai"
        
        if ai_model == "gemini":
            embeddings_model = GoogleGenerativeAIEmbeddings(
                model="models/embedding-001",
                google_api_key=os.getenv("GEMINI_API_KEY")
            )
            log_msg(f"  → Using Gemini embeddings")
        else:
            embeddings_model = OpenAIEmbeddings(
                model="text-embedding-3-small",
                dimensions=1024,
                api_key=os.getenv("OPENAI_API_KEY")
            )
            log_msg(f"  → Using OpenAI text-embedding-3-small (dim=1024)")
        
        texts = [doc['page_content'] for doc in documents]
        embeddings = embeddings_model.embed_documents(texts)
        
        embed_time = time.time() - step_start
        log_msg(f"  ✓ Generated {len(embeddings)} embeddings ({embed_time:.2f}s)")
        
        log_msg(f"[3/3] Uploading to Pinecone...")
        step_start = time.time()
        
        pinecone_storage.delete_namespace(client_id, include_company=False)
        log_msg(f"  → Cleared old vectors")
        
        success = pinecone_storage.upsert_products(client_id, documents, embeddings)
        
        upload_time = time.time() - step_start
        
        if success:
            log_msg(f"  ✓ Uploaded to Pinecone ({upload_time:.2f}s)")
        else:
            log_msg(f"  ⚠️ Pinecone upload failed, check logs")
        
        metadata_path = f"data/clients/{client_id}/portal_products_metadata.json"
        metadata = {
            "products_trained": len(products),
            "product_ids": [str(p.get('product_id')) for p in products],
            "catalogids": list(set([str(p.get('catalogid')) for p in products])),
            "training_source": "portal_api",
            "storage": "pinecone"
        }
        
        with open(metadata_path, "w") as f:
            json.dump(metadata, f, indent=2)
        
        total_time = time.time() - total_start
        
        log_msg(f"\n{'='*60}")
        log_msg(f"✅ Training Complete!")
        log_msg(f"{'='*60}")
        log_msg(f"  📊 Timing Summary:")
        log_msg(f"     - Create documents:  {doc_time:.2f}s")
        log_msg(f"     - Generate vectors:  {embed_time:.2f}s ({len(documents)} products)")
        log_msg(f"     - Upload to cloud:   {upload_time:.2f}s")
        log_msg(f"     - TOTAL:             {total_time:.2f}s")
        log_msg(f"{'='*60}\n")
    
    except Exception as e:
        import traceback
        error_msg = f"\n❌ Training failed for {client_id}: {str(e)}"
        print(error_msg)
        traceback.print_exc()
        
        log_file = f"data/clients/{client_id}/training_log.txt"
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        with open(log_file, "a") as f:
            f.write(error_msg + "\n")
            f.write(traceback.format_exc() + "\n")


@app.delete("/chat/{client_id}/{user_id}")
async def clear_chat(client_id: str, user_id: str):
    """
    Clear conversation history for a specific user.
    
    SaaS: This ONLY deletes data for this (client_id, user_id) pair.
    Other users are NOT affected.
    """
    if not client_id or not user_id:
        return {
            "success": False,
            "error": "Both client_id and user_id required"
        }
    
    try:
        chat_controller.clear_conversation(client_id, user_id)
        return {
            "success": True,
            "message": f"Conversation history cleared for {client_id}/{user_id}"
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)
