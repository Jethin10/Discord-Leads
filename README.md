# DC-Intel: Discord Client Intelligence System

<div align="center">

![DC-Intel](https://img.shields.io/badge/DC--Intel-v1.0.0-5865F2?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.109-009688?style=for-the-badge&logo=fastapi&logoColor=white)

**Automated lead generation platform for Discord bot developers**

</div>

---

## 🚀 Features

- **🔍 Multi-Source Discovery** - Scrapes Disboard, Discord.me, DiscordServers.com, Reddit, and YouTube
- **🤖 AI-Powered Analysis** - Uses Google Gemini to identify pain points and automation opportunities
- **📊 Lead Scoring** - Weighted algorithm (automation need, activity, growth, payment likelihood)
- **📢 Real-Time Alerts** - Slack and Email notifications for hot leads
- **📄 Automated Reports** - Google Docs integration for detailed server profiles
- **⏰ Scheduled Runs** - Automatic discovery every 12 hours

---

## 📋 Quick Start

### 1. Clone & Install

```bash
git clone https://github.com/yourusername/dc-intel.git
cd dc-intel
pip install -r requirements.txt
playwright install chromium
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your credentials
```

### 3. Run Locally

```bash
# Start the server
uvicorn src.main:app --reload

# Or with Docker
docker-compose up -d
```

---

## 🔧 Configuration

| Variable | Description | Required |
|----------|-------------|----------|
| `GEMINI_API_KEY` | Google Gemini API key | ✅ |
| `SLACK_WEBHOOK_URL` | Slack webhook for notifications | ✅ |
| `RESEND_API_KEY` | Resend email API key | ✅ |
| `NOTIFICATION_EMAIL` | Email to receive alerts | ✅ |
| `REDDIT_CLIENT_ID` | Reddit API credentials | Optional |
| `REDDIT_CLIENT_SECRET` | Reddit API credentials | Optional |
| `GOOGLE_CREDENTIALS_BASE64` | Google Docs API | Optional |
| `GOOGLE_DOCS_FOLDER_ID` | Folder for reports | Optional |

---

## 📡 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/stats` | GET | Current statistics |
| `/leads` | GET | List leads (filterable) |
| `/leads/{id}` | GET | Lead details |
| `/trigger/discovery` | POST | Manual discovery run |
| `/trigger/digest` | POST | Send daily digest |
| `/jobs` | GET | Scheduled jobs |

---

## 🏗️ Architecture

```
DC-Intel
├── Discovery Engine (5 sources)
│   ├── Disboard
│   ├── Discord.me
│   ├── DiscordServers.com
│   ├── Reddit
│   └── YouTube
│
├── Analysis Engine
│   ├── Gemini AI (pain points, suggestions)
│   └── Lead Scorer (weighted algorithm)
│
├── Notifications
│   ├── Slack (real-time alerts)
│   └── Email (via Resend)
│
└── Storage
    ├── SQLite/PostgreSQL (data)
    └── Google Docs (reports)
```

---

## 🚀 Deployment

### Railway (Recommended - Free Tier)

1. Push to GitHub
2. Connect repo to Railway
3. Add environment variables
4. Deploy!

### Docker

```bash
docker build -t dc-intel .
docker run -d -p 8000:8000 --env-file .env dc-intel
```

---

## 📈 Lead Scoring

| Factor | Weight |
|--------|--------|
| Automation Need | 30% |
| Server Activity | 20% |
| Growth Trajectory | 15% |
| Admin Signals | 15% |
| Payment Likelihood | 20% |

**Classifications:**
- 🔥 **HOT** (80-100) - Ready to pitch
- 🌡️ **WARM** (60-79) - Worth monitoring
- ❄️ **IGNORE** (<60) - Low priority

---

## 📝 License

MIT License - See [LICENSE](LICENSE) for details.

---

<div align="center">

**Built for Discord bot developers who want to work smarter, not harder.**

</div>
