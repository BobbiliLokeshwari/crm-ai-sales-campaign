from dotenv import load_dotenv
import os

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GMAIL_USER = os.getenv("GMAIL_USER")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")
HUNTER_API_KEY = os.getenv("HUNTER_API_KEY")
GOOGLE_SHEET_ID = os.getenv("GOOGLE_SHEET_ID")
GOOGLE_CREDENTIALS_FILE = os.getenv("GOOGLE_CREDENTIALS_FILE", "credentials.json")

# Google Sheet column positions (1-indexed)
# Name | Email | Company | Industry | Status | Verified | Lead Score | Buyer Persona | Email Body
COL_NAME = 1
COL_EMAIL = 2
COL_COMPANY = 3
COL_INDUSTRY = 4
COL_STATUS = 5       # Pending / In Progress / Done / Skipped / Failed
COL_VERIFIED = 6     # Yes / No
COL_LEAD_SCORE = 7   # 0-100 (Agent A confidence score)
COL_BUYER_PERSONA = 8
COL_EMAIL_BODY = 9

POLL_INTERVAL_MINUTES = 2
