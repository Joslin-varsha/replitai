# Comparison: Shopify vs WooCommerce vs Meta vs Custom

Quick comparison to help you choose your platform.

---

## 📊 Platform Comparison Table

| Feature | Shopify | WooCommerce | Meta | Custom (Excel) |
|---------|---------|------------|------|-----------------|
| **Data Source** | Shopify API | WooCommerce REST API | Meta Catalog API | Excel file |
| **Setup Difficulty** | ⭐ Easy | ⭐⭐ Medium | ⭐⭐ Medium | ⭐ Easy |
| **Credentials Needed** | Access token | Consumer key + secret | Catalog ID + token | None |
| **Auto-sync** | ✅ Real-time | ✅ Real-time | ✅ Real-time | ❌ Manual |
| **Product Images** | ✅ Yes | ✅ Yes | ✅ Yes | ✅ Yes |
| **Product URLs** | ✅ Yes | ✅ Yes | ✅ Yes | ✅ Yes |
| **Order Tracking** | ✅ Via API | ✅ Via API | ✅ Database | ✅ Database |
| **Variants Support** | ✅ Yes | ✅ Yes | ✅ Yes | ✅ Yes |

---

## 🛍️ Shopify

**Best for:** Shopify store owners

### Setup
```bash
python manage_clients.py add-with-creds \
  shopify_store_1 "My Shop" "https://myshop.myshopify.com" "+1-555-0100" \
  shopify openai \
  '{"store_url":"https://myshop.myshopify.com","access_token":"shppa_..."}'
```

### Train
```bash
python training/train_from_shopify.py shopify_store_1
```

