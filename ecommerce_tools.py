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
    
    def create_order(
        self,
        customer_name: str,
        customer_email: str,
        customer_phone: str,
        shipping_address: str,
        shipping_city: str,
        shipping_zip: str,
        shipping_country: str,
        product_id: str,
        quantity: int = 1
    ) -> Dict[str, Any]:
        """
        Create a new order.
        
        Args:
            customer_name: Customer's full name
            customer_email: Customer's email address
            customer_phone: Customer's phone number
            shipping_address: Street address
            shipping_city: City
            shipping_zip: ZIP/Postal code
            shipping_country: Country
            product_id: Product ID to order
            quantity: Quantity to order (default 1)
        
        Returns:
            Dictionary with order creation result and order details
        """
        print(f"\n{'='*70}")
        print(f"[TOOL CALL] create_order")
        print(f"  Customer: {customer_name} ({customer_email})")
        print(f"  Product: {product_id} x{quantity}")
        print(f"  Shipping: {shipping_address}, {shipping_city}, {shipping_zip}, {shipping_country}")
        print(f"{'='*70}")
        
        if not self.adapter:
            print("[TOOL ERROR] E-commerce adapter not configured")
            return {
                "success": False,
                "error": "E-commerce integration not configured for this client"
            }
        
        try:
            order_data = {
                "customer": {
                    "name": customer_name,
                    "email": customer_email,
                    "phone": customer_phone
                },
                "shipping_address": {
                    "address": shipping_address,
                    "city": shipping_city,
                    "zip": shipping_zip,
                    "country": shipping_country
                },
                "items": [
                    {
                        "product_id": product_id,
                        "quantity": quantity
                    }
                ]
            }
            
            print(f"[TOOL] Calling adapter.create_order()")
            result = self.adapter.create_order(order_data)
            
            print(f"[TOOL] Adapter returned: {result}")
            print(f"{'='*70}\n")
            
            if result and result.get("success"):
                return {
                    "success": True,
                    "order_id": result.get("order_id"),
                    "order_number": result.get("order_number"),
                    "total": result.get("total"),
                    "message": "Order created successfully"
                }
            else:
                return {
                    "success": False,
                    "error": result.get("error", "Failed to create order")
                }
        except Exception as e:
            print(f"[TOOL EXCEPTION] {str(e)}")
            import traceback
            traceback.print_exc()
            return {
                "success": False,
                "error": f"Error creating order: {str(e)}"
            }
    
    def create_multi_item_order(
        self,
        customer_name: str,
        customer_email: str,
        customer_phone: str,
        shipping_address: str,
        shipping_city: str,
        shipping_zip: str,
        shipping_country: str,
        items: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Create an order with multiple line items.
        
        Args:
            customer_name: Customer's full name
            customer_email: Customer's email address
            customer_phone: Customer's phone number
            shipping_address: Street address
            shipping_city: City
            shipping_zip: ZIP/Postal code
            shipping_country: Country
            items: List of items with product_id, quantity, variant (optional)
        
        Returns:
            Dictionary with order creation result and order details
        """
        print(f"\n{'='*70}")
        print(f"[TOOL CALL] create_multi_item_order")
        print(f"  Customer: {customer_name} ({customer_email})")
        print(f"  Items: {len(items)} products")
        for idx, item in enumerate(items, 1):
            print(f"    {idx}. Product {item.get('product_id')} x{item.get('quantity', 1)}")
            if item.get('variant'):
                print(f"       Variant: {item['variant']}")
        print(f"  Shipping: {shipping_address}, {shipping_city}, {shipping_zip}, {shipping_country}")
        print(f"{'='*70}")
        
        # Validate items array
        if not items or len(items) == 0:
            print("[TOOL ERROR] No items provided")
            return {
                "success": False,
                "error": "No items provided for order"
            }
        
        # Validate each item has required fields
        for idx, item in enumerate(items):
            if not item.get("product_id"):
                print(f"[TOOL ERROR] Item {idx + 1} missing product_id")
                return {
                    "success": False,
                    "error": f"Item {idx + 1} is missing required field: product_id"
                }
            if "quantity" in item and (not isinstance(item["quantity"], int) or item["quantity"] < 1):
                print(f"[TOOL ERROR] Item {idx + 1} has invalid quantity")
                return {
                    "success": False,
                    "error": f"Item {idx + 1} has invalid quantity (must be positive integer)"
                }
            # Set default quantity if not provided
            if "quantity" not in item:
                item["quantity"] = 1
        
        if not self.adapter:
            print("[TOOL ERROR] E-commerce adapter not configured")
            return {
                "success": False,
                "error": "E-commerce integration not configured for this client"
            }
        
        try:
            order_data = {
                "customer": {
                    "name": customer_name,
                    "email": customer_email,
                    "phone": customer_phone
                },
                "shipping_address": {
                    "address": shipping_address,
                    "city": shipping_city,
                    "zip": shipping_zip,
                    "country": shipping_country
                },
                "items": items
            }
            
            print(f"[TOOL] Calling adapter.create_order() with {len(items)} items")
            result = self.adapter.create_order(order_data)
            
            print(f"[TOOL] Adapter returned: {result}")
            print(f"{'='*70}\n")
            
            if result and result.get("success"):
                return {
                    "success": True,
                    "order_id": result.get("order_id"),
                    "order_number": result.get("order_number"),
                    "total": result.get("total"),
                    "message": f"Order created successfully with {len(items)} items"
                }
            else:
                return {
                    "success": False,
                    "error": result.get("error", "Failed to create order")
                }
        except Exception as e:
            print(f"[TOOL EXCEPTION] {str(e)}")
            import traceback
            traceback.print_exc()
            return {
                "success": False,
                "error": f"Error creating order: {str(e)}"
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
                    "name": "create_order",
                    "description": "Create a new order with customer and shipping details",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "customer_name": {
                                "type": "string",
                                "description": "Customer's full name"
                            },
                            "customer_email": {
                                "type": "string",
                                "description": "Customer's email address"
                            },
                            "customer_phone": {
                                "type": "string",
                                "description": "Customer's phone number"
                            },
                            "shipping_address": {
                                "type": "string",
                                "description": "Street address for shipping"
                            },
                            "shipping_city": {
                                "type": "string",
                                "description": "City for shipping"
                            },
                            "shipping_zip": {
                                "type": "string",
                                "description": "ZIP or postal code"
                            },
                            "shipping_country": {
                                "type": "string",
                                "description": "Country for shipping"
                            },
                            "product_id": {
                                "type": "string",
                                "description": "Product ID to order"
                            },
                            "quantity": {
                                "type": "integer",
                                "description": "Quantity to order (default 1)",
                                "default": 1
                            }
                        },
                        "required": ["customer_name", "customer_email", "customer_phone", "shipping_address", "shipping_city", "shipping_zip", "shipping_country", "product_id"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "create_multi_item_order",
                    "description": "Create an order with multiple products (line items) in a single order",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "customer_name": {
                                "type": "string",
                                "description": "Customer's full name"
                            },
                            "customer_email": {
                                "type": "string",
                                "description": "Customer's email address"
                            },
                            "customer_phone": {
                                "type": "string",
                                "description": "Customer's phone number"
                            },
                            "shipping_address": {
                                "type": "string",
                                "description": "Street address for shipping"
                            },
                            "shipping_city": {
                                "type": "string",
                                "description": "City for shipping"
                            },
                            "shipping_zip": {
                                "type": "string",
                                "description": "ZIP or postal code"
                            },
                            "shipping_country": {
                                "type": "string",
                                "description": "Country for shipping"
                            },
                            "items": {
                                "type": "array",
                                "description": "List of items to order",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "product_id": {
                                            "type": "string",
                                            "description": "Product ID"
                                        },
                                        "quantity": {
                                            "type": "integer",
                                            "description": "Quantity to order",
                                            "default": 1
                                        },
                                        "variant": {
                                            "type": "string",
                                            "description": "Product variant (e.g., size, color)"
                                        }
                                    },
                                    "required": ["product_id"]
                                }
                            }
                        },
                        "required": ["customer_name", "customer_email", "customer_phone", "shipping_address", "shipping_city", "shipping_zip", "shipping_country", "items"]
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
        elif tool_name == "create_order":
            return self.create_order(**arguments)
        elif tool_name == "create_multi_item_order":
            return self.create_multi_item_order(**arguments)
        elif tool_name == "create_return":
            return self.create_return(**arguments)
        else:
            return {
                "success": False,
                "error": f"Unknown tool: {tool_name}"
            }
