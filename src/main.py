"""DevPilot — Multi-Agent Intelligent Code Review Platform.

FastAPI server that receives GitHub webhooks and triggers
the 4-agent review pipeline (Security → Performance → Quality → Synthesize).
"""
import json
import logging

from fastapi import FastAPI, Request, HTTPException, Query
from fastapi.responses import JSONResponse

from .orchestrator import ReviewOrchestrator
from .github_client import GitHubClient
from .reporter import Reporter

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("devpilot")

app = FastAPI(title="DevPilot", version="1.0.0")
github = GitHubClient()
orchestrator = ReviewOrchestrator(github=github)


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "ok", "service": "DevPilot", "version": "1.0.0"}


@app.post("/webhook")
async def webhook(request: Request):
    """Receive GitHub webhook events and trigger code review on PRs."""
    body = await request.body()

    # Verify webhook signature
    signature = request.headers.get("x-hub-signature-256")
    if not github.verify_signature(body, signature):
        raise HTTPException(status_code=401, detail="Invalid webhook signature")

    event_type = request.headers.get("x-github-event", "")

    # Only handle PR events
    if event_type not in ("pull_request", "pull_request_target"):
        return {"status": "ignored", "event": event_type}

    payload = json.loads(body)
    action = payload.get("action", "")

    # Trigger review on PR opened/reopened/synchronize
    if action not in ("opened", "reopened", "synchronize"):
        return {"status": "ignored", "action": action}

    repo_data = payload.get("pull_request", {}).get("base", {}).get("repo", {})
    owner = repo_data.get("owner", {}).get("login", "")
    repo = repo_data.get("name", "")
    pr_number = payload.get("pull_request", {}).get("number")

    if not all([owner, repo, pr_number]):
        raise HTTPException(status_code=400, detail="Missing PR information")

    logger.info(f"Review triggered: {owner}/{repo}#{pr_number} ({action})")

    try:
        result = await orchestrator.review_pr(
            owner=owner,
            repo=repo,
            pr_number=pr_number,
            post_comment=True,
        )
        logger.info(Reporter.format_brief(result))
        return {
            "status": "completed",
            "pr": f"{owner}/{repo}#{pr_number}",
            "tokens": result["tokens"],
            "elapsed_sec": result["elapsed_sec"],
        }
    except Exception as e:
        logger.error(f"Review failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/review")
async def review_manual(
    owner: str = Query(...),
    repo: str = Query(...),
    pr_number: int = Query(...),
    post_comment: bool = Query(default=True),
):
    """Manual review trigger — useful for testing without webhook setup."""
    logger.info(f"Manual review: {owner}/{repo}#{pr_number}")

    try:
        result = await orchestrator.review_pr(
            owner=owner,
            repo=repo,
            pr_number=pr_number,
            post_comment=post_comment,
        )
        console_output = Reporter.format_console_output(result, owner, repo, pr_number)
        logger.info(console_output)

        return {
            "status": "completed",
            "pr": f"{owner}/{repo}#{pr_number}",
            "tokens": result["tokens"],
            "elapsed_sec": result["elapsed_sec"],
            "report": result["report"],
        }
    except Exception as e:
        logger.error(f"Review failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    import os
    from dotenv import load_dotenv

    load_dotenv()

    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run(app, host=host, port=port)
