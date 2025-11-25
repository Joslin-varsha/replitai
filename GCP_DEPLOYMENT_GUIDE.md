# GCP Deployment Guide - WhatsApp AI Chatbot

## Overview
Deploy your FastAPI app to Google Cloud Platform using **Cloud Run** (serverless, cheapest) or **Compute Engine** (VM, more control).

**Recommendation**: Start with **Cloud Run** - it's serverless, auto-scaling, and perfect for your use case.

---

## Prerequisites
- ✅ GCP Account with $300 free credits (sign up at https://cloud.google.com/free)
- ✅ FastAPI app ready (you have this!)
- ✅ OPENAI_API_KEY ready
- ✅ Google Cloud CLI installed (optional, but recommended)

---

## Option 1: Deploy to Cloud Run (RECOMMENDED) 🚀

### Step 1: Create GCP Project
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Click **"Select a Project"** → **"NEW PROJECT"**
3. Name: `whatsapp-chatbot`
4. Click **"CREATE"**
5. Wait for project to be created (1-2 minutes)

### Step 2: Enable Required APIs
1. Go to **APIs & Services** → **Library**
2. Search and enable:
   - **Cloud Run API** (required)
   - **Cloud Build API** (required)
   - **Artifact Registry API** (required)

### Step 3: Create app.yaml (Config File)
In your project root, create `app.yaml`:

```yaml
runtime: python311

env: standard

entrypoint: gunicorn -w 1 -b 0.0.0.0:8080 --timeout 120 api:app

env_variables:
  OPENAI_API_KEY: "YOUR_OPENAI_KEY_HERE"
  PORT: "8080"
```

**Important**: Replace `YOUR_OPENAI_KEY_HERE` with your actual OpenAI API key.

### Step 4: Create requirements.txt
Make sure you have `requirements.txt` with all dependencies:

```bash
# Run locally to generate:
pip freeze > requirements.txt
```

Or manually create it with:
```
fastapi>=0.104.0
uvicorn[standard]>=0.24.0
openai>=1.0.0
langchain>=0.1.0
langchain-openai>=0.0.2
langchain-community>=0.0.10
chromadb>=0.4.0
pydantic>=2.0.0
python-dotenv>=1.0.0
requests>=2.31.0
beautifulsoup4>=4.12.0
lxml>=4.9.0
trafilatura>=1.6.0
gunicorn>=21.2.0
```

### Step 5: Create Dockerfile (if deploying via Cloud Build)
Create `Dockerfile` in project root:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Copy requirements
COPY requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy app
COPY . .

# Create data directory
RUN mkdir -p data/clients

# Expose port
EXPOSE 8080

# Run app
CMD exec gunicorn -w 1 -b 0.0.0.0:8080 --timeout 120 api:app
```

### Step 6: Deploy Using gcloud CLI (Easiest)

#### 6a. Install gcloud CLI
- **Windows**: Download from https://cloud.google.com/sdk/docs/install-gcloud-cli
- **Mac/Linux**: `curl https://sdk.cloud.google.com | bash`

#### 6b. Authenticate
```bash
gcloud auth login
gcloud config set project whatsapp-chatbot
```

#### 6c: Deploy to Cloud Run
```bash
gcloud run deploy whatsapp-chatbot \
  --source . \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars OPENAI_API_KEY=YOUR_OPENAI_KEY_HERE,PORTAL_API_URL=http://localhost/meta_commerce/getresult.php
```

**Note**: Replace `YOUR_OPENAI_KEY_HERE` with your actual key.

#### 6d: Get Your Live URL
After deployment (2-5 minutes), you'll see:
```
Service URL: https://whatsapp-chatbot-xxxxx.run.app
```

**This is your production URL!** 🎉

---

## Option 2: Deploy to Compute Engine (More Control)

### Step 1: Create VM Instance
1. Go to **Compute Engine** → **VM Instances**
2. Click **"CREATE INSTANCE"**
3. Settings:
   - **Name**: `whatsapp-chatbot-vm`
   - **Region**: `us-central1`
   - **Zone**: `us-central1-a`
   - **Machine type**: `e2-micro` (FREE tier eligible!)
   - **OS**: Ubuntu 22.04 LTS
   - **Storage**: 10 GB (default)
4. Click **"CREATE"**

### Step 2: Connect to VM
1. Click the instance name
2. Click **"SSH"** button (opens terminal in browser)

### Step 3: Install Dependencies
```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Python and pip
sudo apt install python3-pip git -y

# Clone your project (or upload files)
git clone YOUR_REPO_URL
cd mutichatgit

# Install Python dependencies
pip install -r requirements.txt
```

### Step 4: Setup Environment
```bash
# Create .env file
nano .env
```

Add:
```
OPENAI_API_KEY=YOUR_OPENAI_KEY_HERE
PORTAL_API_URL=http://localhost/meta_commerce/getresult.php
```

Save: `Ctrl+X`, then `Y`, then `Enter`

### Step 5: Run FastAPI App
```bash
# Option A: Direct run
python api.py

# Option B: Background with nohup (recommended for production)
nohup python -m uvicorn api:app --host 0.0.0.0 --port 8080 > app.log 2>&1 &
```

### Step 6: Setup Firewall
1. Go to **VPC Network** → **Firewall**
2. Click **"CREATE FIREWALL RULE"**
3. Settings:
   - **Name**: `allow-http`
   - **Direction**: Ingress
   - **Source IPs**: `0.0.0.0/0`
   - **Allowed protocols/ports**: `tcp:80,tcp:8080,tcp:443`
4. Click **"CREATE"**

### Step 7: Get VM IP
1. Go to **Compute Engine** → **VM Instances**
2. Copy the **External IP** address
3. Access your app at: `http://YOUR_EXTERNAL_IP:8080`

---

## Option 3: Deploy via Google Cloud Console (No CLI)

### Alternative: Use Cloud Run Web UI
1. Go to **Cloud Run**
2. Click **"CREATE SERVICE"**
3. Choose **"Deploy one revision from an image"**
4. In **"Container image URL"**, enter your Docker image (pre-built on Docker Hub)
5. Configure:
   - **Service name**: `whatsapp-chatbot`
   - **Region**: `us-central1`
   - **Authentication**: Allow unauthenticated invocations
6. Click **"DEPLOY"**

---

## Post-Deployment Setup

### Step 1: Configure WhatsApp Webhook
1. Get your **live URL** from Cloud Run:
   - `https://whatsapp-chatbot-xxxxx.run.app`
2. Go to **WhatsApp Business API settings**
3. Set webhook URL to:
   - `https://your-live-url/webhook`
4. Set webhook verify token (from `WHATSAPP_VERIFY_TOKEN` env var)

### Step 2: Test Your Live API
```bash
# Test endpoint
curl https://your-live-url/

# Send chat message
curl -X POST https://your-live-url/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "meta_store_1",
    "user_id": "+91-8903935641",
    "message": "Need Aesthetic T-Shirt"
  }'
```

### Step 3: Monitor Logs
**Cloud Run:**
```bash
gcloud run logs read whatsapp-chatbot --limit 100
```

**Compute Engine:**
```bash
# SSH into VM, then:
tail -f app.log
```

---

## Cost Tracking

### Cloud Run Free Tier
- **2M requests/month** (FREE)
- **400,000 GB-seconds** (FREE)
- Your chatbot will run FREE if under these limits!

### Compute Engine Free Tier
- **1 e2-micro instance** (always FREE)
- **5 GB storage** (FREE)
- **1 GB outbound** (FREE/month)

---

## Troubleshooting

### Cloud Run: Service unavailable
```bash
# Check logs
gcloud run logs read whatsapp-chatbot

# Redeploy
gcloud run deploy whatsapp-chatbot --source . --platform managed
```

### Compute Engine: App not responding
```bash
# SSH into VM
# Check if app is running
ps aux | grep python

# Check port
netstat -tlnp | grep 8080

# Restart app
nohup python -m uvicorn api:app --host 0.0.0.0 --port 8080 > app.log 2>&1 &
```

### File permissions errors
```bash
# Fix data directory
mkdir -p data/clients
chmod -R 755 data
```

---

## Summary: Which Option?

| Option | Cost | Setup Time | Best For |
|---|---|---|---|
| **Cloud Run** | FREE (first $2.5M requests) | 10 mins | 🏆 RECOMMENDED |
| **Compute Engine** | FREE (e2-micro) | 15 mins | Always-on, more control |
| **Replit Core** | $25/month | 5 mins | Quick, but expensive |

---

## Next Steps

1. ✅ Sign up for GCP free credits ($300)
2. ✅ Choose **Cloud Run** (recommended)
3. ✅ Create `app.yaml` (in project root)
4. ✅ Create `requirements.txt`
5. ✅ Install `gcloud` CLI
6. ✅ Deploy using command above
7. ✅ Get your live URL
8. ✅ Configure WhatsApp webhook

**Need help?** The Cloud Run deployment is fastest - takes ~5 minutes total! 🚀
