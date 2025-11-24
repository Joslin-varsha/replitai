# Portal API URL - Configuration Guide

Your Portal API URL is set to:
```
http://localhost/meta_commerce/getresult.php
```

---

## 🔄 Where You Can Change This URL

You have **3 ways** to change your Portal API URL dynamically:

---

## **Option 1: Replit Secrets Tab (EASIEST)** ⭐

### Steps:
1. Go to **Replit** → Your Project
2. Click **Secrets** (left sidebar) 🔑
3. Click **"Create new secret"**
4. **Key:** `PORTAL_API_URL`
5. **Value:** `http://your-new-url.com/api`
6. Click **Add Secret**
7. Restart your server

### Example:
```
Key: PORTAL_API_URL
Value: http://localhost/meta_commerce/getresult.php
```

---

## **Option 2: Environment Variable (Command Line)**

### On Your Local PC (Windows):

**Temporary (current session only):**
```bash
# In Command Prompt
set PORTAL_API_URL=http://localhost/meta_commerce/getresult.php
python api.py
```

**Permanent (always use):**
1. Search: **"Environment Variables"** in Windows
2. Click **"Edit the system environment variables"**
3. Click **"Environment Variables"** button
4. Click **"New"** under User variables
5. **Variable name:** `PORTAL_API_URL`
6. **Variable value:** `http://localhost/meta_commerce/getresult.php`
7. Click **OK**
8. Restart Command Prompt and Python

---

## **Option 3: In Python Code** (If needed)

If you need to change it programmatically:

```python
import os

# Change URL
os.environ["PORTAL_API_URL"] = "http://new-url.com/api"

# Restart server to apply
```

---

## 📝 Current Configuration

Your URL is currently set to:
```
http://localhost/meta_commerce/getresult.php
```

When you call:
```bash
curl -X POST "http://localhost:5000/api/sync?client_id=meta_store_1"
```

We will automatically call:
```
GET http://localhost/meta_commerce/getresult.php?client_id=meta_store_1
```

---

## 🔄 How to Change It

### Change to New URL?

**Pick a method above** (Replit Secrets is easiest):

1. Open **Replit Secrets**
2. Change the value
3. Restart server
4. Done! ✅

---

## ✅ Quick Checklist

- [x] Portal URL configured: `http://localhost/meta_commerce/getresult.php`
- [ ] Need to change URL? Use Replit Secrets
- [ ] URL changed? Restart the server
- [ ] Test sync: `curl -X POST http://localhost:5000/api/sync?client_id=meta_store_1`

---

## 🧪 Test Your Configuration

```bash
# Call sync endpoint
curl -X POST "http://localhost:5000/api/sync?client_id=meta_store_1"

# Expected response if products received:
{
  "success": true,
  "client_id": "meta_store_1",
  "products_received": 145,
  "message": "Received 145 products. Training started in background."
}
```

---

## 🚨 If It's Still Not Working

Check:
1. ✅ Is your portal API running? (`http://localhost/meta_commerce/getresult.php`)
2. ✅ Does it accept `?client_id=meta_store_1` parameter?
3. ✅ Does it return products in our format?
4. ✅ Did you restart the server after changing URL?

---

## 💡 Summary

| Item | Details |
|------|---------|
| **Current URL** | `http://localhost/meta_commerce/getresult.php` |
| **Easiest way to change** | Replit Secrets tab |
| **Restart required?** | Yes, after changing |
| **Test command** | `curl -X POST http://localhost:5000/api/sync?client_id=meta_store_1` |

**Your sync integration is ready!** 🚀
