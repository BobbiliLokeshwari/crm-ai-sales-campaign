from contextlib import asynccontextmanager
from fastapi import FastAPI, BackgroundTasks, HTTPException
from pydantic import BaseModel
from apscheduler.schedulers.background import BackgroundScheduler

from sheets import get_pending_leads, mark_in_progress, update_lead
from agents import agent_a, agent_b
from config import POLL_INTERVAL_MINUTES

scheduler = BackgroundScheduler()


# ── Core pipeline ─────────────────────────────────────────────────────────────

def _process_leads() -> list[dict]:
    leads = get_pending_leads()
    if not leads:
        print("[Poller] No pending leads found.")
        return []

    print(f"[Poller] Found {len(leads)} pending lead(s). Processing...")
    results = []

    for lead in leads:
        row = lead["row"]

        # Mark as In Progress immediately so poller doesn't re-pick it
        mark_in_progress(row)

        try:
            # ── Agent A: Verify email + enrich ──
            enriched = agent_a.run(lead)

            if not enriched["email_verified"]:
                update_lead(
                    row,
                    status="Skipped",
                    verified="No",
                    lead_score=enriched.get("confidence_score"),
                    buyer_persona=enriched.get("buyer_persona", ""),
                )
                results.append({"email": lead["email"], "status": "Skipped"})
                continue

            # ── Agent B: Draft email + send ──
            final = agent_b.run(enriched)

            status = "Done" if final["sent"] else "Failed"
            update_lead(
                row,
                status=status,
                verified="Yes",
                lead_score=final.get("confidence_score"),
                buyer_persona=final.get("buyer_persona", ""),
                email_body=final.get("email_body", ""),
            )
            results.append({
                "email": lead["email"],
                "status": status,
                "lead_score": final.get("confidence_score"),
                "buyer_persona": final.get("buyer_persona"),
            })

        except Exception as e:
            print(f"[Pipeline] Error processing {lead['email']}: {e}")
            update_lead(row, status="Failed")
            results.append({"email": lead["email"], "status": "Failed", "error": str(e)})

    return results


# ── Scheduler (auto-polling) ──────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler.add_job(
        _process_leads,
        trigger="interval",
        minutes=POLL_INTERVAL_MINUTES,
        id="lead_poller",
        replace_existing=True,
    )
    scheduler.start()
    print(f"[Poller] Started — checking for new leads every {POLL_INTERVAL_MINUTES} min.")
    yield
    scheduler.shutdown()


# ── FastAPI app ───────────────────────────────────────────────────────────────

app = FastAPI(title="AI Sales CRM", version="2.0.0", lifespan=lifespan)


@app.post("/run-campaign/sync")
async def run_campaign_sync():
    """Manually trigger campaign and return results immediately."""
    results = _process_leads()
    return {"processed": len(results), "results": results}


@app.post("/run-campaign")
async def run_campaign(background_tasks: BackgroundTasks):
    """Manually trigger campaign in background."""
    background_tasks.add_task(_process_leads)
    return {"message": "Campaign triggered"}


@app.get("/leads/pending")
async def list_pending():
    leads = get_pending_leads()
    return {"count": len(leads), "leads": leads}


class PreviewRequest(BaseModel):
    name: str
    email: str
    company: str
    industry: str


@app.post("/preview")
async def preview(req: PreviewRequest):
    """Run both agents for one lead without touching the sheet."""
    lead = req.model_dump()
    enriched = agent_a.run(lead)
    if not enriched["email_verified"]:
        raise HTTPException(status_code=400, detail="Email failed verification")
    final = agent_b.run(enriched)
    return {
        "email_verified": enriched["email_verified"],
        "lead_score": enriched["confidence_score"],
        "buyer_persona": enriched["buyer_persona"],
        "notes": enriched["notes"],
        "generated_email": final["email_body"],
        "sent": final["sent"],
    }


@app.get("/health")
async def health():
    return {"status": "ok", "poller": "running" if scheduler.running else "stopped"}
