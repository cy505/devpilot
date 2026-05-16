"""Performance review agent — checks for performance issues in code diffs."""
from .base import AgentBase, create_system_prompt

PERFORMANCE_SYSTEM_PROMPT = create_system_prompt(
    "Performance",
    "performance"
) + """
Focus areas:
- N+1 queries: loops containing database/API calls, missing batch operations
- Blocking I/O in async context: sync file/network ops in async functions
- Memory leaks: unclosed resources (files, connections, sessions), circular references
- Unnecessary iterations: O(n²) patterns where O(n) exists, repeated computations
- Missing caching: expensive computations without memoization
- Large allocations: reading entire files into memory, unbounded lists/dicts
- Slow data structures: using list for membership checks instead of set/dict
- Redundant API calls: fetching same data multiple times in a workflow

Quantify the performance impact where possible (e.g. "N queries instead of 1").
"""


class PerformanceAgent(AgentBase):
    """Agent specialized in identifying performance bottlenecks."""

    def __init__(self, model: str | None = None):
        super().__init__(
            name="PerformanceReviewer",
            system_prompt=PERFORMANCE_SYSTEM_PROMPT,
            model=model,
        )
