# AI-Enhanced Sales Campaign CRM

A multi-agent AI system that automates B2B sales outreach — verifies leads, generates personalized emails, and sends them automatically.

## Tech Stack

| Layer | Technology |
|---|---|
| LLM | Groq (`llama-3.3-70b-versatile`) |
| Agent Framework | LangChain |
| Backend | FastAPI |
| Data Store | Google Sheets |
| Email Verification | Hunter.io |
| Email Sending | Gmail SMTP |
| Scheduler | APScheduler |

## Project Structure

```
crm_ai/
├── main.py               # FastAPI app + APScheduler polling
├── config.py             # Environment variables + column config
├── sheets.py             # Google Sheets read/write
├── agents/
│   ├── agent_a.py        # Agent A: Email verification + lead enrichment
│   └── agent_b.py        # Agent B: Email generation + sending
├── test_leads.csv        # Sample leads for testing
├── requirements.txt
├── .env.example
└── .gitignore
```

## Agent Flow

```
Google Sheet (Pending rows)
        ↓  every 2 minutes
   Agent A — Verifier & Enricher
        ├── Hunter.io email verification
        └── Groq LLM → buyer persona + lead score
        ↓
   Agent B — Outreach Writer & Sender
        ├── Groq LLM → personalized email draft
        └── Gmail SMTP → send email
        ↓
Google Sheet updated (Done / Skipped / Failed)
```

## Google Sheet Schema

| Column | Description | Filled By |
|---|---|---|
| Name | Lead full name | You |
| Email | Email address | You |
| Company | Company name | You |
| Industry | Industry sector | You |
| Status | Pending / In Progress / Done / Skipped / Failed | Agent |
| Verified | Yes / No | Agent A |
| Lead Score | 0–100 conversion likelihood | Agent A |
| Buyer Persona | AI-generated persona description | Agent A |
| Email Body | Personalized email sent | Agent B |

## Setup

### 1. Clone and install dependencies

```bash
cd crm_ai
pip install -r requirements.txt
```

### 2. Configure environment variables

```bash
cp .env.example .env
```

Fill in `.env`:

```
GROQ_API_KEY=gsk_...
GMAIL_USER=you@gmail.com
GMAIL_APP_PASSWORD=xxxxxxxxxxxxxxxx
HUNTER_API_KEY=...
GOOGLE_SHEET_ID=...
GOOGLE_CREDENTIALS_FILE=google_credentials.json
```

### 3. Google Cloud setup

1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Enable **Google Sheets API** and **Google Drive API**
3. Create a **Service Account** → download JSON key → save as `google_credentials.json`
4. Share your Google Sheet with the service account email (Editor access)

### 4. Gmail App Password

1. Enable 2-Step Verification at `myaccount.google.com/security`
2. Generate App Password at `myaccount.google.com/apppasswords`
3. Copy the 16-character password (no spaces) into `.env`

### 5. Google Sheet headers

Create a sheet with these exact columns in row 1:

```
Name | Email | Company | Industry | Status | Verified | Lead Score | Buyer Persona | Email Body
```

Import `test_leads.csv` to get started with sample data.

## Running

```bash
uvicorn main:app --reload
```

The poller starts automatically and checks for `Pending` leads every **2 minutes**.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Server + poller status |
| `GET` | `/leads/pending` | List all pending leads |
| `POST` | `/run-campaign/sync` | Trigger campaign manually (returns results) |
| `POST` | `/run-campaign` | Trigger campaign in background |
| `POST` | `/preview` | Test both agents without updating the sheet |

### Preview endpoint (for testing)

```bash
curl -X POST http://localhost:8000/preview \
  -H "Content-Type: application/json" \
  -d '{"name": "John Carter", "email": "john@example.com", "company": "TechNova", "industry": "SaaS"}'
```

## Status Reference

| Status | Meaning |
|---|---|
| `Pending` | New lead, not yet processed |
| `In Progress` | Currently being processed by agents |
| `Done` | Email verified and sent successfully |
| `Skipped` | Email failed Hunter.io verification |
| `Failed` | Unexpected error during processing |
