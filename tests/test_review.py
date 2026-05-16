"""Test the DevPilot review pipeline with a local diff file.

Usage:
    python tests/test_review.py

Requires MIMO_API_KEY in .env file.
"""
import asyncio
import os
import sys

# Add project root to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from dotenv import load_dotenv

load_dotenv()

from src.agents import SecurityAgent, PerformanceAgent, QualityAgent, SynthesizerAgent

SAMPLE_DIFF = """diff --git a/app/api/auth.py b/app/api/auth.py
index 1234567..890abcd 100644
--- a/app/api/auth.py
+++ b/app/api/auth.py
@@ -15,6 +15,14 @@ def login(username: str, password: str):
     user = db.query("SELECT * FROM users WHERE username='" + username + "' AND password='" + password + "'")
     if user:
         token = generate_token(user)
+        api_key = "sk-abc123def456ghi789jkl"
+        logger.info(f"Generated API key: {api_key}")
         return {"token": token, "user": user}
     raise HTTPException(401, "Invalid credentials")
+
+
+def get_user_data(user_id: str):
+    file_path = "/data/users/" + user_id + ".json"
+    with open(file_path, "r") as f:
+        return json.load(f)
diff --git a/app/services/report.py b/app/services/report.py
index abcdef0..fedcba9 100644
--- a/app/services/report.py
+++ b/app/services/report.py
@@ -8,6 +8,18 @@ class ReportService:
         for user in users:
             orders = db.query(f"SELECT * FROM orders WHERE user_id = {user.id}")
             user.orders = orders
+
+    def load_config(self):
+        config_str = os.environ.get("APP_CONFIG", "{}")
+        config = eval(config_str)
+        return config
+
+    def export_data(self, items: list):
+        result = []
+        for item in items:
+            for tag in item.tags:
+                if tag not in result:
+                    result.append(tag)
         return result
"""


async def main():
    api_key = os.getenv("MIMO_API_KEY", "")
    if not api_key:
        print("MIMO_API_KEY not set. Running in preview mode (no actual API calls).\n")
        _preview_mode()
        return

    print("=" * 60)
    print("DevPilot -Multi-Agent Code Review Test")
    print("=" * 60)
    print(f"\nReviewing sample diff ({len(SAMPLE_DIFF)} chars)...\n")

    # Step 1: Run 3 parallel review agents
    print("[1/3] Running Security, Performance, and Quality agents in parallel...")
    security = SecurityAgent()
    performance = PerformanceAgent()
    quality = QualityAgent()

    s_task = security.run(_review_prompt("Security", SAMPLE_DIFF))
    p_task = performance.run(_review_prompt("Performance", SAMPLE_DIFF))
    q_task = quality.run(_review_prompt("Code Quality", SAMPLE_DIFF))

    s_report, p_report, q_report = await asyncio.gather(s_task, p_task, q_task)

    print(f"  Security:     {security.token_usage:,} tokens")
    print(f"  Performance:  {performance.token_usage:,} tokens")
    print(f"  Quality:      {quality.token_usage:,} tokens")

    # Step 2: Synthesize
    print("\n[2/3] Running Synthesizer agent...")
    synthesizer = SynthesizerAgent()
    unified = await synthesizer.synthesize(SAMPLE_DIFF, s_report, p_report, q_report)
    print(f"  Synthesizer:  {synthesizer.token_usage:,} tokens")

    # Step 3: Show results
    total = security.token_usage + performance.token_usage + quality.token_usage + synthesizer.token_usage
    print(f"\n[3/3] Total: {total:,} tokens consumed\n")
    print(unified)


def _review_prompt(focus: str, diff: str) -> str:
    truncated = diff[:8000] + ("..." if len(diff) > 8000 else "")
    return f"""Review the following code diff for {focus} issues:

```diff
{truncated}
```
"""


def _preview_mode():
    """Show what the test will do without a real API key."""
    issues_found = {
        "Security": [
            "CRITICAL: SQL injection in login() -string concatenation in query",
            "CRITICAL: Hardcoded API key 'sk-abc123...' logged in clear text",
            "HIGH: Path traversal in get_user_data() -user-controlled file path",
            "MEDIUM: Password in raw SQL query -no hashing",
        ],
        "Performance": [
            "HIGH: N+1 query in generate_reports() -per-user DB call inside loop",
            "MEDIUM: O(n*m) tag dedup in export_data() -nested loops",
        ],
        "Quality": [
            "HIGH: eval() in load_config() -dangerous and error-prone",
            "MEDIUM: Inconsistent naming -snake_case vs camelCase in User model",
            "LOW: Bare except clause missing in several functions",
        ],
    }

    print("=" * 60)
    print("DevPilot -PREVIEW MODE (no API key configured)")
    print("=" * 60)
    print("\nWith MIMO_API_KEY set, this test will:")
    print("  1. Run 3 specialized agents in parallel on the sample diff")
    print("  2. Synthesize findings into a unified report")
    print("  3. Display total token consumption\n")

    total = 0
    for category, issues in issues_found.items():
        print(f"  [{category}] Expected findings ({len(issues)}):")
        for issue in issues:
            print(f"    - {issue}")
        total += len(issues)
    print(f"\n  Total expected issues: {total}")
    print(f"  Estimated token consumption: ~8,000-15,000 tokens\n")

    print("Sample diff analyzed:")
    print(f"  - auth.py: +10 lines (SQL injection, hardcoded key, path traversal)")
    print(f"  - report.py: +12 lines (N+1 query, eval(), nested loops)")


if __name__ == "__main__":
    asyncio.run(main())
