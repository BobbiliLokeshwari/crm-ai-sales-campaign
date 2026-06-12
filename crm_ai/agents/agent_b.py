"""
Agent B — Outreach Writer & Sender

Responsibilities:
1. Use enriched lead data (buyer persona from Agent A) to draft a personalized email via Groq
2. Send the email via SendGrid
3. Return final result with email body + send status
"""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate

from config import GROQ_API_KEY, GMAIL_USER, GMAIL_APP_PASSWORD


# ── LangChain chain ──────────────────────────────────────────────────────────

_llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0.7, api_key=GROQ_API_KEY)

_prompt = ChatPromptTemplate.from_messages([
    ("system", (
        "You are an expert B2B sales copywriter. "
        "Write short, genuine cold outreach emails — no buzzwords, no fluff."
    )),
    ("human", (
        "Write a personalized outreach email for this lead:\n"
        "Name: {name}\n"
        "Company: {company}\n"
        "Industry: {industry}\n"
        "Buyer Persona: {buyer_persona}\n"
        "Sales Notes: {notes}\n\n"
        "Rules:\n"
        "- Max 100 words\n"
        "- Use their first name\n"
        "- Reference their company and industry specifically\n"
        "- Single CTA: schedule a 15-min call\n"
        "- Return only the email body, no subject line"
    )),
])

_chain = _prompt | _llm


# ── Gmail SMTP sender ────────────────────────────────────────────────────────

def _send_email(to_email: str, to_name: str, body: str) -> bool:
    try:
        first_name = to_name.split()[0]
        msg = MIMEMultipart()
        msg["From"] = GMAIL_USER
        msg["To"] = to_email
        msg["Subject"] = f"Quick question for {first_name}"
        msg.attach(MIMEText(body, "plain"))

        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.ehlo()
            server.starttls()
            server.login(GMAIL_USER, GMAIL_APP_PASSWORD)
            server.sendmail(GMAIL_USER, to_email, msg.as_string())
        return True
    except Exception as e:
        print(f"[Agent B] Gmail SMTP error: {e}")
        return False


# ── Agent entry point ────────────────────────────────────────────────────────

def run(enriched_lead: dict) -> dict:
    """
    Input:  enriched lead dict from Agent A
    Output: final lead dict with email_body and sent status
    """
    print(f"[Agent B] Drafting email for: {enriched_lead['name']} ({enriched_lead['company']})")

    # Step 1: Generate personalized email using persona from Agent A
    email_body = _chain.invoke({
        "name": enriched_lead["name"],
        "company": enriched_lead["company"],
        "industry": enriched_lead["industry"],
        "buyer_persona": enriched_lead.get("buyer_persona", "B2B decision maker"),
        "notes": enriched_lead.get("notes", ""),
    }).content.strip()

    print(f"[Agent B] Email drafted ({len(email_body)} chars)")

    # Step 2: Send via SendGrid
    sent = _send_email(
        to_email=enriched_lead["email"],
        to_name=enriched_lead["name"],
        body=email_body,
    )
    print(f"[Agent B] Email sent: {sent}")

    return {**enriched_lead, "email_body": email_body, "sent": sent}
