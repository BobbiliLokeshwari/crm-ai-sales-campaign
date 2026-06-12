"""
Agent A — Lead Verifier & Enricher

Responsibilities:
1. Verify email address via Hunter.io
2. Use Groq LLM to generate buyer persona + enrich missing fields
3. Return enriched lead dict for Agent B
"""

import requests
from pydantic import BaseModel
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate

from config import GROQ_API_KEY, HUNTER_API_KEY


# ── Structured output schema ─────────────────────────────────────────────────

class LeadEnrichment(BaseModel):
    buyer_persona: str       # e.g. "Mid-level IT manager at a 200-person SaaS company"
    confidence_score: int    # 0-100 conversion likelihood
    industry: str            # confirmed or inferred
    notes: str               # sales-relevant observations


# ── LangChain chain ──────────────────────────────────────────────────────────

_llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0, api_key=GROQ_API_KEY)

_prompt = ChatPromptTemplate.from_messages([
    ("system", (
        "You are a B2B sales analyst. "
        "Given a lead's basic info, generate a detailed buyer persona and sales insights."
    )),
    ("human", (
        "Analyze this lead:\n"
        "Name: {name}\n"
        "Company: {company}\n"
        "Industry: {industry}\n\n"
        "Return:\n"
        "- buyer_persona: 1-2 sentences describing who this person likely is\n"
        "- confidence_score: 0-100 conversion likelihood based on available data\n"
        "- industry: confirmed or inferred industry sector\n"
        "- notes: key sales-relevant observations (pain points, approach hints)"
    )),
])

_chain = _prompt | _llm.with_structured_output(LeadEnrichment)


# ── Email verification ───────────────────────────────────────────────────────

def _verify_with_hunter(email: str) -> bool:
    try:
        resp = requests.get(
            "https://api.hunter.io/v2/email-verifier",
            params={"email": email, "api_key": HUNTER_API_KEY},
            timeout=10,
        )
        if resp.status_code != 200:
            return False
        status = resp.json().get("data", {}).get("status", "")
        return status in ("valid", "accept_all")
    except Exception:
        return False


# ── Agent entry point ────────────────────────────────────────────────────────

def run(lead: dict) -> dict:
    """
    Input:  raw lead dict {row, name, email, company, industry}
    Output: enriched lead dict with verified, buyer_persona, confidence_score, notes
    """
    print(f"[Agent A] Processing: {lead['email']}")

    # Step 1: Verify email
    verified = _verify_with_hunter(lead["email"])
    print(f"[Agent A] Email verified: {verified}")

    # Step 2: Enrich with Groq (always run, even if email fails — to populate persona)
    enrichment: LeadEnrichment = _chain.invoke({
        "name": lead["name"],
        "company": lead["company"],
        "industry": lead["industry"],
    })
    print(f"[Agent A] Persona: {enrichment.buyer_persona[:60]}...")

    return {
        **lead,
        "email_verified": verified,
        "buyer_persona": enrichment.buyer_persona,
        "confidence_score": enrichment.confidence_score,
        "industry": enrichment.industry,
        "notes": enrichment.notes,
    }
