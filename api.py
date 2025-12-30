"""
WhatsApp AI Chatbot API - SaaS Ready
Multi-tenant system with complete data isolation
Just send: client_id, user_id, message → Get response
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks, UploadFile, File, Form
from pydantic import BaseModel, Field, validator
from typing import Optional, Dict, Any, List
import os
import sys
import requests
from dotenv import load_dotenv

from chat_controller import ChatController
from client_manager import ClientManager
from gcs_storage import gcs_storage

# Add training scripts to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'training'))

# Load .env file - reads PORTAL_API_URL and all other keys
load_dotenv()

app = FastAPI(title="WhatsApp AI Chatbot", version="3.0.0")
chat_controller = ChatController()
client_manager = ClientManager()


@app.on_event("startup")
async def startup_event():
    """
    Restore vector stores from GCS on startup.
    In GCP (Cloud Run): Download zip files from GCS and extract locally.
    This ensures runtime queries NEVER access GCS directly.
    """
    if gcs_storage.use_gcs:
        print("\n" + "="*70)
        print("STARTUP: Restoring vector stores from GCS...")
        print("="*70)
        
        client_ids = list(client_manager.clients.keys())
        print(f"Found {len(client_ids)} registered clients")
        
        results = gcs_storage.restore_all_clients(client_ids)
        
        restored = sum(1 for v in results.values() if v)
        print(f"\nRestored {restored}/{len(client_ids)} vector stores from GCS")
        print("="*70 + "\n")
    else:
        print("[STARTUP] Not in GCP environment, using local vector stores")


class ChatRequest(BaseModel):
    """SaaS Chat Request - Requires both client_id and user_id for data isolation."""
    client_id: str = Field(..., description="Your store/business ID (e.g., 'myshop')", min_length=1)
    user_id: str = Field(..., description="Customer/WhatsApp ID (e.g., '+1234567890')", min_length=1)
    message: str = Field(..., description="Customer message", min_length=1)
    
    @validator('client_id', 'user_id', 'message')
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
    """Debug endpoint to check training status for a client."""
    import json
    
    result = {
        "client_id": client_id,
        "client_exists": False,
        "chroma_db_exists": False,
        "products_collection_exists": False,
        "company_info_collection_exists": False,
        "products_count": 0,
        "company_info_count": 0,
        "training_log": None,
        "errors": []
    }
    
    try:
        # Check client registry
        client = client_manager.get_client(client_id)
        result["client_exists"] = client is not None
        if client:
            result["client_info"] = {
                "name": client.get("name"),
                "platform": client.get("platform"),
                "ai_model": client.get("ai_model")
            }
        
        # Check ChromaDB path
        chroma_path = f"data/clients/{client_id}/chroma_db"
        result["chroma_db_path"] = chroma_path
        result["chroma_db_exists"] = os.path.exists(chroma_path)
        
        if result["chroma_db_exists"]:
            # Try to load and count products
            try:
                from langchain_community.vectorstores import Chroma
                from langchain_openai import OpenAIEmbeddings
                
                embeddings = OpenAIEmbeddings(api_key=os.getenv("OPENAI_API_KEY"))
                
                # Check products collection
                try:
                    products_store = Chroma(
                        persist_directory=chroma_path,
                        embedding_function=embeddings,
                        collection_name="products"
                    )
                    # Get collection count
                    collection = products_store._collection
                    result["products_count"] = collection.count()
                    result["products_collection_exists"] = result["products_count"] > 0
                except Exception as e:
                    result["errors"].append(f"Products collection error: {str(e)}")
                
                # Check company_info collection
                try:
                    company_store = Chroma(
                        persist_directory=chroma_path,
                        embedding_function=embeddings,
                        collection_name="company_info"
                    )
                    collection = company_store._collection
                    result["company_info_count"] = collection.count()
                    result["company_info_collection_exists"] = result["company_info_count"] > 0
                except Exception as e:
                    result["errors"].append(f"Company info collection error: {str(e)}")
                    
            except Exception as e:
                result["errors"].append(f"ChromaDB load error: {str(e)}")
        
        # Check training log
        log_path = f"data/clients/{client_id}/training_log.txt"
        if os.path.exists(log_path):
            with open(log_path, 'r', encoding='utf-8') as f:
                result["training_log"] = f.read()[-2000:]  # Last 2000 chars
        
        return result
        
    except Exception as e:
        result["errors"].append(f"Debug error: {str(e)}")
        return result


@app.post("/client/create", response_model=CreateClientResponse)
async def create_client(request: CreateClientRequest) -> CreateClientResponse:
    """
    Create a new client with platform and credentials.
    
    Parameters:
    - client_id: Unique identifier (e.g., "shopify_store_1")
    - name: Client business name
    - website_url: Client's website
    - whatsapp_number: Contact number
    - platform: Platform type (shopify, woocommerce, meta, custom)
    - ai_model: AI model (openai or gemini)
    - platform_credentials: Platform-specific credentials (dict)
    
    Example:
    {
      "client_id": "shopify_store_1",
      "name": "My Shopify Store",
      "website_url": "https://mystore.myshopify.com",
      "whatsapp_number": "+1-555-0100",
      "platform": "shopify",
      "ai_model": "openai",
      "platform_credentials": {
        "store_url": "https://mystore.myshopify.com",
        "access_token": "shppa_e23a8f7bc123"
      }
    }
    """
    try:
        # Check if client already exists
        if client_manager.client_exists(request.client_id):
            return CreateClientResponse(
                success=False,
                client_id=request.client_id,
                error=f"Client '{request.client_id}' already exists"
            )
        
        # Add client with platform and credentials
        success = client_manager.add_client(
            client_id=request.client_id,
            name=request.name,
            website_url=request.website_url,
            whatsapp_number=request.whatsapp_number,
            ai_model=request.ai_model,
            platform=request.platform,
            platform_credentials=request.platform_credentials or {}
        )
        
        if success:
            has_creds = bool(request.platform_credentials)
            return CreateClientResponse(
                success=True,
                client_id=request.client_id,
                message=f"Client '{request.client_id}' created successfully{'with credentials' if has_creds else ''}",
                platform=request.platform,
                has_credentials=has_creds
            )
        else:
            return CreateClientResponse(
                success=False,
                client_id=request.client_id,
                error="Failed to create client"
            )
    
    except Exception as e:
        return CreateClientResponse(
            success=False,
            client_id=request.client_id,
            error=f"Error creating client: {str(e)}"
        )


@app.get("/clients")
async def list_clients():
    """
    List all registered clients with their platform and credential status.
    
    Returns:
    - List of clients with id, name, platform, and credential status
    """
    try:
        clients = client_manager.list_clients()
        
        formatted_clients = []
        for client in clients:
            formatted_clients.append({
                "client_id": client.get("client_id"),
                "name": client.get("name"),
                "platform": client.get("platform"),
                "website_url": client.get("website_url"),
                "whatsapp_number": client.get("whatsapp_number"),
                "ai_model": client.get("ai_model"),
                "has_credentials": bool(client.get("platform_credentials")),
                "created_at": client.get("created_at"),
                "last_crawled": client.get("last_crawled")
            })
        
        return {
            "success": True,
            "total": len(formatted_clients),
            "clients": formatted_clients
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    """
    Main Chat API - SaaS Ready!
    
    Complete data isolation: Every client_id + user_id pair has separate data.
    
    Parameters:
    - client_id: Your business/store ID (e.g., "myshop", "walmart")
    - user_id: Customer/WhatsApp ID (e.g., "+1234567890")
    - message: Customer message
    
    Response:
    - AI response with conversation memory
    - Product search results (if trained)
    - Order information (if available)
    
    Data Isolation:
    - Each (client_id, user_id) pair has SEPARATE conversations
    - Conversation history is NEVER mixed between clients
    - Each client has SEPARATE product database
    - Same user_id can have different conversations in different clients
    
    Example (Client A - myshop):
    {
      "client_id": "myshop",
      "user_id": "+1234567890",
      "message": "Do you have Batman shirts?"
    }
    
    Example (Client B - walmart, same user):
    {
      "client_id": "walmart",
      "user_id": "+1234567890",
      "message": "Do you have Batman shirts?"
    }
    → Different response! Different conversation history!
    → Different products searched!
    """
    try:
        # Validate client_id and user_id (SaaS security)
        if not request.client_id or not request.user_id:
            return ChatResponse(
                success=False,
                answer="Error: Both client_id and user_id are required",
                error="Missing required identifiers"
            )
        
        # Process chat with complete isolation
        result = chat_controller.chat(
            client_id=request.client_id,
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


def _run_training(client_id: str, platform: str, api_url: str):
    """Background task: Run training without blocking API."""
    try:
        if platform == "shopify":
            from train_from_shopify import train_from_shopify
            train_from_shopify(client_id, api_url)
        elif platform == "woocommerce":
            from train_from_woocommerce import train_from_woocommerce
            train_from_woocommerce(client_id, api_url)
        elif platform == "meta":
            from train_from_meta import train_from_meta
            train_from_meta(client_id, api_url)
        elif platform == "custom":
            from train_from_excel import train_from_excel
            train_from_excel(client_id)
    except Exception as e:
        print(f"❌ Background training error for {client_id}: {e}")


@app.post("/train/{client_id}", response_model=TrainResponse)
async def train_client(client_id: str, background_tasks: BackgroundTasks, api_url: str = "http://localhost:5000") -> TrainResponse:
    """
    Train AI for a specific client (runs in background).
    
    Automatically detects platform and trains using appropriate method.
    Training runs in the background - the API returns immediately.
    
    Parameters:
    - client_id: Client identifier (e.g., "shopify_store_1")
    - api_url: Backend API URL (defaults to http://localhost:5000)
    
    Returns:
    - success: True (training started in background)
    - platform: Detected platform
    - message: Status message
    
    Example:
    POST http://localhost:5000/train/shopify_store_1
    
    Returns immediately while training runs in background
    """
    try:
        # Get client from registry
        client = client_manager.get_client(client_id)
        
        if not client:
            return TrainResponse(
                success=False,
                client_id=client_id,
                error=f"Client '{client_id}' not found"
            )
        
        platform = client.get("platform")
        
        if not platform:
            return TrainResponse(
                success=False,
                client_id=client_id,
                error=f"Client '{client_id}' has no platform configured"
            )
        
        # Add training as background task - returns immediately!
        background_tasks.add_task(_run_training, client_id, platform, api_url)
        
        return TrainResponse(
            success=True,
            client_id=client_id,
            platform=platform,
            message=f"Training started for {client_id} ({platform}). Check /clients to see progress."
        )
    
    except Exception as e:
        return TrainResponse(
            success=False,
            client_id=client_id,
            error=f"Error: {str(e)}"
        )


@app.get("/api/products")
async def get_products(client_id: str, platform: str = None):
    """
    Get products from platform API.
    
    Fetches real products from Shopify, WooCommerce, Meta, or custom sources
    using credentials stored in the client registry.
    
    Parameters:
    - client_id: Client identifier
    - platform: Platform type (shopify, woocommerce, meta, custom)
    
    Returns:
    - success: True/False
    - products: List of products from platform
    """
    try:
        client = client_manager.get_client(client_id)
        
        if not client:
            return {
                "success": False,
                "error": f"Client '{client_id}' not found"
            }
        
        client_platform = client.get("platform") or platform
        credentials = client.get("platform_credentials", {})
        
        if not client_platform:
            return {
                "success": False,
                "error": f"No platform configured for client '{client_id}'"
            }
        
        products = []
        
        # Fetch from appropriate platform
        if client_platform == "shopify":
            products = _fetch_shopify_products(credentials)
        elif client_platform == "woocommerce":
            products = _fetch_woocommerce_products(credentials)
        elif client_platform == "meta":
            products = _fetch_meta_products(credentials)
        elif client_platform == "custom":
            # Custom uses Excel file - just return empty for API
            return {
                "success": True,
                "client_id": client_id,
                "platform": client_platform,
                "products": [],
                "note": "Custom products stored in Excel file. Use train_from_excel.py to train."
            }
        else:
            return {
                "success": False,
                "error": f"Unknown platform: {client_platform}"
            }
        
        return {
            "success": True,
            "client_id": client_id,
            "platform": client_platform,
            "products": products,
            "product_count": len(products)
        }
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        return {
            "success": False,
            "error": str(e)
        }


def _fetch_shopify_products(credentials: dict) -> list:
    """Fetch products from Shopify API."""
    try:
        store_url = credentials.get("store_url")
        access_token = credentials.get("access_token")
        
        if not store_url or not access_token:
            print("❌ Missing Shopify credentials")
            return []
        
        # Extract store name from URL
        store_name = store_url.replace("https://", "").replace(".myshopify.com", "")
        
        headers = {"X-Shopify-Access-Token": access_token}
        url = f"https://{store_name}.myshopify.com/admin/api/2024-01/products.json"
        
        response = requests.get(url, headers=headers, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            return data.get("products", [])
        else:
            print(f"❌ Shopify error {response.status_code}: {response.text[:200]}")
            return []
    except Exception as e:
        print(f"❌ Error fetching Shopify products: {e}")
        return []


def _fetch_woocommerce_products(credentials: dict) -> list:
    """Fetch products from WooCommerce API."""
    try:
        site_url = credentials.get("site_url")
        consumer_key = credentials.get("consumer_key")
        consumer_secret = credentials.get("consumer_secret")
        
        if not all([site_url, consumer_key, consumer_secret]):
            print("❌ Missing WooCommerce credentials")
            return []
        
        url = f"{site_url}/wp-json/wc/v3/products"
        auth = (consumer_key, consumer_secret)
        
        response = requests.get(url, auth=auth, timeout=10)
        
        if response.status_code == 200:
            return response.json()
        else:
            print(f"❌ WooCommerce error {response.status_code}: {response.text[:200]}")
            return []
    except Exception as e:
        print(f"❌ Error fetching WooCommerce products: {e}")
        return []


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
async def sync_products(client_id: str, background_tasks: BackgroundTasks):
    """
    Sync and train products from external portal API.
    
    FLOW:
    1. Portal calls: POST /api/sync?client_id=meta_store_1
    2. We call YOUR API (URL configured in client) with client_id
    3. Your API sends products in response
    4. We receive and train
    
    EXPECTED RESPONSE FORMAT FROM YOUR API:
    YOUR_API should send products in this JSON format:
    
    {
        "success": true,
        "products": [
            {
                "product_id": "123456",           ← REQUIRED
                "catalogid": "cat_123",           ← REQUIRED
                "name": "Running Shoes",
                "price": 99.99,
                "description": "Great shoes",
                "image": "https://example.com/image.jpg",
                "availability": "in_stock"
            },
            ...
        ]
    }
    
    MINIMUM REQUIRED FIELDS PER PRODUCT:
    - product_id: Unique product identifier
    - catalogid: Catalog identifier
    - name: Product name
    - price: Product price
    
    Parameters:
    - client_id: Your client identifier
    
    Returns:
    - success: True/False
    - products_received: Number of products received
    - message: Status message
    """
    try:
        # Get client
        client = client_manager.get_client(client_id)
        
        if not client:
            return SyncResponse(
                success=False,
                client_id=client_id,
                error=f"Client '{client_id}' not found"
            )
        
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
        
        # Check if client exists
        client = client_manager.get_client(client_id)
        if not client:
            return CompanyInfoResponse(
                success=False,
                client_id=client_id,
                error=f"Client '{client_id}' not found. Create client first."
            )
        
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
        
        # Check if client exists
        client = client_manager.get_client(client_id)
        if not client:
            return CompanyInfoResponse(
                success=False,
                client_id=client_id,
                error=f"Client '{client_id}' not found. Create client first."
            )
        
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
    
    Optimized for speed:
    - 1 embedding per product (no chunking)
    - text-embedding-3-small model (~5x faster)
    - Timing logs for debugging
    """
    import time
    import shutil
    total_start = time.time()
    
    try:
        # Create log file for training
        log_file = f"data/clients/{client_id}/training_log.txt"
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        
        # Clear old log
        with open(log_file, "w", encoding="utf-8") as f:
            f.write("")
        
        # Helper function to log to both console and file
        def log_msg(msg):
            print(msg)
            with open(log_file, "a", encoding="utf-8") as f:
                f.write(msg + "\n")
        
        log_msg(f"\n{'='*60}")
        log_msg(f"Training AI for {client_id} from Portal Products")
        log_msg(f"{'='*60}\n")
        
        # Import training utilities
        from langchain_openai import OpenAIEmbeddings
        from langchain_google_genai import GoogleGenerativeAIEmbeddings
        from langchain_community.vectorstores import Chroma
        from langchain_core.documents import Document
        import json
        
        log_msg(f"[1/4] Processing {len(products)} products (1 embedding per product, no chunking)...")
        step_start = time.time()
        
        # Convert products to documents - NO CHUNKING for speed
        documents = []
        for product in products:
            # Extract product fields
            product_name = product.get('name', 'Unknown')
            product_id = str(product.get('product_id', ''))
            catalogid = str(product.get('catalogid', ''))
            price = product.get('price', '0')
            description = product.get('description', '')
            image = product.get('image', '')
            
            # Build product text
            text = f"Product: {product_name}\n"
            text += f"ID: {product_id}\n"
            text += f"Catalog ID: {catalogid}\n"
            text += f"Price: ${price}\n"
            
            if description:
                text += f"Description: {description[:500]}\n"
            if image:
                text += f"Image: {image}\n"
            
            # Add any extra fields
            for key, value in product.items():
                if key not in ['product_id', 'catalogid', 'name', 'price', 'description', 'image']:
                    if value:
                        text += f"{key.title()}: {value}\n"
            
            # Create metadata matching retrieval logic expectations
            metadata_dict = {
                "product": product_name,
                "product_id": product_id,
                "price": str(price),
                "catalogid": catalogid,
                "source": "portal_api"
            }
            
            if image:
                metadata_dict["image"] = image
            
            doc = Document(
                page_content=text,
                metadata=metadata_dict
            )
            documents.append(doc)
        
        doc_time = time.time() - step_start
        log_msg(f"  ✓ Created {len(documents)} documents ({doc_time:.2f}s)")
        
        # Create embeddings
        log_msg(f"[2/4] Initializing embeddings...")
        step_start = time.time()
        
        # Get AI model from client registry
        client = client_manager.get_client(client_id)
        ai_model = client.get("ai_model", "openai") if client else "openai"
        
        if ai_model == "gemini":
            embeddings = GoogleGenerativeAIEmbeddings(
                model="models/embedding-001",
                google_api_key=os.getenv("GEMINI_API_KEY")
            )
            log_msg(f"  → Using Gemini embeddings")
        else:
            embeddings = OpenAIEmbeddings(
                model="text-embedding-3-small",
                api_key=os.getenv("OPENAI_API_KEY")
            )
            log_msg(f"  → Using OpenAI text-embedding-3-small (fast model)")
        
        init_time = time.time() - step_start
        log_msg(f"  ✓ Embeddings initialized ({init_time:.2f}s)")
        
        # Create vector database
        log_msg(f"[3/4] Creating vector database...")
        db_path = f"data/clients/{client_id}/chroma_db"
        
        # Clear old database completely to avoid tenant errors
        if os.path.exists(db_path):
            shutil.rmtree(db_path)
            log_msg(f"  → Cleared old database")
        os.makedirs(db_path, exist_ok=True)
        
        step_start = time.time()
        
        # Use PersistentClient with allow_reset to avoid tenant errors
        import chromadb
        from chromadb.config import Settings
        
        chroma_client = chromadb.PersistentClient(
            path=db_path,
            settings=Settings(
                allow_reset=True,
                anonymized_telemetry=False
            )
        )
        
        # Reset to ensure clean state
        chroma_client.reset()
        log_msg(f"  → Database reset complete")
        
        vectorstore = Chroma.from_documents(
            documents=documents,
            embedding=embeddings,
            client=chroma_client,
            collection_name="products"
        )
        embed_time = time.time() - step_start
        log_msg(f"  ✓ Embeddings created ({embed_time:.2f}s) - {embed_time/len(documents):.2f}s per product")
        
        persist_time = 0.0
        log_msg(f"  ✓ Vector store persisted (using PersistentClient)")
        
        # Sync to GCS (async, non-blocking)
        log_msg(f"[4/4] Finalizing...")
        try:
            from gcs_storage import gcs_storage
            if gcs_storage and gcs_storage.use_gcs:
                log_msg(f"  → Starting background GCS upload...")
                gcs_storage.sync_to_gcs_async(client_id)
        except Exception as e:
            log_msg(f"  ⚠️ GCS sync skipped: {e}")
        
        # Save metadata
        metadata_path = f"data/clients/{client_id}/portal_products_metadata.json"
        metadata = {
            "products_trained": len(products),
            "product_ids": [str(p.get('product_id')) for p in products],
            "catalogids": list(set([str(p.get('catalogid')) for p in products])),
            "training_source": "portal_api"
        }
        
        with open(metadata_path, "w") as f:
            json.dump(metadata, f, indent=2)
        
        total_time = time.time() - total_start
        
        log_msg(f"\n{'='*60}")
        log_msg(f"✅ Training Complete!")
        log_msg(f"{'='*60}")
        log_msg(f"  📊 Timing Summary:")
        log_msg(f"     - Create documents:  {doc_time:.2f}s")
        log_msg(f"     - Init embeddings:   {init_time:.2f}s")
        log_msg(f"     - Generate vectors:  {embed_time:.2f}s ({len(documents)} products)")
        log_msg(f"     - Persist to disk:   {persist_time:.2f}s")
        log_msg(f"     - TOTAL:             {total_time:.2f}s")
        log_msg(f"{'='*60}\n")
    
    except Exception as e:
        import traceback
        error_msg = f"\n❌ Training failed for {client_id}: {str(e)}"
        print(error_msg)
        traceback.print_exc()
        
        # Also log to file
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
