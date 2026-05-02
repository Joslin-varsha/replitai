import requests
import json

def check_order_url():
    store_url = "https://ujz3xw-fj.myshopify.com"
    access_token = "your_shopify_token_here"
    order_id = "6941707534566"
    
    headers = {
        "X-Shopify-Access-Token": access_token,
        "Content-Type": "application/json"
    }
    
    url = f"{store_url}/admin/api/2024-01/orders/{order_id}.json"
    print(f"Fetching raw order: {url}")
    
    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        order = response.json().get("order", {})
        print(f"Keys in order response: {list(order.keys())}")
        print(f"order_status_url: {order.get('order_status_url')}")
        print(f"checkout_url: {order.get('checkout_url')}")
        print(f"status: {order.get('financial_status')}")
    else:
        print(f"Error: {response.status_code} - {response.text}")

if __name__ == "__main__":
    check_order_url()
