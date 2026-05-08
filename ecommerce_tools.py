"""
E-commerce Tools
Functions for product search, order management, and related operations
"""

from typing import Dict, List, Optional, Any
from ecommerce_adapter import ShopifyAdapter, WooCommerceAdapter
from meta_ecommerce_adapter import MetaAdapter



class EcommerceTools:
    """E-commerce operations wrapper."""
    
    def __init__(self, client_id: str = None):
        """Initialize e-commerce tools."""
        self.adapters = {}
        self.client_id = client_id
    
    def get_available_tools(self) -> List[Dict]:
        """Get tool definitions for function calling."""
        return [
            {
                "type": "function",
                "function": {
                    "name": "search_products",
                    "description": "Search for products by name, category, or attributes like color and style.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {"type": "string", "description": "The search query (e.g., 'blue polo shirt')"},
                            "limit": {"type": "integer", "description": "Number of products to return (default 5)"}
                        },
                        "required": ["query"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "check_availability",
                    "description": "Check if a specific product or variant is in stock.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "product_id": {"type": "string", "description": "The product or variant ID to check"}
                        },
                        "required": ["product_id"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_order_status",
                    "description": "Get the status and tracking information for an order.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "order_id": {"type": "string", "description": "The order ID to track"}
                        },
                        "required": ["order_id"]
                    }
                }
            }
        ]
    
    def create_adapter(self, platform_type: str, config: Dict) -> Optional[Any]:
        """Create platform adapter from config."""
        try:
            if platform_type == "shopify":
                # Support both naming conventions (store_url/access_token vs store_name/api_key)
                store_url = config.get("store_url", config.get("store_name", ""))
                
                # Robustly extract handle (matches api.py logic)
                import re
                store_name = re.sub(r'^https?://', '', store_url.strip(), flags=re.IGNORECASE)
                store_name = re.sub(r'\.myshopify\.com.*$', '', store_name, flags=re.IGNORECASE).strip('/')
                
                api_key = config.get("access_token", config.get("api_key", ""))
                api_secret = config.get("api_secret", "")
                
                return ShopifyAdapter(
                    store_name=store_name,
                    api_key=api_key,
                    api_secret=api_secret
                )
            elif platform_type == "woocommerce":
                return WooCommerceAdapter(
                    api_url=config.get("site_url") or config.get("api_url"),
                    consumer_key=config.get("consumer_key"),
                    consumer_secret=config.get("consumer_secret")
                )
            elif platform_type == "meta":
                return MetaAdapter(
                    db_host=config.get("db_host", "localhost"),
                    db_port=config.get("db_port", 8001)
                )
        except Exception as e:
            print(f"Error creating adapter: {e}")
        return None
    
    def search_products(self, adapter: Any, query: str, limit: int = 5) -> List[Dict]:
        """Search products using adapter."""
        try:
            return adapter.search_products(query, limit)
        except:
            return []
    
    def get_order(self, adapter: Any, order_id: str) -> Optional[Dict]:
        """Get order details."""
        try:
            return adapter.get_order(order_id)
        except:
            return None
    
    def create_order(self, adapter: Any, order_data: Dict) -> Dict:
        """Create order."""
        try:
            return adapter.create_order(order_data)
        except Exception as e:
            return {"success": False, "error": str(e)}

    def check_availability(self, adapter: Any, product_id: str) -> Dict[str, Any]:
        """Check if a specific product is in stock."""
        try:
            if adapter is None:
                return {"success": False, "message": "Adapter not initialized."}
            
            product = adapter.get_product(product_id)
            if not product:
                return {"success": False, "message": "Product details not found."}
            
            in_stock = product.get("in_stock", False)
            stock_qty = product.get("stock_quantity")
            
            return {
                "success": True,
                "in_stock": in_stock,
                "stock_quantity": stock_qty if stock_qty is not None else "N/A",
                "title": product.get("title", "Product"),
                "variant": product.get("variant", ""),
                "variants_summary": product.get("variants_summary", "")
            }
        except Exception as e:
            return {"success": False, "message": str(e)}
