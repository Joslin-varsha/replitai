# Environment Variables Setup Guide

All configuration is managed through a single `.env` file on your PC. Same place where your `OPENAI_API_KEY` is stored.

---

## 📝 Setup on Your PC

### **Step 1: Create `.env` file**

In your project folder: `D:\replitprojects\jsonchat`

Create a file named: `.env`

---

### **Step 2: Add All Configuration**

Copy this into your `.env` file:

```
# OpenAI Configuration
OPENAI_API_KEY=sk-proj-your-key-here

# Google Gemini Configuration (Optional)
GEMINI_API_KEY=your-gemini-api-key-here

# WhatsApp Business API Configuration (Optional)
WHATSAPP_ACCESS_TOKEN=your-whatsapp-token-here
WHATSAPP_PHONE_NUMBER_ID=your-phone-id-here
WHATSAPP_VERIFY_TOKEN=your-verify-token-here

# Portal API Configuration (Required for Sync)
PORTAL_API_URL=http://localhost/meta_commerce/getresult.php
```

---

### **Step 3: Update with Your Values**

Replace placeholders with your actual keys:

```
OPENAI_API_KEY=sk-proj-kjh-jhkjhkjh-jhkjhkjhkjhkjh-jhkjhk
GEMINI_API_KEY=AIzaSyD_your_gemini_key_here
WHATSAPP_ACCESS_TOKEN=EAACl3h_your_token_here
WHATSAPP_PHONE_NUMBER_ID=123456789012345
WHATSAPP_VERIFY_TOKEN=whatsapp_verify_token_12345
PORTAL_API_URL=http://localhost/meta_commerce/getresult.php
```

---

### **Step 4: Save and Run**

```bash
cd D:\replitprojects\jsonchat
python api.py
```

---

## ✅ How It Works

| File | Purpose |
|------|---------|
| `.env` | ✅ Local configuration file on your PC |
| `api.py` | ✅ Automatically reads from `.env` |
| `load_dotenv()` | ✅ Loads all variables at startup |

---

## 📋 Configuration Reference

| Variable | Purpose | Example |
|----------|---------|---------|
| **OPENAI_API_KEY** | OpenAI API access | `sk-proj-...` |
| **GEMINI_API_KEY** | Google Gemini API (optional) | `AIzaSyD_...` |
| **WHATSAPP_ACCESS_TOKEN** | WhatsApp Business API (optional) | Token from Meta |
| **WHATSAPP_PHONE_NUMBER_ID** | Your WhatsApp phone ID (optional) | 123456789012345 |
| **WHATSAPP_VERIFY_TOKEN** | Webhook verification (optional) | Any string |
| **PORTAL_API_URL** | Your product API endpoint | `http://localhost/...` |

---

## 🔄 For Sync Integration

When you need to sync products:

```
PORTAL_API_URL=http://localhost/meta_commerce/getresult.php
```

This is what we call when you run:
```bash
curl -X POST http://localhost:5000/api/sync?client_id=meta_store_1
```

---

## ✨ That's It!

All your configuration is in `.env`. No need for separate config files:
- ✅ Simple
- ✅ Secure
- ✅ Single place to manage everything

Just update `.env` and restart `python api.py`! 🚀

---

## 📚 .env Format Rules

- `KEY=VALUE` (no spaces around `=`)
- One per line
- Passwords/keys: no quotes needed
- Comments: start with `#`

Example:
```
# This is a comment
OPENAI_API_KEY=sk-proj-xxxxx
PORTAL_API_URL=http://localhost/api
```

---

## 🆘 Troubleshooting

**Error: "PORTAL_API_URL not configured"**
- Check: `.env` file exists in `D:\replitprojects\jsonchat`
- Check: Line has `PORTAL_API_URL=...` (no spaces)
- Restart: `python api.py`

**Variables not loading:**
- Delete any `__pycache__` folders
- Restart Python: `python api.py`

---

**Ready to go!** 🎉
