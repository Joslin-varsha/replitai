"""
E-commerce Function Tools
Tools that AI can call to interact with e-commerce platforms
"""

from typing import Dict, List, Optional, Any
from client_config import ClientConfig
from ecommerce_adapter import get_adapter
import json


class EcommerceTools:
    """Tools for e-commerce operations that AI can call."""
    
    def __init__(self, client_id: str):
        """Initialize tools for a specific client."""
        self.client_id = client_id
        self.config_manager = ClientConfig()
        self.adapter = None
        self._init_adapter()
    
    def _init_adapter(self):
        """Initialize the e-commerce adapter."""
        try:
            config = self.config_manager.get_config(self.client_id)
            platform_type = config.get("platform_type", "general")
            credentials = config.get("ecommerce_config", {})
            
            if credentials.get("api_url") or credentials.get("store_name"):
                self.adapter = get_adapter(platform_type, credentials)
        except Exception as e:
            print(f"Error initializing adapter: {e}")
            self.adapter = None
    
    def get_order_status(self, order_id: str) -> Dict[str, Any]:
        """
        Get order status and details.
        
        Args:
            order_id: The order ID or number to look up
        
        Returns:
            Dictionary with order details including status, items, and total
        """
        print(f"\n{'='*70}")
        print(f"[TOOL CALL] get_order_status(order_id={order_id})")
        print(f"{'='*70}")
        
        if not self.adapter:
            print("[TOOL ERROR] E-commerce adapter not configured")
            return {
                "success": False,
                "error": "E-commerce integration not configured for this client"
            }
        
        try:
            print(f"[TOOL] Calling adapter.get_order() with order_id={order_id}")
            order = self.adapter.get_order(order_id)
            
            print(f"[TOOL] Adapter returned: {order}")
            print(f"{'='*70}\n")
            
            if order:
                return {
                    "success": True,
                    "order_id": order.get("id"),
                    "order_number": order.get("order_number"),
                    "status": order.get("status"),
                    "total": order.get("total"),
                    "currency": order.get("currency"),
                    "created_at": order.get("created_at"),
                    "items": order.get("items", [])
                }
            else:
                return {
                    "success": False,
                    "error": f"Order {order_id} not found"
                }
        except Exception as e:
            print(f"[TOOL EXCEPTION] {str(e)}")
            import traceback
            traceback.print_exc()
            return {
                "success": False,
                "error": f"Error retrieving order: {str(e)}"
            }
    
    def track_shipment(self, order_id: str) -> Dict[str, Any]:
        """
        Track shipment for an order.
        
        Args:
            order_id: The order ID to track
        
        Returns:
            Dictionary with tracking information
        """
        if not self.adapter:
            return {
                "success": False,
                "error": "E-commerce integration not configured"
            }
        
        try:
            tracking = self.adapter.track_shipment(order_id)
            if tracking:
                return {
                    "success": True,
                    "status": tracking.get("status"),
                    "tracking_number": tracking.get("tracking_number"),
                    "tracking_url": tracking.get("tracking_url")
                }
            else:
                return {
                    "success": False,
                    "error": "Tracking information not available"
                }
        except Exception as e:
            return {
                "success": False,
                "error": f"Error tracking shipment: {str(e)}"
            }
    
    def search_products(self, query: str, limit: int = 5) -> Dict[str, Any]:
        """
        Search for products.
        
        Args:
            query: Search query string
            limit: Maximum number of results (default 5)
        
        Returns:
            Dictionary with list of matching products
        """
        if not self.adapter:
            return {
                "success": False,
                "error": "E-commerce integration not configured"
            }
        
        try:
            products = self.adapter.search_products(query, limit)
            return {
                "success": True,
                "count": len(products),
                "products": products
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Error searching products: {str(e)}"
            }
    
    def get_product_details(self, product_id: str) -> Dict[str, Any]:
        """
        Get detailed information about a product.
        
        Args:
            product_id: The product ID
        
        Returns:
            Dictionary with product details
        """
        if not self.adapter:
            return {
                "success": False,
                "error": "E-commerce integration not configured"
            }
        
        try:
            product = self.adapter.get_product(product_id)
            if product:
                return {
                    "success": True,
                    **product
                }
            else:
                return {
                    "success": False,
                    "error": f"Product {product_id} not found"
                }
        except Exception as e:
            return {
                "success": False,
                "error": f"Error retrieving product: {str(e)}"
            }
    
    def create_return(self, order_id: str, reason: str, items: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Initiate a return for an order.
        
        Args:
            order_id: The order ID
            reason: Reason for return
            items: List of item IDs to return (optional, returns all if not specified)
        
        Returns:
            Dictionary with return request details
        """
        if not self.adapter:
            return {
                "success": False,
                "error": "E-commerce integration not configured"
            }
        
        try:
            result = self.adapter.create_return(order_id, reason, items or [])
            return result
        except Exception as e:
            return {
                "success": False,
                "error": f"Error creating return: {str(e)}"
            }
    
    def get_available_tools(self) -> List[Dict[str, Any]]:
        """
        Get list of available tools with their schemas for LLM function calling.
        
        Returns:
            List of tool definitions in OpenAI function calling format
        """
        tools = [
            {
                "type": "function",
                "function": {
                    "name": "get_order_status",
                    "description": "Get order status and details including items, total, and shipping information",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "order_id": {
                                "type": "string",
                                "description": "The order ID or order number to look up"
                            }
                        },
                        "required": ["order_id"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "track_shipment",
                    "description": "Track shipment status for an order",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "order_id": {
                                "type": "string",
                                "description": "The order ID to track"
                            }
                        },
                        "required": ["order_id"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "search_products",
                    "description": "Search for products by name, description, or category",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "Search query for products"
                            },
                            "limit": {
                                "type": "integer",
                                "description": "Maximum number of results (default 5)",
                                "default": 5
                            }
                        },
                        "required": ["query"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_product_details",
                    "description": "Get detailed information about a specific product",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "product_id": {
                                "type": "string",
                                "description": "The product ID"
                            }
                        },
                        "required": ["product_id"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "create_return",
                    "description": "Initiate a return request for an order",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "order_id": {
                                "type": "string",
                                "description": "The order ID to return"
                            },
                            "reason": {
                                "type": "string",
                                "description": "Reason for the return"
                            },
                            "items": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "List of item IDs to return (optional)"
                            }
                        },
                        "required": ["order_id", "reason"]
                    }
                }
            }
        ]
        
        return tools
    
    def execute_tool(self, tool_name: str, arguments: Dict) -> Dict[str, Any]:
        """
        Execute a tool by name with given arguments.
        
        Args:
            tool_name: Name of the tool to execute
            arguments: Dictionary of arguments
        
        Returns:
            Result from the tool execution
        """
        if tool_name == "get_order_status":
            return self.get_order_status(**arguments)
        elif tool_name == "track_shipment":
            return self.track_shipment(**arguments)
        elif tool_name == "search_products":
            return self.search_products(**arguments)
        elif tool_name == "get_product_details":
            return self.get_product_details(**arguments)
        elif tool_name == "create_return":
            return self.create_return(**arguments)
        else:
            return {
                "success": False,
                "error": f"Unknown tool: {tool_name}"
            }
