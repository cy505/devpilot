"""Security review agent — checks for vulnerabilities in code diffs."""
from .base import AgentBase, create_system_prompt

SECURITY_SYSTEM_PROMPT = create_system_prompt(
    "Security",
    "security vulnerabilities"
) + """
Focus areas:
- SQL Injection: string concatenation in queries, unescaped user input in SQL
- XSS: unsanitized HTML output, innerHTML usage, missing escaping
- Sensitive data exposure: hardcoded API keys, tokens, passwords in code
- Path traversal: unsanitized file paths from user input
- Command injection: exec(), eval(), subprocess with user-supplied strings
- Insecure deserialization: pickle.loads(), yaml.load() with unsafe input
- Missing authentication/authorization checks on new endpoints
- Weak cryptography: MD5, SHA1 for passwords, hardcoded salts

For each finding, explain the attack vector and provide a secure alternative.
"""


class SecurityAgent(AgentBase):
    """Agent specialized in identifying security vulnerabilities."""

    def __init__(self, model: str | None = None):
        super().__init__(
            name="SecurityReviewer",
            system_prompt=SECURITY_SYSTEM_PROMPT,
            model=model,
        )
