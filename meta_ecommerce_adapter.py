"""
Meta E-commerce Adapter
Adapter for Meta Commerce database searches
"""

import requests
import json
from typing import Dict, List, Optional, Any
from ecommerce_adapter import EcommerceAdapter


class MetaAdapter(EcommerceAdapter):
    """Meta Commerce database adapter."""
    
    def __init__(self, db_host: str = "localhost", db_port: int = 8001):
        """Initialize Meta adapter."""
        self.base_url = f"http://{db_host}:{db_port}/meta.php"
    
    def get_order(self, order_id: str) -> Optional[Dict]:
        """Get order from Meta (not implemented)."""
        # Meta doesn't handle orders - only product search
        return None
    
    def search_products(self, query: str, limit: int = 5) -> List[Dict]:
        """Search products in Meta database."""
        try:
            response = requests.get(
                self.base_url,
                params={"action": "search", "q": query, "limit": limit},
                timeout=10
            )
            if response.status_code == 200:
                result = response.json()
                if result.get("success"):
                    products = result.get("results", [])
                    return [self._normalize_product(p) for p in products]
            return []
        except Exception as e:
            print(f"Error searching Meta products: {e}")
            return []
    
    def get_product(self, product_id: str) -> Optional[Dict]:
        """Get product from Meta database with variants."""
        try:
            response = requests.get(
                self.base_url,
                params={"action": "product", "id": product_id},
                timeout=10
            )
            if response.status_code == 200:
                result = response.json()
                if result.get("success"):
                    product = result.get("product", {})
                    variants = result.get("variants", [])
                    return self._normalize_product_with_variants(product, variants)
            return None
        except Exception as e:
            print(f"Error getting Meta product: {e}")
            return None
    
    def track_shipment(self, order_id: str) -> Optional[Dict]:
        """Track shipment (not supported for Meta)."""
        return None
    
    def create_order(self, order_data: Dict) -> Dict:
        """Create order (not supported for Meta - use native platform)."""
        return {
            "success": False,
            "error": "Order creation not supported through Meta adapter. Use native platform."
        }
    
    def create_return(self, order_id: str, reason: str, items: List[str]) -> Dict:
        """Create return (not supported for Meta)."""
        return {
            "success": False,
            "error": "Return creation not supported through Meta adapter."
        }
    
    def _normalize_product(self, product: Dict) -> Dict:
        """Normalize Meta product to common format."""
        return {
            "id": str(product.get("id", "")),
            "meta_product_id": product.get("meta_product_id", ""),
            "title": product.get("name", "Unknown"),
            "description": product.get("description", ""),
            "price": float(product.get("price", 0)),
            "currency": product.get("currency", "USD"),
            "image_url": product.get("image_url", ""),
            "status": product.get("status", "active"),
            "source": "meta"
        }
    
    def _normalize_product_with_variants(self, product: Dict, variants: List[Dict]) -> Dict:
        """Normalize Meta product with variants."""
        normalized = self._normalize_product(product)
        
        # Add variants
        normalized["variants"] = [
            {
                "id": str(v.get("id", "")),
                "sku": v.get("variant_sku", ""),
                "name": v.get("variant_name", ""),
                "type": v.get("variant_type", ""),
                "value": v.get("variant_value", ""),
                "price": float(v.get("price", 0)),
                "quantity": int(v.get("quantity_in_stock", 0))
            }
            for v in variants
        ]
        normalized["variants_count"] = len(variants)
        
        return normalized
