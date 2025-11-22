"""
E-commerce Tools
Functions for product search, order management, and related operations
"""

from typing import Dict, List, Optional, Any
from ecommerce_adapter import ShopifyAdapter, WooCommerceAdapter
from meta_ecommerce_adapter import MetaAdapter


class EcommerceTools:
    """E-commerce operations wrapper."""
    
    def __init__(self):
        """Initialize e-commerce tools."""
        self.adapters = {}
    
    def create_adapter(self, platform_type: str, config: Dict) -> Optional[Any]:
        """Create platform adapter from config."""
        try:
            if platform_type == "shopify":
                return ShopifyAdapter(
                    store_name=config.get("store_name"),
                    api_key=config.get("api_key"),
                    api_secret=config.get("api_secret", "")
                )
            elif platform_type == "woocommerce":
                return WooCommerceAdapter(
                    api_url=config.get("api_url"),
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
