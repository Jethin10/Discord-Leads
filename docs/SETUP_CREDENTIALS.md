# DC-Intel Credential Setup Guide

This guide walks you through setting up all required credentials for DC-Intel.

---

## 1️⃣ Gemini API Key (Required)

1. Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Click **"Create API Key"**
3. Copy the key
4. Add to `.env`:
   ```
   GEMINI_API_KEY=your_key_here
   ```

---

## 2️⃣ Slack Webhook (Required)

1. Go to [Slack API](https://api.slack.com/apps)
2. Click **"Create New App"** → **"From scratch"**
3. Name: `DC-Intel`, select your workspace
4. Go to **"Incoming Webhooks"** in sidebar
5. Toggle **"Activate Incoming Webhooks"** ON
6. Click **"Add New Webhook to Workspace"**
7. Select channel (e.g., `#dc-intel-leads`)
8. Copy the webhook URL
9. Add to `.env`:
   ```
   SLACK_WEBHOOK_URL=https://hooks.slack.com/services/xxx/xxx/xxx
   ```

---

## 3️⃣ Resend Email API (Required)

1. Go to [Resend.com](https://resend.com/)
2. Sign up (free tier: 100 emails/day)
3. Go to **API Keys** → **Create API Key**
4. Copy the key (starts with `re_`)
5. Add to `.env`:
   ```
   RESEND_API_KEY=re_xxxxxxxxxxxx
   NOTIFICATION_EMAIL=your@email.com
   ```

---

## 4️⃣ Reddit API (Optional, for Reddit discovery)

1. Go to [Reddit Apps](https://www.reddit.com/prefs/apps)
2. Scroll down, click **"create another app..."**
3. Fill in:
   - Name: `DC-Intel`
   - Type: **script**
   - Description: `Discord lead discovery`
   - Redirect URI: `http://localhost:8000`
4. Click **"create app"**
5. Copy:
   - Client ID (under app name)
   - Client Secret
6. Add to `.env`:
   ```
   REDDIT_CLIENT_ID=your_client_id
   REDDIT_CLIENT_SECRET=your_client_secret
   REDDIT_USER_AGENT=DC-Intel/1.0
   ```

---

## 5️⃣ Google Docs API (Optional, for reports)

### Step 1: Create Project
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create new project: `dc-intel`

### Step 2: Enable APIs
1. Go to **APIs & Services** → **Library**
2. Search and enable:
   - **Google Docs API**
   - **Google Drive API**

### Step 3: Create Service Account
1. Go to **APIs & Services** → **Credentials**
2. Click **"Create Credentials"** → **"Service Account"**
3. Name: `dc-intel-reports`
4. Click **"Create and Continue"** → **"Done"**

### Step 4: Download Key
1. Click on the service account
2. Go to **"Keys"** tab
3. **"Add Key"** → **"Create new key"** → **JSON**
4. Save the downloaded file

### Step 5: Encode & Add to .env
```bash
# On Mac/Linux:
base64 -i path/to/credentials.json

# On Windows PowerShell:
[Convert]::ToBase64String([IO.File]::ReadAllBytes("path\to\credentials.json"))
```

Add the base64 output to `.env`:
```
GOOGLE_CREDENTIALS_BASE64=eyJ0eXBlIjoic2VydmljZV9hY2NvdW...
```

### Step 6: Create Drive Folder
1. Go to [Google Drive](https://drive.google.com/)
2. Create folder: `DC-Intel Reports`
3. Right-click → **Share**
4. Add the service account email (from step 3)
5. Copy the folder ID from URL: `drive.google.com/drive/folders/FOLDER_ID_HERE`
6. Add to `.env`:
   ```
   GOOGLE_DOCS_FOLDER_ID=your_folder_id
   ```

---

## ✅ Final .env Example

```env
# AI (Required)
GEMINI_API_KEY=AIzaSyxxxxxxxxxxxxxxxxxxxxxxxxx

# Slack (Required)
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/T00/B00/xxxx

# Email (Required)
RESEND_API_KEY=re_123456789
NOTIFICATION_EMAIL=you@example.com

# Reddit (Optional)
REDDIT_CLIENT_ID=abcdefg123
REDDIT_CLIENT_SECRET=hijklmn456
REDDIT_USER_AGENT=DC-Intel/1.0

# Google Docs (Optional)
GOOGLE_CREDENTIALS_BASE64=eyJ0eXBlIjoic2VydmljZV9...
GOOGLE_DOCS_FOLDER_ID=1AbCdEfGhIjKlMnOpQrStUvWxYz

# Database
DATABASE_URL=sqlite+aiosqlite:///./dc_intel.db

# Scraping
SCRAPE_INTERVAL_HOURS=12
MIN_MEMBERS=500
MAX_MEMBERS=50000

# Scoring
HOT_LEAD_THRESHOLD=80
WARM_LEAD_THRESHOLD=60
```

---

## 🚀 Test Your Setup

```bash
# Install dependencies
pip install -r requirements.txt
playwright install chromium

# Run the app
uvicorn src.main:app --reload

# Check health
curl http://localhost:8000/health

# Trigger a test run
curl -X POST http://localhost:8000/trigger/discovery
```

---

**Need help?** Open an issue on GitHub!
