import requests
import json
import time

url = "http://127.0.0.1:8000/chat"
headers = {
    "Content-Type": "application/json",
    "X-Client-ID": "meta_store_1",
    "X-Platform": "meta"
}
payload = {
    "user_id": "customer_456",
    "message": "products"
}

try:
    print(f"Testing local /chat API endpoint...")
    response = requests.post(url, headers=headers, json=payload, timeout=30)
    print(f"Status Code: {response.status_code}")
    
    try:
        data = response.json()
        print(json.dumps(data, indent=2))
    except json.JSONDecodeError:
        print(f"Response was not JSON. Raw body:")
        print(response.text)

except Exception as e:
    print(f"Error querying local API: {e}")