### Credentials
- **store_url**: Your Shopify store URL (https://xxx.myshopify.com)
- **access_token**: Generate from Shopify Admin → Apps → Develop apps

### Order Tracking
✅ Real-time via Shopify API

### Pros
- Fast setup
- Real-time order tracking
- Excellent API documentation
- Automatic product sync

---

## 🏪 WooCommerce

**Best for:** Self-hosted WordPress stores

### Setup
```bash
python manage_clients.py add-with-creds \
  woo_store_1 "My WooStore" "https://mystore.com" "+1-555-0100" \
  woocommerce openai \
  '{"site_url":"https://mystore.com","consumer_key":"ck_...","consumer_secret":"cs_..."}'
```

### Train
```bash
python training/train_from_woocommerce.py woo_store_1
```

### Credentials
- **site_url**: Your WordPress store URL
- **consumer_key**: Generate from WooCommerce → REST API clients
- **consumer_secret**: Generate from WooCommerce → REST API clients

### Order Tracking
✅ Real-time via WooCommerce API

### Pros
- Self-hosted (full control)
- Highly customizable
- No monthly fees
- Real-time order tracking

### Cons
- More technical setup
- You manage hosting/updates

---

## 📱 Meta

**Best for:** Facebook/Instagram shops

### Setup
```bash
python manage_clients.py add-with-creds \
  meta_store_1 "My Meta Shop" "https://facebook.com/myshop" "+1-555-0100" \
  meta openai \
  '{"access_token":"EAAB5ZBvl...","catalog_id":"123456789..."}'
```

### Train
```bash
python training/train_from_meta.py meta_store_1 http://localhost:5000
```

### Credentials
- **access_token**: Generate from Meta Business Manager
- **catalog_id**: Found in Meta Catalog Manager

### Order Tracking
⚠️ Database only (not real-time via API)

### Pros
- Facebook/Instagram integration
- Large social audience
- Easy product syncing
- Multi-currency support

### Cons
- No real-time order API
- Meta account required
- API changes frequently

---

## 📄 Custom (Excel)

**Best for:** Small businesses, testing, manual catalogs

### Setup
```bash
python manage_clients.py add custom_store_1 "My Store" "https://mystore.com" "+1-555-0100" custom openai
# Then place products.xlsx in data/clients/custom_store_1/
```

### Train
```bash
python training/train_from_excel.py custom_store_1
```

### Credentials
None needed! Just upload an Excel file.

### Order Tracking
⚠️ Database only (not real-time)

### Pros
- No platform needed
- Easy for testing
- Full control of data
- Simple setup

### Cons
- Manual product updates
- No real-time sync
- Limited scalability

---

## 🤔 Quick Decision Guide

| Your Situation | Best Choice |
|-----------------|-------------|
| I use Shopify | **Shopify** |
| I use WordPress + WooCommerce | **WooCommerce** |
| I sell on Facebook/Instagram | **Meta** |
| I want to test the system | **Custom (Excel)** |
| Small business, no platform | **Custom (Excel)** |
| I need real-time order tracking | **Shopify** or **WooCommerce** |
| I want maximum automation | **Shopify** |

---

## 🎯 Setup by Platform

### Shopify Setup (2 minutes)
```bash
# 1. Get access token from Shopify Admin
# 2. Create client
python manage_clients.py add-with-creds shopify_store_1 "My Shop" "https://myshop.myshopify.com" "+1-555-0100" shopify openai '{"store_url":"https://myshop.myshopify.com","access_token":"shppa_..."}'

# 3. Train
python training/train_from_shopify.py shopify_store_1

# 4. Add company info (optional)
# Create: data/clients/shopify_store_1/company_info.txt
python training/train_company_info.py shopify_store_1

# 5. Test
curl -X POST http://localhost:5000/chat -d '{"client_id":"shopify_store_1","user_id":"+1-555-0123","message":"Do you have red dresses?"}'
```

### WooCommerce Setup (5 minutes)
```bash
# 1. Generate API keys from WooCommerce admin
# 2. Create client
python manage_clients.py add-with-creds woo_store_1 "My Store" "https://mystore.com" "+1-555-0100" woocommerce openai '{"site_url":"https://mystore.com","consumer_key":"ck_...","consumer_secret":"cs_..."}'

# 3. Train
python training/train_from_woocommerce.py woo_store_1

# 4. Add company info (optional)
python training/train_company_info.py woo_store_1

# 5. Test
curl -X POST http://localhost:5000/chat -d '{"client_id":"woo_store_1","user_id":"+1-555-0123","message":"Do you have red dresses?"}'
```

### Meta Setup (5 minutes)
```bash
# 1. Get Catalog ID and access token from Meta Business Manager
# 2. Create client
python manage_clients.py add-with-creds meta_store_1 "My Meta Shop" "https://facebook.com/myshop" "+1-555-0100" meta openai '{"access_token":"EAAB5ZBvl...","catalog_id":"123456789..."}'

# 3. Train
python training/train_from_meta.py meta_store_1 http://localhost:5000

# 4. Add company info (optional)
python training/train_company_info.py meta_store_1

# 5. Test
curl -X POST http://localhost:5000/chat -d '{"client_id":"meta_store_1","user_id":"+1-555-0123","message":"Do you have running shoes?"}'
```

### Custom Setup (2 minutes)
```bash
# 1. Create client (no credentials needed)
python manage_clients.py add custom_store_1 "My Store" "https://mystore.com" "+1-555-0100" custom openai

# 2. Place products.xlsx in data/clients/custom_store_1/

# 3. Train
python training/train_from_excel.py custom_store_1

# 4. Add company info (optional)
python training/train_company_info.py custom_store_1

# 5. Test
curl -X POST http://localhost:5000/chat -d '{"client_id":"custom_store_1","user_id":"+1-555-0123","message":"Do you have T-shirts?"}'
```

---

## ✅ All Platforms Support

✅ Product search from trained data  
✅ Company info & FAQs  
✅ Order creation  
✅ Conversation memory  
✅ Per-client isolation  
✅ Multiple AI models (OpenAI, Gemini)  

---

**Ready to choose? Pick your platform and follow the setup above!** 🚀
