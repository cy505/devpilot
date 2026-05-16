"""Report formatter — converts review results to markdown output."""
from typing import Optional


class Reporter:
    """Generates formatted markdown reports from review results."""

    @staticmethod
    def format_console_output(result: dict, owner: str, repo: str, pr_number: int) -> str:
        """Format a review result for console/log output."""
        report = result.get("report", "No report generated.")
        tokens = result.get("tokens", 0)
        elapsed = result.get("elapsed_sec", 0)

        return f"""
{'='*70}
DevPilot Review — {owner}/{repo}#{pr_number}
{'='*70}
{report}
{'='*70}
Token Usage: {tokens:,} tokens
Duration: {elapsed}s
Security Agent: {result.get('security_tokens', 0):,} tokens
Performance Agent: {result.get('performance_tokens', 0):,} tokens
Quality Agent: {result.get('quality_tokens', 0):,} tokens
Synthesizer: {result.get('synthesizer_tokens', 0):,} tokens
{'='*70}
"""

    @staticmethod
    def format_brief(result: dict) -> str:
        """Return a one-line summary."""
        tokens = result.get("tokens", 0)
        elapsed = result.get("elapsed_sec", 0)
        return f"Review complete — {tokens:,} tokens in {elapsed}s"
