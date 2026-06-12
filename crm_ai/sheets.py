import gspread
from google.oauth2.service_account import Credentials
from config import (
    GOOGLE_SHEET_ID, GOOGLE_CREDENTIALS_FILE,
    COL_NAME, COL_EMAIL, COL_COMPANY, COL_INDUSTRY,
    COL_STATUS, COL_VERIFIED, COL_LEAD_SCORE, COL_BUYER_PERSONA, COL_EMAIL_BODY,
)

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]


def _get_sheet():
    creds = Credentials.from_service_account_file(GOOGLE_CREDENTIALS_FILE, scopes=SCOPES)
    client = gspread.authorize(creds)
    return client.open_by_key(GOOGLE_SHEET_ID).sheet1


def get_pending_leads() -> list[dict]:
    """Return all rows where Status == 'Pending' using column positions."""
    sheet = _get_sheet()
    all_rows = sheet.get_all_values()
    if not all_rows:
        return []

    leads = []
    for i, row in enumerate(all_rows[1:], start=2):  # skip header row
        def col(n): return row[n - 1].strip() if len(row) >= n else ""
        if col(COL_STATUS).lower() == "pending":
            leads.append({
                "row": i,
                "name": col(COL_NAME),
                "email": col(COL_EMAIL),
                "company": col(COL_COMPANY),
                "industry": col(COL_INDUSTRY),
            })
    return leads


def mark_in_progress(row: int):
    """Mark a lead as In Progress as soon as it's picked up."""
    _get_sheet().update_cell(row, COL_STATUS, "In Progress")


def update_lead(row: int, status: str, verified: str = "", lead_score: int = None,
                buyer_persona: str = "", email_body: str = ""):
    sheet = _get_sheet()
    updates = [(COL_STATUS, status)]
    if verified:
        updates.append((COL_VERIFIED, verified))
    if lead_score is not None:
        updates.append((COL_LEAD_SCORE, lead_score))
    if buyer_persona:
        updates.append((COL_BUYER_PERSONA, buyer_persona))
    if email_body:
        updates.append((COL_EMAIL_BODY, email_body))
    for col, value in updates:
        sheet.update_cell(row, col, value)
