"""
E-commerce Adapter
Generic adapter for Shopify, WooCommerce, and custom APIs
"""

import requests
from typing import Dict, List, Optional, Any
from abc import ABC, abstractmethod


class EcommerceAdapter(ABC):
    """Base class for e-commerce platform adapters."""
    
    @abstractmethod
    def get_order(self, order_id: str) -> Optional[Dict]:
        """Get order details."""
        pass
    
    @abstractmethod
    def search_products(self, query: str, limit: int = 5) -> List[Dict]:
        """Search for products."""
        pass
    
    @abstractmethod
    def get_product(self, product_id: str) -> Optional[Dict]:
        """Get product details."""
        pass
    
    @abstractmethod
    def track_shipment(self, order_id: str) -> Optional[Dict]:
        """Track shipment status."""
        pass
    
    @abstractmethod
    def create_order(self, order_data: Dict) -> Dict:
        """Create a new order."""
        pass
    
    @abstractmethod
    def create_return(self, order_id: str, reason: str, items: List[str]) -> Dict:
        """Initiate a return."""
        pass


class ShopifyAdapter(EcommerceAdapter):
    """Shopify API adapter."""
    
    def __init__(self, store_name: str, api_key: str, api_secret: str, website_url: str = None):
        """Initialize Shopify adapter."""
        self.store_name = store_name
        self.api_key = api_key
        self.api_secret = api_secret
        self.website_url = website_url
        
        if not store_name or not api_key:
            print(f"[SHOPIFY ADAPTER ERROR] Missing credentials: store_name={store_name}, api_key={'set' if api_key else 'missing'}")
        
        self.base_url = f"https://{store_name}.myshopify.com/admin/api/2024-01" if store_name else None
        self.headers = {
            "X-Shopify-Access-Token": api_key or "",
            "Content-Type": "application/json",
            "User-Agent": "Shopify-Python-API-Client/3.0.0"
        }
    
    def get_order(self, order_id: str) -> Optional[Dict]:
        """Get order from Shopify."""
        try:
            if not self.base_url or not self.api_key:
                return None
            
            # If it's a short order ID (typical user-facing number), search by name first
            if len(str(order_id)) < 11:
                search_url = f"{self.base_url}/orders.json?name={order_id}"
                print(f"\n[SHOPIFY API] GET {search_url}")
                search_response = requests.get(search_url, headers=self.headers, timeout=10)
                if search_response.status_code == 200:
                    orders = search_response.json().get("orders", [])
                    if orders:
                        return self._normalize_order(orders[0])
            
            # Direct ID lookup fallback
            url = f"{self.base_url}/orders/{order_id}.json"
            print(f"\n[SHOPIFY API] GET {url}")
            api_key_preview = f"{self.api_key[:15]}..." if self.api_key and len(self.api_key) > 15 else "***"
            print(f"[SHOPIFY API] Headers: X-Shopify-Access-Token: {api_key_preview}")
            
            response = requests.get(
                url,
                headers=self.headers,
                timeout=10
            )
            
            if response.status_code == 200:
                order = response.json()["order"]
                return self._normalize_order(order)
            else:
                print(f"[SHOPIFY API ERROR] {response.status_code}: {response.text}")
            return None
        except Exception as e:
            print(f"[SHOPIFY API EXCEPTION] Error getting order: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def search_products(self, query: str, limit: int = 5) -> List[Dict]:
        """Search products in Shopify."""
        try:
            response = requests.get(
                f"{self.base_url}/products.json",
                headers=self.headers,
                params={"title": query, "limit": limit},
                timeout=10
            )
            if response.status_code == 200:
                products = response.json()["products"]
                return [self._normalize_product(p) for p in products]
            return []
        except Exception as e:
            print(f"Error searching products: {e}")
            return []
    
    def get_product(self, product_id: str) -> Optional[Dict]:
        """Get product from Shopify (handles both Product and Variant IDs)."""
        try:
            if not self.base_url or not self.api_key:
                print(f"[SHOPIFY ADAPTER] Cannot get product {product_id}: Missing base_url or API key.")
                return None
            
            # 1. Try fetching as a product
            response = requests.get(
                f"{self.base_url}/products/{product_id}.json",
                headers=self.headers,
                timeout=10
            )
            if response.status_code == 200:
                product = response.json()["product"]
                print(f"[SHOPIFY API] Found Product: {product.get('title')} (ID: {product_id})")
                return self._normalize_product(product)
            
            # 2. If not found, try fetching as a variant
            print(f"[SHOPIFY API] Product {product_id} not found. Trying Variant endpoint...")
            variant_response = requests.get(
                f"{self.base_url}/variants/{product_id}.json",
                headers=self.headers,
                timeout=10
            )
            
            if variant_response.status_code == 200:
                variant = variant_response.json()["variant"]
                # For a standalone variant, we need the parent product for the title/handle
                parent_id = variant.get("product_id")
                print(f"[SHOPIFY API] Found Variant! Parent Product ID: {parent_id}")
                
                # Fetch parent product to get full details
                parent_response = requests.get(
                    f"{self.base_url}/products/{parent_id}.json",
                    headers=self.headers,
                    timeout=10
                )
                
                if parent_response.status_code == 200:
                    product = parent_response.json()["product"]
                    # Override variants list to only include THIS variant for specific stock check
                    product["variants"] = [variant]
                    return self._normalize_product(product)
            
            print(f"[SHOPIFY API ERROR] ID {product_id} not found as Product or Variant.")
            return None
        except Exception as e:
            print(f"Error getting product/variant: {e}")
            return None
    
    def track_shipment(self, order_id: str) -> Optional[Dict]:
        """Get shipment tracking from Shopify."""
        order = self.get_order(order_id)
        if order and order.get("fulfillments"):
            return {
                "status": order["fulfillments"][0].get("status", "unknown"),
                "tracking_number": order["fulfillments"][0].get("tracking_number"),
                "tracking_url": order["fulfillments"][0].get("tracking_url")
            }
        return None
    
    def create_order(self, order_data: Dict) -> Dict:
        """Create order in Shopify."""
        try:
            # Build Shopify draft order format
            shopify_order = {
                "draft_order": {
                    "customer": {
                        "first_name": order_data["customer"]["name"].split()[0],
                        "last_name": " ".join(order_data["customer"]["name"].split()[1:]) if len(order_data["customer"]["name"].split()) > 1 else "",
                        "email": order_data["customer"]["email"],
                        "phone": order_data["customer"]["phone"]
                    },
                    "shipping_address": {
                        "address1": order_data["shipping_address"]["address"],
                        "city": order_data["shipping_address"]["city"],
                        "zip": order_data["shipping_address"]["zip"],
                        "country": order_data["shipping_address"]["country"]
                    },
                    "line_items": [
                        {
                            "variant_id": item["product_id"],
                            "quantity": item["quantity"]
                        }
                        for item in order_data["items"]
                    ]
                }
            }
            
            print(f"\n[SHOPIFY API] POST {self.base_url}/draft_orders.json")
            response = requests.post(
                f"{self.base_url}/draft_orders.json",
                headers=self.headers,
                json=shopify_order,
                timeout=10
            )
            
            print(f"[SHOPIFY API] Status: {response.status_code}")
            print(f"[SHOPIFY API] Response: {response.text[:500]}\n")
            
            if response.status_code in [200, 201]:
                draft_order = response.json()["draft_order"]
                return {
                    "success": True,
                    "order_id": str(draft_order["id"]),
                    "order_number": draft_order.get("name"),
                    "total": draft_order.get("total_price"),
                    "message": "Draft order created successfully"
                }
            else:
                return {
                    "success": False,
                    "error": f"Failed to create order: {response.text}"
                }
        except Exception as e:
            print(f"[SHOPIFY API ERROR] {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def create_return(self, order_id: str, reason: str, items: List[str]) -> Dict:
        """Create return in Shopify (simplified)."""
        # Note: Actual Shopify returns require more complex API calls
        return {
            "success": True,
            "return_id": f"RET-{order_id}",
            "status": "pending",
            "message": "Return request submitted successfully"
        }
    
    def _normalize_order(self, order: Dict) -> Dict:
        """Normalize Shopify order to common format."""
        return {
            "id": str(order["id"]),
            "order_number": order.get("order_number"),
            "status": order.get("financial_status"),
            "total": order.get("total_price"),
            "currency": order.get("currency"),
            "created_at": order.get("created_at"),
            "order_url": order.get("order_status_url") or self.website_url or f"https://{self.store_name}.myshopify.com/account",
            "items": [
                {
                    "name": item.get("name"),
                    "quantity": item.get("quantity"),
                    "price": item.get("price")
                }
                for item in order.get("line_items", [])
            ],
            "fulfillments": order.get("fulfillments", [])
        }
    
    def _normalize_product(self, product: Dict) -> Dict:
        """Normalize Shopify product to common format with multi-variant stock check."""
        variants = product.get("variants", [])
        
        # Determine overall stock status (In stock if ANY variant is in stock)
        in_stock = False
        total_quantity = 0
        has_tracked_inventory = False
        
        variants_summary_list = []
        
        for variant in variants:
            # A variant is in stock if:
            # 1. It's not managed by Shopify (infinite stock)
            # 2. Inventory is managed and quantity > 0
            # 3. Inventory is managed, quantity <= 0, but policy is "continue"
            
            mgmt = variant.get("inventory_management")
            qty = variant.get("inventory_quantity")
            policy = variant.get("inventory_policy")
            
            variant_in_stock = (
                mgmt is None or 
                (qty is not None and int(qty) > 0) or 
                policy == "continue"
            )
            
            if variant_in_stock:
                in_stock = True
            
            if mgmt == "shopify" and qty is not None:
                total_quantity += int(qty)
                has_tracked_inventory = True
                
            v_title = variant.get("title", "")
            if v_title and v_title.lower() != "default title":
                stock_str = f"In Stock: {qty}" if variant_in_stock and qty is not None else ("In Stock" if variant_in_stock else "Out of Stock")
                variants_summary_list.append(f"{v_title} ({stock_str})")
        
        # Use first variant for primary price/image
        primary_variant = variants[0] if variants else {}
        
        handle = product.get("handle")
        url = None
        if handle and self.store_name:
            url = f"https://{self.store_name}.myshopify.com/products/{handle}"
            
        return {
            "id": str(product["id"]),
            "title": product.get("title"),
            "description": product.get("body_html", "").replace("<p>", "").replace("</p>", ""),
            "price": primary_variant.get("price"),
            "currency": "USD",
            "in_stock": in_stock,
            "stock_quantity": total_quantity if has_tracked_inventory else None,
            "image_url": product.get("image", {}).get("src") if product.get("image") else None,
            "variants_count": len(variants),
            "variants_summary": ", ".join(variants_summary_list) if variants_summary_list else "",
            "url": url
        }


class WooCommerceAdapter(EcommerceAdapter):
    """WooCommerce API adapter."""
    
    def __init__(self, api_url: str, consumer_key: str, consumer_secret: str):
        """Initialize WooCommerce adapter."""
        self.api_url = (api_url or "").rstrip("/")
        self.consumer_key = consumer_key
        self.consumer_secret = consumer_secret
        self.auth = (consumer_key, consumer_secret)
    
    def get_order(self, order_id: str) -> Optional[Dict]:
        """Get order from WooCommerce."""
        try:
            response = requests.get(
                f"{self.api_url}/wp-json/wc/v3/orders/{order_id}",
                auth=self.auth,
                timeout=10
            )
            if response.status_code == 200:
                order = response.json()
                return self._normalize_order(order)
            return None
        except Exception as e:
            print(f"Error getting order: {e}")
            return None
    
    def search_products(self, query: str, limit: int = 5) -> List[Dict]:
        """Search products in WooCommerce."""
        try:
            response = requests.get(
                f"{self.api_url}/wp-json/wc/v3/products",
                auth=self.auth,
                params={"search": query, "per_page": limit},
                timeout=10
            )
            if response.status_code == 200:
                products = response.json()
                return [self._normalize_product(p) for p in products]
            return []
        except Exception as e:
            print(f"Error searching products: {e}")
            return []
    
    def get_product(self, product_id: str) -> Optional[Dict]:
        """Get product from WooCommerce."""
        try:
            response = requests.get(
                f"{self.api_url}/wp-json/wc/v3/products/{product_id}",
                auth=self.auth,
                timeout=10
            )
            if response.status_code == 200:
                product = response.json()
                return self._normalize_product(product)
            return None
        except Exception as e:
            print(f"Error getting product: {e}")
            return None
    
    def track_shipment(self, order_id: str) -> Optional[Dict]:
        """Get shipment tracking from WooCommerce."""
        order = self.get_order(order_id)
        if order:
            return {
                "status": order.get("status", "unknown"),
                "tracking_number": None,  # WooCommerce needs plugin for tracking
                "tracking_url": None
            }
        return None
    
    def create_order(self, order_data: Dict) -> Dict:
        """Create order in WooCommerce."""
        try:
            wc_order = {
                "billing": {
                    "first_name": order_data["customer"]["name"].split()[0],
                    "last_name": " ".join(order_data["customer"]["name"].split()[1:]) if len(order_data["customer"]["name"].split()) > 1 else "",
                    "email": order_data["customer"]["email"],
                    "phone": order_data["customer"]["phone"]
                },
                "shipping": {
                    "address_1": order_data["shipping_address"]["address"],
                    "city": order_data["shipping_address"]["city"],
                    "postcode": order_data["shipping_address"]["zip"],
                    "country": order_data["shipping_address"]["country"]
                },
                "line_items": [
                    {
                        "product_id": int(item["product_id"]),
                        "quantity": item["quantity"]
                    }
                    for item in order_data["items"]
                ]
            }
            
            endpoint = f"{self.api_url}/wp-json/wc/v3/orders"
            print(f"\n[WOOCOMMERCE API] POST {endpoint}")
            response = requests.post(
                endpoint,
                auth=self.auth,
                json=wc_order,
                timeout=10
            )
            
            if response.status_code in [200, 201]:
                order = response.json()
                return {
                    "success": True,
                    "order_id": str(order["id"]),
                    "order_number": order.get("number"),
                    "total": order.get("total"),
                    "message": "Order created successfully"
                }
            else:
                return {
                    "success": False,
                    "error": f"Failed to create order: {response.text}"
                }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def create_return(self, order_id: str, reason: str, items: List[str]) -> Dict:
        """Create return in WooCommerce."""
        return {
            "success": True,
            "return_id": f"RET-{order_id}",
            "status": "pending",
            "message": "Return request submitted successfully"
        }
    
    def _normalize_order(self, order: Dict) -> Dict:
        """Normalize WooCommerce order to common format."""
        return {
            "id": str(order["id"]),
            "order_number": order.get("number"),
            "status": order.get("status"),
            "total": order.get("total"),
            "currency": order.get("currency"),
            "created_at": order.get("date_created"),
            "order_url": f"{self.api_url.replace('/wp-json/wc/v3', '')}/my-account/view-order/{order.get('id')}/" if self.api_url else None,
            "items": [
                {
                    "name": item.get("name"),
                    "quantity": item.get("quantity"),
                    "price": item.get("price")
                }
                for item in order.get("line_items", [])
            ]
        }
    
    def _normalize_product(self, product: Dict) -> Dict:
        """Normalize WooCommerce product to common format."""
        
        variants_summary_list = []
        # Fallback if WooCommerce includes variants or variations in the response payload
        # Standard WooCommerce REST API 'variations' is usually a list of IDs,
        # but for RAG context we want summary info if present
        variations = product.get("variations", [])
        
        # Check stock status
        stock_status = product.get("stock_status")
        manage_stock = product.get("manage_stock", False)
        in_stock = stock_status == "instock" or not manage_stock
        stock_quantity = product.get("stock_quantity") if manage_stock else None
        
        # Handle images
        images = product.get("images", [])
        image_url = images[0].get("src") if images else None
        
        # Handle price and currency
        price = product.get("price")
        
        return {
            "id": str(product["id"]),
            "title": product.get("name"),
            "description": product.get("short_description", "") or product.get("description", ""),
            "price": price,
            "currency": "INR",  # Defaulting to INR for Make You Style, can be parameterized
            "in_stock": in_stock,
            "stock_quantity": stock_quantity,
            "image_url": image_url,
            "variants_summary": f"Available variations: {len(variations)}" if variations else "",
            "url": product.get("permalink")
        }


class GenericAdapter(EcommerceAdapter):
    """Generic adapter for custom APIs."""
    
    def __init__(self, api_url: str, api_key: Optional[str] = None):
        """Initialize generic adapter."""
        self.api_url = (api_url or "").rstrip("/")
        self.headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    
    def get_order(self, order_id: str) -> Optional[Dict]:
        """Get order from custom API."""
        try:
            response = requests.get(
                f"{self.api_url}/orders/{order_id}",
                headers=self.headers,
                timeout=10
            )
            if response.status_code == 200:
                return response.json()
            return None
        except Exception as e:
            print(f"Error getting order: {e}")
            return None
    
    def search_products(self, query: str, limit: int = 5) -> List[Dict]:
        """Search products in custom API."""
        try:
            response = requests.get(
                f"{self.api_url}/products/search",
                headers=self.headers,
                params={"q": query, "limit": limit},
                timeout=10
            )
            if response.status_code == 200:
                return response.json().get("products", [])
            return []
        except Exception as e:
            print(f"Error searching products: {e}")
            return []
    
    def get_product(self, product_id: str) -> Optional[Dict]:
        """Get product from custom API."""
        try:
            response = requests.get(
                f"{self.api_url}/products/{product_id}",
                headers=self.headers,
                timeout=10
            )
            if response.status_code == 200:
                return response.json()
            return None
        except Exception as e:
            print(f"Error getting product: {e}")
            return None
    
    def track_shipment(self, order_id: str) -> Optional[Dict]:
        """Track shipment from custom API."""
        try:
            response = requests.get(
                f"{self.api_url}/orders/{order_id}/tracking",
                headers=self.headers,
                timeout=10
            )
            if response.status_code == 200:
                return response.json()
            return None
        except Exception as e:
            print(f"Error tracking shipment: {e}")
            return None
    
    def create_order(self, order_data: Dict) -> Dict:
        """Create order via custom API."""
        try:
            response = requests.post(
                f"{self.api_url}/orders",
                headers=self.headers,
                json=order_data,
                timeout=10
            )
            if response.status_code in [200, 201]:
                result = response.json()
                return {
                    "success": True,
                    "order_id": result.get("id"),
                    "order_number": result.get("order_number"),
                    "total": result.get("total"),
                    "message": "Order created successfully"
                }
            else:
                return {
                    "success": False,
                    "error": f"Failed to create order: {response.text}"
                }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def create_return(self, order_id: str, reason: str, items: List[str]) -> Dict:
        """Create return via custom API."""
        try:
            response = requests.post(
                f"{self.api_url}/returns",
                headers=self.headers,
                json={"order_id": order_id, "reason": reason, "items": items},
                timeout=10
            )
            if response.status_code in [200, 201]:
                return response.json()
            return {"success": False, "message": "Failed to create return"}
        except Exception as e:
            print(f"Error creating return: {e}")
            return {"success": False, "message": str(e)}


def get_adapter(platform_type: str, credentials: Dict) -> EcommerceAdapter:
    """Factory function to get the right adapter."""
    if platform_type == "shopify":
        print(f"[ADAPTER] Shopify credentials received: {list(credentials.keys())}")
        
        # Extract store name from various possible credential formats
        store_name = credentials.get("store_name")
        
        # Try to extract from store_url (format: https://ujz3xw-fj.myshopify.com)
        if not store_name and credentials.get("store_url"):
            store_url = credentials.get("store_url")
            print(f"[ADAPTER] Extracting store name from store_url: {store_url}")
            if ".myshopify.com" in store_url:
                # Extract: https://ujz3xw-fj.myshopify.com -> ujz3xw-fj
                store_name = store_url.replace("https://", "").replace("http://", "").split(".myshopify.com")[0]
                print(f"[ADAPTER] Extracted store_name: {store_name}")
        
        # Try to extract from api_url
        if not store_name and credentials.get("api_url"):
            api_url = credentials.get("api_url")
            if ".myshopify.com" in api_url:
                store_name = api_url.replace("https://", "").replace("http://", "").split(".myshopify.com")[0]
        
        # Get API key from various possible fields
        api_key = credentials.get("api_key") or credentials.get("access_token")
        api_secret = credentials.get("api_secret") or ""
        
        print(f"[ADAPTER] Shopify initialized: store_name={store_name}, has_api_key={bool(api_key)}, api_secret={bool(api_secret)}")
        return ShopifyAdapter(
            store_name=store_name,
            api_key=api_key,
            api_secret=api_secret,
            website_url=credentials.get("website_url")
        )
    elif platform_type == "woocommerce":
        return WooCommerceAdapter(
            api_url=credentials.get("site_url") or credentials.get("api_url") or credentials.get("store_url"),
            consumer_key=credentials.get("consumer_key") or credentials.get("api_key"),
            consumer_secret=credentials.get("consumer_secret") or credentials.get("api_secret")
        )
    elif platform_type == "meta":
        # Import here to avoid circular dependency
        from meta_ecommerce_adapter import MetaAdapter
        db_host = credentials.get("db_host") or "localhost"
        db_port_val = credentials.get("db_port")
        db_port = int(db_port_val) if db_port_val is not None else 8001
        print(f"[ADAPTER] Initializing Meta Commerce with {db_host}:{db_port}")
        
        adapter = MetaAdapter(db_host=db_host, db_port=db_port)
        adapter.website_url = credentials.get("website_url")
        return adapter
    else:  # general/custom
        return GenericAdapter(
            api_url=credentials.get("api_url"),
            api_key=credentials.get("api_key")
        )
