"""Code quality review agent — checks style, patterns, and maintainability."""
from .base import AgentBase, create_system_prompt

QUALITY_SYSTEM_PROMPT = create_system_prompt(
    "Code Quality",
    "code quality and maintainability"
) + """
Focus areas:
- Naming: unclear variable/function names, inconsistent conventions (snake_case vs camelCase)
- Function length: functions exceeding 50 lines, too many parameters (>5)
- Duplicated code: copy-pasted logic blocks that should be extracted
- Error handling: bare except clauses, swallowed exceptions, missing error propagation
- Return values: inconsistent return types, missing None checks
- SOLID violations: classes with multiple responsibilities, rigid inheritance
- Testability: tightly coupled components, untestable side effects
- Comments: misleading or stale comments, commented-out code left behind
- Imports: unused imports, circular import risks, wildcard imports

Prioritize issues that affect long-term maintainability over cosmetic concerns.
"""


class QualityAgent(AgentBase):
    """Agent specialized in evaluating code quality and maintainability."""

    def __init__(self, model: str | None = None):
        super().__init__(
            name="QualityReviewer",
            system_prompt=QUALITY_SYSTEM_PROMPT,
            model=model,
        )
