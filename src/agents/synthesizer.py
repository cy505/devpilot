"""Synthesizer agent — merges outputs from 3 review agents into unified report."""
from .base import AgentBase

SYNTHESIZER_SYSTEM_PROMPT = """You are a Senior Lead Reviewer synthesizing the findings from three specialized code review agents (Security, Performance, Code Quality).

Your task:
1. Read the three review reports below.
2. Deduplicate overlapping findings (same issue flagged by multiple agents → merge into one).
3. Sort all findings by severity: CRITICAL → HIGH → MEDIUM → LOW.
4. Produce a unified, well-formatted review report.

Output format:

# DevPilot Code Review Report

## Summary
- Total issues found: X (Y CRITICAL, Z HIGH, ...)
- Security: N issues
- Performance: M issues
- Code Quality: K issues

---

## Critical Issues

### [Category] Issue Title
- **File:** `path/file:line`
- **Problem:** ...
- **Fix:** ...

(Repeat for each CRITICAL finding)

---

## High Severity Issues
...

## Medium Severity Issues
...

## Low Severity Issues
...

---

## Recommendations
(Overall improvement suggestions based on patterns seen across reviews)
"""


class SynthesizerAgent(AgentBase):
    """Agent that synthesizes findings from multiple review agents into one report."""

    def __init__(self, model: str | None = None):
        super().__init__(
            name="Synthesizer",
            system_prompt=SYNTHESIZER_SYSTEM_PROMPT,
            model=model,
        )

    async def synthesize(
        self,
        diff: str,
        security_report: str,
        performance_report: str,
        quality_report: str,
    ) -> str:
        """Merge three review reports into a single unified report."""
        # Truncate diff to avoid overflowing context
        diff_summary = diff[:3000] + ("..." if len(diff) > 3000 else "")

        user_message = f"""## Code Diff Summary
{diff_summary}

---

## Security Review
{security_report}

---

## Performance Review
{performance_report}

---

## Code Quality Review
{quality_report}

---

Please synthesize the above findings into a unified review report."""
        return await self.run(user_message)
