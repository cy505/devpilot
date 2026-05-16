"""Orchestrator — coordinates the multi-agent review pipeline."""
import asyncio
import time
import logging
from typing import Optional

from .agents import SecurityAgent, PerformanceAgent, QualityAgent, SynthesizerAgent
from .github_client import GitHubClient

logger = logging.getLogger(__name__)


class ReviewOrchestrator:
    """Orchestrates the 4-agent review pipeline: Security → Performance → Quality → Synthesize."""

    def __init__(
        self,
        github: GitHubClient,
        model: str | None = None,
    ):
        self.github = github
        self.model = model
        self.security = SecurityAgent(model=model)
        self.performance = PerformanceAgent(model=model)
        self.quality = QualityAgent(model=model)
        self.synthesizer = SynthesizerAgent(model=model)

    async def review_pr(
        self,
        owner: str,
        repo: str,
        pr_number: int,
        post_comment: bool = True,
    ) -> dict:
        """Run the full review pipeline on a pull request."""
        start_time = time.time()
        total_tokens = 0

        # Step 1: Fetch PR diff
        logger.info(f"Fetching PR diff for {owner}/{repo}#{pr_number}")
        diff = await self.github.get_pr_diff(owner, repo, pr_number)
        logger.info(f"Diff size: {len(diff)} chars")

        if not diff.strip():
            return {"report": "No code changes detected in this PR.", "tokens": 0}

        # Step 2: Run 3 review agents in parallel
        logger.info("Running 3 parallel review agents...")
        security_task = self.security.run(_review_prompt("Security", diff))
        performance_task = self.performance.run(_review_prompt("Performance", diff))
        quality_task = self.quality.run(_review_prompt("Code Quality", diff))

        security_report, performance_report, quality_report = await asyncio.gather(
            security_task, performance_task, quality_task
        )

        total_tokens += (
            self.security.token_usage
            + self.performance.token_usage
            + self.quality.token_usage
        )
        logger.info(
            f"Review tokens — S:{self.security.token_usage} "
            f"P:{self.performance.token_usage} "
            f"Q:{self.quality.token_usage}"
        )

        # Step 3: Synthesize results
        logger.info("Running synthesizer agent...")
        unified_report = await self.synthesizer.synthesize(
            diff, security_report, performance_report, quality_report
        )
        total_tokens += self.synthesizer.token_usage
        logger.info(f"Synthesizer tokens: {self.synthesizer.token_usage}")

        # Step 4: Post review comment to GitHub
        if post_comment:
            logger.info(f"Posting review to {owner}/{repo}#{pr_number}")
            final_report = f"{unified_report}\n\n---\n*DevPilot • {total_tokens:,} tokens consumed • [{_format_duration(time.time() - start_time)}]*"
            await self.github.post_review(owner, repo, pr_number, final_report)

        elapsed = time.time() - start_time
        logger.info(f"Review complete in {_format_duration(elapsed)} — {total_tokens:,} tokens")

        return {
            "report": unified_report,
            "tokens": total_tokens,
            "elapsed_sec": round(elapsed, 1),
            "security_tokens": self.security.token_usage,
            "performance_tokens": self.performance.token_usage,
            "quality_tokens": self.quality.token_usage,
            "synthesizer_tokens": self.synthesizer.token_usage,
        }


def _review_prompt(focus: str, diff: str) -> str:
    """Build the user message for a review agent."""
    truncated = diff[:8000] + ("..." if len(diff) > 8000 else "")
    return f"""Review the following code diff for {focus} issues:

```diff
{truncated}
```
"""


def _format_duration(seconds: float) -> str:
    if seconds < 60:
        return f"{seconds:.0f}s"
    mins = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{mins}m{secs}s"
