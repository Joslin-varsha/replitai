# Shopify Order Tracking - Complete Fix Guide

## Issue
Credentials showing as `None` even after fixes

## Root Cause
Your local PC is running old code or has Python cache (`.pyc` files) from before the fixes

---

## Step 1: Stop Your Local Server
```powershell
# In your PowerShell where server is running
Ctrl+C
```

---

## Step 2: Delete Python Cache
This is CRITICAL - old `.pyc` files are causing issues:

```powershell
# From D:\replitprojects\mutichatgit directory

# PowerShell: Remove all __pycache__ folders
Get-ChildItem -Path . -Include __pycache__ -Recurse -Force | Remove-Item -Recurse -Force

# Also delete .pyc files
Get-ChildItem -Path . -Include "*.pyc" -Recurse -Force | Remove-Item -Force
```

---

## Step 3: Pull Latest Code
```bash
cd D:\replitprojects\mutichatgit
git pull origin main
```

---

## Step 4: Verify Files Were Updated
Check that you have the latest code:

```bash
# Should show new debugging lines added
grep -n "ORDER TRACKING\|Credentials keys" chat_controller.py

# Should show store_url extraction
grep -n "Extracting store name" ecommerce_adapter.py
```

---

## Step 5: Start Server with Debug Output
```bash
python api.py
```

---

## Step 6: Test Order Tracking
In another PowerShell window:

```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "shopify_store_1",
    "user_id": "+91-8903935641",
    "message": "track order 6653972840678"
  }'
```

---

## Step 7: Look for These Debug Messages

You should see in server output:
```
[ORDER TRACKING] Shopify platform detected
[ORDER TRACKING] Credentials keys: ['store_url', 'access_token']
[ORDER TRACKING] store_url: https://ujz3xw-fj.myshopify.com
[ORDER TRACKING] access_token: set

[ADAPTER] Shopify credentials received: ['store_url', 'access_token']
[ADAPTER] Extracting store name from store_url: https://ujz3xw-fj.myshopify.com
[ADAPTER] Extracted store_name: ujz3xw-fj
[ADAPTER] Shopify initialized: store_name=ujz3xw-fj, has_api_key=True

[SHOPIFY API] GET https://ujz3xw-fj.myshopify.com/admin/api/2024-01/orders/6653972840678.json
```

---

## If Still Getting None

If store_name is still None:
1. Check your data/clients.json file - make sure credentials are there
2. Verify the store_url format is exactly: `https://ujz3xw-fj.myshopify.com`
3. Make sure you deleted ALL `__pycache__` folders

---

## Expected Response

```json
{
  "success": true,
  "answer": "✅ Order #6653972840678 found!\n\nStatus: pending\nTotal: $489.00\n...",
  "sources": []
}
```

✅ No product sources!  
✅ Real-time Shopify order data!  
✅ Clean response!

