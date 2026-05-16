"""Agent base class — MiMo API (Anthropic-compatible)."""
import json
import os
import httpx
from dotenv import load_dotenv

load_dotenv()


class AgentBase:
    """Base agent that calls MiMo API via Anthropic-compatible Messages endpoint."""

    def __init__(self, name: str, system_prompt: str, model: str | None = None):
        self.name = name
        self.system_prompt = system_prompt
        self.model = model or os.getenv("MIMO_MODEL", "mimo-v2.5")
        self.api_key = os.getenv("MIMO_API_KEY", "")
        self.api_base = os.getenv("MIMO_API_BASE", "https://api.xiaomimimo.com/v1")
        self._token_usage = 0

    @property
    def token_usage(self) -> int:
        return self._token_usage

    async def run(self, user_message: str, temperature: float = 0.3) -> str:
        """Send a single-turn request to the model."""
        url = f"{self.api_base}/messages"
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        payload = {
            "model": self.model,
            "max_tokens": 4096,
            "temperature": temperature,
            "system": self.system_prompt,
            "messages": [{"role": "user", "content": user_message}],
        }

        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()

        usage = data.get("usage", {})
        self._token_usage += usage.get("input_tokens", 0) + usage.get("output_tokens", 0)

        return data["content"][0]["text"]

    async def run_streamed(self, user_message: str, callback=None) -> str:
        """Send a streaming request, collecting full response."""
        url = f"{self.api_base}/messages"
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        payload = {
            "model": self.model,
            "max_tokens": 4096,
            "temperature": 0.3,
            "system": self.system_prompt,
            "messages": [{"role": "user", "content": user_message}],
            "stream": True,
        }

        full_text = []
        async with httpx.AsyncClient(timeout=120) as client:
            async with client.stream("POST", url, headers=headers, json=payload) as resp:
                resp.raise_for_status()
                async for line in resp.aiter_lines():
                    if line.startswith("data: "):
                        chunk = line[6:]
                        if chunk == "[DONE]":
                            break
                        try:
                            data = json.loads(chunk)
                            if data.get("type") == "content_block_delta":
                                text = data.get("delta", {}).get("text", "")
                                full_text.append(text)
                                if callback:
                                    callback(text)
                            elif data.get("type") == "message_delta":
                                usage = data.get("usage", {})
                                self._token_usage += usage.get("output_tokens", 0)
                            elif data.get("type") == "message_start":
                                usage = data.get("message", {}).get("usage", {})
                                self._token_usage += usage.get("input_tokens", 0)
                        except json.JSONDecodeError:
                            pass

        return "".join(full_text)


def create_system_prompt(role: str, focus: str) -> str:
    """Create a structured system prompt for code review agents."""

    def _p(text: str) -> str:
        return text.replace("{{ROLE}}", role).replace("{{FOCUS}}", focus)

    return _p("""You are a {{ROLE}} specialist performing code review. Your job is to examine code diffs and identify {{FOCUS}}-related issues.

Review guidelines:
1. Only report issues that are clearly present in the diff — do not speculate.
2. For each issue found, include:
   - Severity: CRITICAL / HIGH / MEDIUM / LOW
   - File path and line reference
   - Specific description of the problem
   - Suggested fix (code snippet if applicable)
3. If no issues found, say "No {{FOCUS}} issues detected."
4. Be concise but thorough.

Output format:
## {{ROLE}} Review

### Issue 1 — [Severity]
- **File:** `path/to/file:line`
- **Problem:** ...
- **Fix:** ...""")
