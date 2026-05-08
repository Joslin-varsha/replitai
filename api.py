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
import json
from dotenv import load_dotenv

# Load .env file - MUST be done before importing local modules like pinecone_storage
load_dotenv()

from fastapi.middleware.cors import CORSMiddleware
from chat_controller import ChatController
from client_manager import get_client_from_headers, validate_client_headers, ensure_client_directory
from gcs_storage import gcs_storage
from pinecone_storage import pinecone_storage

app = FastAPI(title="WhatsApp AI Chatbot", version="3.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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
    cost: float = 0.0
    handoff_to_agent: bool = False
    is_empty: bool = False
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


@app.post("/proxy/cart/add")
async def proxy_cart_add(request: Request):
    """
    Proxy 'Add to Cart' requests to Shopify.
    """
    try:
        body = await request.json()
        
        # 1. Resolve client config from headers
        from client_manager import get_client_from_headers
        client_info = get_client_from_headers(request)
        client_id = client_info.get("client_id") or request.headers.get("X-Client-ID", "shopify_store_1")
        
        # 2. Merge intelligently with stored config
        client_config = chat_controller.config_manager.get_config(client_id)
        print(f"🛒 [CART PROXY] Resolved Client ID: {client_id}")
        
        if not client_config or not client_config.get("platform_credentials"):
            # Fallback 1: Try manual reload from various paths
            print(f"⚠️ [CART PROXY] Config missing for {client_id}, attempting manual reload...")
            import json
            possible_paths = [
                "data/clients_configs.json", 
                "data/client_configs.json",
                "/app/data/clients_configs.json"
            ]
            for path in possible_paths:
                if os.path.exists(path):
                    try:
                        with open(path, 'r') as f:
                            all_configs = json.load(f)
                            if client_id in all_configs:
                                client_config = all_configs[client_id]
                                print(f"✅ [CART PROXY] Found config in {path}")
                                break
                    except: continue

        # 🚨 Fallback 2: EMERGENCY HARDCODED BYPASS for shopify_store_1
        if client_id == "shopify_store_1" and (not client_config or not client_config.get("platform_credentials")):
            print(f"🚨 [CART PROXY] Emergency Bypass triggered for {client_id}")
            client_config = {
                "platform": "shopify",
                "platform_credentials": {
                    "store_url": "https://mayilo.in",
                    "access_token": os.getenv("SHOPIFY_ACCESS_TOKEN")
                }
            }

        if client_info:
            header_platform = request.headers.get("X-Platform")
            for k, v in client_info.items():
                if v not in [None, "", {}]:
                    if k == "platform" and not header_platform:
                        continue
                    if k == "platform_credentials" and isinstance(v, dict):
                        existing_creds = client_config.get("platform_credentials", {})
                        client_config[k] = {**existing_creds, **v}
                    else:
                        client_config[k] = v
        
        if not client_config:
            print(f"❌ [CART PROXY] Error: Client {client_id} not found in any config file.")
            return {"error": "Client configuration not found", "success": False}

        # 3. Extract Shopify Store URL
        creds = client_config.get("platform_credentials", {})
        store_url = creds.get("store_url") or client_config.get("website_url")
        
        if not store_url:
            print(f"❌ [CART PROXY] Error: Store URL not found in config for {client_id}")
            return {"error": "Store URL not configured for this client", "success": False}

        store_url = store_url.rstrip('/')
        
        # 4. Clean and format the body for Shopify + SMART ID RESOLUTION
        access_token = creds.get("access_token")
        if isinstance(body, dict) and "items" in body:
            for item in body["items"]:
                orig_id = str(item.get("id", ""))
                target_size = item.get("properties", {}).get("Size") or item.get("properties", {}).get("size")
                matched_id = None
                
                print(f"\n--- [CART PROXY DEBUG] ---")
                print(f"Original ID from Widget: {orig_id}")
                print(f"Selected Size from Widget: {target_size}")

                if access_token:
                    try:
                        # Try to see if this ID is a PRODUCT ID
                        v_url = f"{store_url}/admin/api/2024-01/products/{orig_id}.json"
                        print(f"📡 [CART PROXY] Looking up Product ID on Shopify: {v_url}")
                        v_res = requests.get(v_url, headers={"X-Shopify-Access-Token": access_token}, timeout=5)
                        
                        if v_res.status_code == 200:
                            print(f"🕵️ [CART PROXY] ID {orig_id} is a PRODUCT ID. Resolving variant...")
                            v_data = v_res.json()
                            variants = v_data.get("product", {}).get("variants", [])
                            
                            if target_size and variants:
                                for v in variants:
                                    opts = [str(v.get("option1", "")).lower(), str(v.get("option2", "")).lower(), str(v.get("option3", "")).lower()]
                                    print(f"   - Checking variant {v.get('id')} options: {opts}")
                                    if any(target_size.lower() in o for o in opts if o):
                                        matched_id = v.get("id")
                                        break
                            
                            if not matched_id and variants:
                                matched_id = variants[0].get("id")
                                print(f"⚠️ [CART PROXY] No size match. Falling back to first variant ID: {matched_id}")
                            
                            if matched_id:
                                print(f"✅ [CART PROXY] Swapped {orig_id} -> {matched_id}")
                                item["id"] = int(matched_id)
                        else:
                            print(f"❌ [CART PROXY] Shopify Admin API failed (Status {v_res.status_code}): {v_res.text[:200]}")
                            item["id"] = int(orig_id)
                    except Exception as e:
                        print(f"⚠️ [CART PROXY] Error during ID resolution: {e}")
                        item["id"] = int(orig_id)
                else:
                    print(f"🚨 [CART PROXY] CRITICAL: Access Token missing for {client_id}. Cannot fix Product ID!")
                    try:
                        item["id"] = int(orig_id)
                    except:
                        pass
                
                print(f"Final Matched Variant ID for this item: {item['id']}")
        
        # 5. Forward the request to Shopify
        print(f"\n--- [CART PROXY FINAL PAYLOAD] ---")
        import json
        payload_str = json.dumps(body, indent=2)
        print(payload_str)
        print(f"Forwarding to: {store_url}/cart/add.js")
        
        response = requests.post(
            f"{store_url}/cart/add.js",
            json=body,
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        
        print(f"--- [CART PROXY SHOPIFY RESPONSE] ---")
        print(f"Status: {response.status_code}")
        
        try:
            return response.json()
        except Exception as e:
            print(f"⚠️ [CART PROXY] Shopify sent non-JSON response: {e}")
            return {
                "error": "Invalid Shopify response",
                "status_code": response.status_code,
                "text": response.text[:300]
            }
    except Exception as e:
        print(f"[CART PROXY] Error: {e}")
        return {"error": str(e), "success": False}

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


@app.get("/debug/history/{client_id}/{user_id}")
async def get_pinecone_history(client_id: str, user_id: str):
    """Debug endpoint to verify chat history in Pinecone."""
    try:
        from conversation_memory import ConversationMemory
        memory = ConversationMemory()
        context = memory.get_user_context(client_id, user_id)
        return {
            "client_id": client_id,
            "user_id": user_id,
            "conversation_id": context.get("conversation_id"),
            "memory_type": os.getenv("MEMORY_TYPE", "local"),
            "prefix": os.getenv("PINECONE_HISTORY_NAMESPACE_PREFIX", ""),
            "history": context.get("recent_messages", []),
            "summary": context.get("summary"),
            "last_intent": context.get("last_intent")
        }
    except Exception as e:
        return {"error": str(e)}

@app.get("/debug/storage-status")
async def storage_status():
    """Check storage status (GCS + Pinecone) - Pure Pinecone Strategy."""
    result = {
        "is_gcp": False,
        "use_gcs": False,
        "bucket_name": None,
        "bucket_accessible": False,
        "pinecone_connected": False,
        "pinecone_index_stats": {},
        "env_vars": {
            "K_CONFIGURATION": os.getenv("K_CONFIGURATION"),
            "GAE_APPLICATION": os.getenv("GAE_APPLICATION"),
            "GCS_BUCKET": os.getenv("GCS_BUCKET"),
            "PINECONE_HOST": os.getenv("PINECONE_HOST")
        },
        "errors": []
    }
    
    # 1. Check GCS (for config files like clients.json)
    try:
        if gcs_storage:
            result["is_gcp"] = gcs_storage.is_gcp
            result["use_gcs"] = gcs_storage.use_gcs
            result["bucket_name"] = gcs_storage.bucket_name
            
            if gcs_storage.use_gcs and gcs_storage.bucket:
                try:
                    blobs = list(gcs_storage.bucket.list_blobs(max_results=10))
                    result["bucket_accessible"] = True
                    result["sample_files"] = [b.name for b in blobs if ".zip" not in b.name]
                except Exception as e:
                    result["errors"].append(f"GCS access error: {str(e)}")
    except Exception as e:
        result["errors"].append(f"GCS check error: {str(e)}")

    # 2. Check Pinecone (Primary Vector Store)
    try:
        if pinecone_storage and pinecone_storage.index:
            result["pinecone_connected"] = True
            stats = pinecone_storage.index.describe_index_stats()
            result["pinecone_index_stats"] = {
                "total_vector_count": stats.get('total_vector_count', 0),
                "namespaces": {k: v.get('vector_count', 0) for k, v in stats.get('namespaces', {}).items()}
            }
        else:
            result["errors"].append("Pinecone not connected")
    except Exception as e:
        result["errors"].append(f"Pinecone check error: {str(e)}")
    
    return result


@app.get("/debug/sample/{client_id}")
async def debug_sample(client_id: str):
    """Peek inside Pinecone for a sample product."""
    try:
        from pinecone_storage import pinecone_storage
        # Search for anything to get a sample
        results = pinecone_storage.index.query(
            namespace=client_id,
            vector=[0.0] * 1536, 
            top_k=1,
            include_metadata=True
        )
        return results.to_dict()
    except Exception as e:
        return {"error": str(e)}

@app.get("/debug/{client_id}")
async def debug_client(client_id: str):
    """Debug endpoint to check training status for a client (Pinecone)."""
    
    result = {
        "client_id": client_id,
        "storage_mode": "Pure Pinecone",
        "pinecone_connected": False,
        "products_count": 0,
        "company_info_count": 0,
        "training_log": None,
        "errors": []
    }
    
    try:
        if pinecone_storage and pinecone_storage.index:
            result["pinecone_connected"] = True
            
            try:
                index_stats = pinecone_storage.index.describe_index_stats()
                namespaces = index_stats.get('namespaces', {})
                
                result["products_count"] = namespaces.get(client_id, {}).get('vector_count', 0)
                result["company_info_count"] = namespaces.get(f"{client_id}_company", {}).get('vector_count', 0)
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
        ai_model = client.get("ai_model", "openai")
        
        result = chat_controller.chat(
            client_id=client_id,
            user_id=request.user_id,
            message=request.message,
            ai_model=ai_model,
            client_info=client
        )
        
        if result.get("success"):
            return ChatResponse(
                success=True,
                answer=result["answer"],
                sources=result.get("sources", []),
                cost=result.get("cost", 0.0),
                handoff_to_agent=result.get("handoff_to_agent", False),
                is_empty=result.get("is_empty", False)
            )
        else:
            return ChatResponse(
                success=False,
                answer=result.get("answer", "Error processing request"),
                cost=result.get("cost", 0.0),
                handoff_to_agent=result.get("handoff_to_agent", False),
                is_empty=result.get("is_empty", False),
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
        from pinecone_storage import pinecone_storage
        print(f"\n[TRAIN] Starting training for {client_id}")
        print(f"[TRAIN] Wiping old memory for {client_id} to prevent stale IDs...")
        pinecone_storage.delete_namespace(client_id)
        
        print(f"[TRAIN] Platform: {platform}, AI Model: {ai_model}")
        print(f"[TRAIN] Credentials provided: {bool(credentials)}")
        if credentials:
            print(f"[TRAIN] Credential keys: {list(credentials.keys())}")
        
        if platform == "shopify" and credentials:
            store_url = credentials.get("store_url")
            token = credentials.get("access_token")
            token_preview = f"{token[:6]}...{token[-4:]}" if token else "None"
            
            print(f"🚀 [TRAIN DEBUG] Using Store URL: {store_url}")
            print(f"🚀 [TRAIN DEBUG] Using Token: {token_preview}")
            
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


@app.get("/train/{client_id}")
async def train_client_get(client_id: str, background_tasks: BackgroundTasks):
    """Browser-friendly training link."""
    try:
        client_config = chat_controller.config_manager.get_config(client_id)
        if not client_config:
            # Emergency fallback for shopify_store_1
            if client_id == "shopify_store_1":
                client_config = {
                    "platform": "shopify",
                    "platform_credentials": {
                        "store_url": "https://mayilo.in",
                        "access_token": os.getenv("SHOPIFY_ACCESS_TOKEN")
                    }
                }
            else:
                return {"success": False, "error": f"Client {client_id} not found"}
        
        platform = client_config.get("platform", "shopify")
        credentials = client_config.get("platform_credentials")
        ai_model = client_config.get("ai_model", "openai")
        api_url = "https://ai-widget-service-ogh7ys5qrq-uc.a.run.app"
        
        background_tasks.add_task(_run_training, client_id, platform, api_url, credentials, ai_model)
        return {
            "success": True, 
            "client_id": client_id, 
            "message": f"Training started for {client_id} via browser."
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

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


def get_shopify_handle(url: str) -> str:
    """Robustly extract the shop handle (e.g., 'test-store') from any URL format."""
    if not url:
        return ""
    import re
    # Remove protocol (case-insensitive)
    clean = re.sub(r'^https?://', '', url.strip(), flags=re.IGNORECASE)
    # Remove .myshopify.com and everything after it
    clean = re.sub(r'\.myshopify\.com.*$', '', clean, flags=re.IGNORECASE)
    # Remove any trailing/leading slashes just in case
    clean = clean.strip('/')
    return clean


def _fetch_shopify_products(credentials: dict) -> list:
    """Fetch ALL products from Shopify API with pagination."""
    try:
        store_url = credentials.get("store_url")
        access_token = credentials.get("access_token")
        
        if not store_url or not access_token:
            print("❌ Missing Shopify credentials")
            return []
        
        store_name = get_shopify_handle(store_url)
        headers = {
            "X-Shopify-Access-Token": access_token,
            "Content-Type": "application/json",
            "User-Agent": "Shopify-Python-API-Client/3.0.0"
        }
        base_url = f"https://{store_name}.myshopify.com/admin/api/2024-01/products.json"
        
        # Diagnostic logging (security-safe)
        token_preview = f"{access_token[:6]}...{access_token[-4:]}" if len(access_token) > 10 else "***"
        print(f"[Shopify] Fetching from: {base_url}")
        print(f"[Shopify] Token Preview: {token_preview}")
        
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
        
        print(f"\n{'='*60}")
        print(f"Training {len(products)} products for {client_id} ({platform})")
        print(f"AI Model: {ai_model}")
        print(f"{'='*60}")
        
        # Convert products to documents based on platform
        documents = []
        for product in products:
            import re
            
            name = product.get("title") if platform == "shopify" else product.get("name")
            variants = product.get("variants", []) if platform == "shopify" else []
            first_variant = variants[0] if variants else {}
            
            print(f"\n[TRAIN DEBUG] ---")
            print(f"  Product: {name}")
            print(f"  Variant ID: {first_variant.get('id')}")
            print(f"  Product ID: {product.get('id')}")
            
            if platform == "shopify":
                # Shopify product format
                product_id = str(product.get("id", ""))
                name = product.get("title", "")
                
                variants = product.get("variants", [])
                first_variant = variants[0] if variants else None
                
                if not first_variant:
                    print(f"❌ [TRAIN DEBUG] Skipping {name} - No variants found!")
                    continue

                handle = product.get("handle", "")
                description = (product.get("body_html") or "").replace("<br>", "\n").replace("</p>", "\n")
                description = re.sub('<[^<]+?>', '', description).strip()
                
                sizes_list = []
                for v in variants:
                    # Collect all unique option values (Size, Color, etc.)
                    for i in range(1, 4):
                        opt = v.get(f"option{i}")
                        if opt and opt not in sizes_list:
                            sizes_list.append(str(opt))
                
                sizes_str = ", ".join(sizes_list)
                
                print(f"📦 [TRAIN DEBUG] ALL VARIANTS for {name}:")
                for v in variants:
                    print(f"  - {v.get('title')}")

                print(f"""
✅ [TRAIN PRODUCT]
Name: {name}
Product ID: {product_id}
Variant ID: {first_variant.get('id')}
Sizes: {sizes_str}
""")

                v_map_list = []
                for v in variants:
                    v_title = v.get("title", "")
                    v_id = v.get("id", "")
                    if v_title and v_id:
                        v_map_list.append(f"{v_title}:{v_id}")
                variant_map = "|".join(v_map_list)

                first_variant = variants[0] if variants else {}
                price = first_variant.get("price", "0")
                compare_at_price = first_variant.get("compare_at_price", "")
                sku = first_variant.get("sku", "")
                inventory_quantity = first_variant.get("inventory_quantity")
                currency = "INR"
                
                vendor = product.get("vendor", "")
                product_type = product.get("product_type", "")
                tags = product.get("tags", "")
                
                images = product.get("images", [])
                image = images[0].get("src", "") if images else ""
                
                store_name = product.get('_store_name', '')
                url = f"https://{store_name}.myshopify.com/products/{handle}" if handle and store_name else ""
                
                status = product.get("status", "active")
                inventory_management = first_variant.get("inventory_management")
                inventory_policy = first_variant.get("inventory_policy", "continue")
                
                try:
                    is_in_stock = (inventory_management is None or 
                                  (inventory_quantity is None) or
                                  (inventory_quantity is not None and int(inventory_quantity) > 0) or 
                                  inventory_policy == "continue")
                    availability = "in stock" if status == "active" and is_in_stock else "out of stock"
                    on_sale = bool(compare_at_price and float(compare_at_price or 0) > float(price or 0))
                except (ValueError, TypeError):
                    availability = "in stock" if status == "active" else "out of stock"
                    on_sale = False
                
            elif platform == "woocommerce":
                # WooCommerce product format
                product_id = str(product.get("id", ""))
                name = product.get("name", "")
                description = (product.get("description") or "").replace("<br>", "\n").replace("</p>", "\n")
                description = re.sub('<[^<]+?>', '', description).strip()
                
                price = product.get("price", "0")
                regular_price = product.get("regular_price", "")
                sale_price = product.get("sale_price", "")
                compare_at_price = regular_price if sale_price else ""
                sku = product.get("sku", "")
                currency = "USD"
                
                categories = product.get("categories", [])
                product_type = categories[0].get("name", "") if categories else ""
                tags_list = product.get("tags") or []
                tags = ", ".join([t.get("name", "") for t in tags_list])
                vendor = ""
                
                images = product.get("images", [])
                image = images[0].get("src", "") if images else ""
                url = product.get("permalink", "")
                
                stock_status = product.get("stock_status", "instock")
                manage_stock = product.get("manage_stock", False)
                availability = "in stock" if stock_status == "instock" or not manage_stock else "out of stock"
                on_sale = product.get("on_sale", False) or False
            else:
                continue
            
            # Build metadata for searchable document
            documents.append({
                "page_content": f"Product: {name}\nID: {product_id}\nPrice: {currency} {price}\nDescription: {description[:500]}\nAvailability: {availability}",
                "metadata": {
                    "id": str(first_variant.get("id", product_id)) if platform == "shopify" and first_variant else str(product_id),
                    "product_id": str(product_id),
                    "variant_id": str(first_variant.get("id", product_id)) if platform == "shopify" and first_variant else str(product_id),
                    "variant_map": str(variant_map) if platform == "shopify" else "",
                    "variants": json.dumps(variants) if platform == "shopify" else "[]",
                    "name": str(name),
                    "price": str(price),
                    "compare_at_price": str(compare_at_price),
                    "currency": str(currency),
                    "sku": str(sku),
                    "category": str(product_type),
                    "vendor": str(vendor),
                    "tags": str(tags),
                    "image": str(image),
                    "url": str(url),
                    "availability": str(availability),
                    "on_sale": "true" if on_sale else "false",
                    "source": str(platform),
                    "sizes": str(sizes_str)
                }
            })
        
        if not documents:
            print(f"[Pinecone] No documents to train for {client_id}")
            return
            
        print(f"[Pinecone] Upserting {len(documents)} products...")
        success = pinecone_storage.upsert_products(client_id, documents)
        
        if success:
            print(f"[Pinecone] ✓ Training complete for {client_id}")
        else:
            print(f"[Pinecone] ✗ Training failed for {client_id}")
            
        print(f"{'='*60}\n")
        
    except Exception as e:
        print(f"[TRAIN] Error in _train_products_to_pinecone: {e}")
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
async def upload_company_info(request: CompanyInfoRequest, req: Request, background_tasks: BackgroundTasks):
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
        client = get_client_from_headers(req)
        ai_model = client.get("ai_model", "openai")
        
        background_tasks.add_task(
            _train_company_info_background,
            client_id,
            company_info,
            ai_model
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


@app.post("/api/test-company-training")
async def test_company_training(req: Request):
    """
    DEBUG ENDPOINT: Test company info training SYNCHRONOUSLY.
    This will show errors directly in the response instead of hiding in background.
    
    Send JSON body: {"client_id": "your_id", "company_info": "your text"}
    """
    try:
        body = await req.json()
        client_id = body.get("client_id")
        company_info = body.get("company_info", "")
        
        if not client_id or not company_info:
            return {"success": False, "error": "client_id and company_info required"}
        
        # Step 1: Import dependencies
        try:
            from pinecone_storage import pinecone_storage as ps
            from langchain_text_splitters import RecursiveCharacterTextSplitter
            from langchain_core.documents import Document
        except Exception as e:
            return {"success": False, "step": "import", "error": str(e)}
        
        # Step 2: Check Pinecone connection
        if not ps or not ps.enabled:
            return {
                "success": False, 
                "step": "pinecone_check",
                "error": "Pinecone not enabled",
                "api_key_set": bool(os.getenv("PINECONE_API_KEY")),
                "host_set": bool(os.getenv("PINECONE_HOST"))
            }
        
        # Step 3: Split text
        try:
            text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=500, chunk_overlap=100, length_function=len
            )
            chunks = text_splitter.split_text(company_info)
        except Exception as e:
            return {"success": False, "step": "text_splitting", "error": str(e)}
        
        # Step 4: Create documents
        try:
            doc_objects = [
                Document(page_content=chunk, metadata={"type": "company_info", "source": "api_upload"})
                for chunk in chunks
            ]
        except Exception as e:
            return {"success": False, "step": "create_documents", "error": str(e)}
        
        # Step 5: Delete existing namespace
        namespace = f"{client_id}_company"
        try:
            ps.index.delete(delete_all=True, namespace=namespace)
            delete_result = "OK"
        except Exception as e:
            delete_result = f"FAILED: {e}"
        
        # Step 6: Generate embeddings
        try:
            texts = [doc.page_content for doc in doc_objects]
            embeddings = ps._get_embeddings(texts)
            embed_result = f"OK - {len(embeddings)} embeddings, dim={len(embeddings[0]) if embeddings else 'N/A'}"
        except Exception as e:
            import traceback
            return {"success": False, "step": "generate_embeddings", "error": str(e), "traceback": traceback.format_exc()}
        
        if not embeddings:
            return {"success": False, "step": "generate_embeddings", "error": "Empty embeddings returned - check OPENAI_API_KEY"}
        
        # Step 7: Build vectors
        try:
            vectors = []
            for i, (doc, embedding) in enumerate(zip(doc_objects, embeddings)):
                vectors.append({
                    'id': f'company_info_{i}',
                    'values': embedding,
                    'metadata': {
                        'page_content': doc.page_content,
                        'type': 'company_info',
                        'source': str(doc.metadata.get('source', 'upload')),
                    }
                })
            vector_result = f"OK - {len(vectors)} vectors"
        except Exception as e:
            import traceback
            return {"success": False, "step": "build_vectors", "error": str(e), "traceback": traceback.format_exc()}
        
        # Step 8: Upsert to Pinecone
        try:
            ps.index.upsert(vectors=vectors, namespace=namespace)
            upsert_result = "OK"
        except Exception as e:
            import traceback
            return {"success": False, "step": "pinecone_upsert", "error": str(e), "traceback": traceback.format_exc()}
        
        # Step 9: Verify
        import time
        time.sleep(2)  # Wait for Pinecone to index
        try:
            stats = ps.index.describe_index_stats()
            ns = stats.get('namespaces', {})
            company_count = ns.get(namespace, {}).get('vector_count', 0)
        except Exception as e:
            company_count = f"stats_error: {e}"
        
        return {
            "success": True,
            "chunks_created": len(chunks),
            "documents_created": len(doc_objects),
            "step_results": {
                "delete_namespace": delete_result,
                "generate_embeddings": embed_result,
                "build_vectors": vector_result,
                "pinecone_upsert": upsert_result
            },
            "company_info_count_after": company_count,
            "namespace": namespace
        }
    
    except Exception as e:
        import traceback
        return {"success": False, "error": str(e), "traceback": traceback.format_exc()}


@app.post("/api/upload-company-file", response_model=CompanyInfoResponse)
async def upload_company_file(
    req: Request,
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
        client = get_client_from_headers(req)
        ai_model = client.get("ai_model", "openai")
        
        background_tasks.add_task(
            _train_company_info_background,
            client_id,
            company_info,
            ai_model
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


def _train_company_info_background(client_id: str, company_info: str, ai_model: str = "openai"):
    """Train company info in background using Pinecone."""
    try:
        from pinecone_storage import pinecone_storage
        from langchain_text_splitters import RecursiveCharacterTextSplitter
        from langchain_core.documents import Document
        
        print(f"\n{'='*60}")
        print(f"Training Company Info for {client_id}")
        print(f"{'='*60}\n")
        
        # Step 1: Split into chunks
        print(f"[1/2] Splitting company info into chunks...")
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=500,
            chunk_overlap=100,
            length_function=len
        )
        
        chunks = text_splitter.split_text(company_info)
        print(f"  ✓ Created {len(chunks)} chunks")
        
        # Step 2: Sync to Pinecone
        print(f"[2/2] Syncing to Pinecone...")
        doc_objects = [
            Document(
                page_content=chunk, 
                metadata={"type": "company_info", "source": "api_upload"}
            ) for chunk in chunks
        ]
        
        success = pinecone_storage.upsert_company_info(client_id, doc_objects)
        
        if success:
            print(f"\n✅ Company Info Training Complete for {client_id}!")
            print(f"  ✓ Data stored in Pinecone namespace: {client_id}_company")
        else:
            print(f"❌ Pinecone sync failed for company info")
            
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
            url = product.get('url', product.get('link', ''))
            
            # Additional fields from portal
            compare_price = product.get('compare_at_price', '')
            availability = product.get('availability', 'in stock')
            on_sale = product.get('on_sale', False)
            
            text = f"Product: {product_name}\n"
            text += f"ID: {product_id}\n"
            text += f"Price: {currency} {price}\n"
            if compare_price:
                text += f"Original Price: {currency} {compare_price}\n"
            if url:
                text += f"Link: {url}\n"
            
            if description:
                text += f"Description: {description[:500]}\n"
            if category:
                text += f"Category: {category}\n"
            text += f"Availability: {availability}\n"
            if on_sale:
                text += "On Sale: Yes\n"
            
            for key, value in product.items():
                if key not in ['product_id', 'catalogid', 'name', 'price', 'description', 'image', 'category', 'currency', 'availability', 'compare_at_price', 'on_sale', 'url', 'link']:
                    if value:
                        text += f"{key.title()}: {value}\n"
            
            documents.append({
                'page_content': text,
                'metadata': {
                    'product_id': product_id,
                    'name': product_name,
                    'price': str(price),
                    'compare_at_price': str(compare_price) if compare_price else "",
                    'currency': currency,
                    'category': category,
                    'catalogid': catalogid,
                    'image': image,
                    'url': url,
                    'availability': availability,
                    'on_sale': 'true' if on_sale else 'false',
                    'source': 'portal_api',
                    'variant_id': product_id
                }
            })
        
        doc_time = time.time() - step_start
        log_msg(f"  ✓ Created {len(documents)} documents ({doc_time:.2f}s)")
        
        log_msg(f"[2/2] Upserting to Pinecone...")
        step_start = time.time()
        
        success = pinecone_storage.upsert_products(client_id, documents)
        
        upload_time = time.time() - step_start
        
        if success:
            log_msg(f"  ✓ Uploaded to Pinecone ({upload_time:.2f}s)")
        else:
            log_msg(f"  ⚠️ Pinecone upload failed")
        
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
        log_msg(f"     - Cloud Sync:        {upload_time:.2f}s")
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
