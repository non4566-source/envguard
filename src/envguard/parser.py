"""Parser for .env files and inline schema annotations."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import re
from typing import Dict, List, Optional, Tuple

KEY_PATTERN = re.compile(r"^(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$")
DIRECTIVE_TYPE_PATTERN = re.compile(r"@type:([A-Za-z0-9_-]+)")
DIRECTIVE_REGEX_PATTERN = re.compile(r"@regex:(\S+)")

SUPPORTED_TYPES = frozenset({"int", "float", "bool", "url", "email"})


@dataclass(frozen=True)
class SchemaRule:
    """Validation directives attached to a key in .env.example."""

    required: Optional[bool] = None
    value_type: Optional[str] = None
    regex: Optional[str] = None
    invalid_directives: Tuple[str, ...] = ()


@dataclass(frozen=True)
class EnvEntry:
    """A single key-value entry parsed from a .env file."""

    key: str
    value: str
    line_number: int
    raw_line: str
    rule: SchemaRule = field(default_factory=SchemaRule)


@dataclass
class EnvFile:
    """Parsed representation of a .env or .env.example file."""

    entries: Dict[str, EnvEntry] = field(default_factory=dict)
    duplicates: List[Tuple[str, int, int]] = field(default_factory=list)
    parse_errors: List[Tuple[int, str]] = field(default_factory=list)
    ordered_keys: List[str] = field(default_factory=list)


def _strip_inline_comment(raw_value: str) -> str:
    """Strip unquoted trailing inline comments starting with #."""
    for idx, ch in enumerate(raw_value):
        if ch == "#" and (idx == 0 or raw_value[idx - 1].isspace()):
            return raw_value[:idx].rstrip()
    return raw_value.rstrip()


def _parse_value(raw_value: str) -> str:
    """Parse single-quoted, double-quoted, or unquoted .env values."""
    stripped = raw_value.strip()
    if not stripped:
        return ""

    if stripped[0] in ("'", '"'):
        quote = stripped[0]
        chars: List[str] = []
        escaped = False
        for idx in range(1, len(stripped)):
            ch = stripped[idx]
            if quote == '"' and escaped:
                escape_map = {"n": "\n", "r": "\r", "t": "\t", '"': '"', "\\": "\\"}
                chars.append(escape_map.get(ch, ch))
                escaped = False
                continue
            if quote == '"' and ch == "\\":
                escaped = True
                continue
            if ch == quote:
                return "".join(chars)
            chars.append(ch)
        # Unclosed quote: fall back to content after opening quote
        return "".join(chars)

    return _strip_inline_comment(stripped)


def _parse_directives(comment_lines: List[str]) -> SchemaRule:
    """Extract @required, @optional, @type:..., and @regex:... from preceding comments."""
    required: Optional[bool] = None
    value_type: Optional[str] = None
    regex: Optional[str] = None
    invalid: List[str] = []

    for line in comment_lines:
        body = line.lstrip("#").strip()
        if "@required" in body:
            required = True
        if "@optional" in body:
            required = False

        type_match = DIRECTIVE_TYPE_PATTERN.search(body)
        if type_match:
            candidate = type_match.group(1).lower()
            if candidate in SUPPORTED_TYPES:
                value_type = candidate
            else:
                invalid.append(f"@type:{candidate}")

        regex_match = DIRECTIVE_REGEX_PATTERN.search(body)
        if regex_match:
            pattern_str = regex_match.group(1)
            try:
                re.compile(pattern_str)
                regex = pattern_str
            except re.error:
                invalid.append(f"@regex:{pattern_str}")

    return SchemaRule(
        required=required,
        value_type=value_type,
        regex=regex,
        invalid_directives=tuple(invalid),
    )


def parse_env_text(text: str) -> EnvFile:
    """Parse .env formatted text into an EnvFile."""
    env_file = EnvFile()
    pending_comments: List[str] = []

    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped:
            pending_comments.clear()
            continue

        if stripped.startswith("#"):
            pending_comments.append(stripped)
            continue

        match = KEY_PATTERN.match(stripped)
        if not match:
            env_file.parse_errors.append((line_no, f"Malformed line: {stripped}"))
            pending_comments.clear()
            continue

        key, raw_value = match.group(1), match.group(2)
        value = _parse_value(raw_value)
        rule = _parse_directives(pending_comments)
        pending_comments.clear()

        if key in env_file.entries:
            first_line = env_file.entries[key].line_number
            env_file.duplicates.append((key, first_line, line_no))
        else:
            env_file.ordered_keys.append(key)

        env_file.entries[key] = EnvEntry(
            key=key,
            value=value,
            line_number=line_no,
            raw_line=raw_line,
            rule=rule,
        )

    return env_file


def parse_env_file(path: Path) -> EnvFile:
    """Read and parse a .env file from disk."""
    return parse_env_text(path.read_text(encoding="utf-8"))
