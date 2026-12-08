"""Generate a safe, redacted .env.example from a .env file."""

from __future__ import annotations

from typing import List

from .parser import KEY_PATTERN

SENSITIVE_TOKENS = ("SECRET", "TOKEN", "KEY", "PASSWORD", "PASS", "PRIVATE", "CREDENTIAL")


def _placeholder_for(key: str, value: str) -> str:
    upper = key.upper()
    if any(token in upper for token in SENSITIVE_TOKENS):
        return "your-secret-here"
    if not value.strip():
        return ""
    return f"your-{key.lower().replace('_', '-')}"


def render_redacted_example(env_text: str) -> str:
    """Convert .env text into a redacted .env.example preserving comments and blank lines."""
    output_lines: List[str] = []
    for raw_line in env_text.splitlines():
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            output_lines.append(raw_line)
            continue

        match = KEY_PATTERN.match(stripped)
        if not match:
            output_lines.append(raw_line)
            continue

        key, raw_value = match.group(1), match.group(2)
        placeholder = _placeholder_for(key, raw_value)
        output_lines.append(f"{key}={placeholder}")

    return "\n".join(output_lines) + ("\n" if env_text.endswith("\n") or output_lines else "")
