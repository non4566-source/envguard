"""Validation engine comparing .env against .env.example."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import re
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

from .parser import EnvFile, parse_env_file

BOOL_VALUES = frozenset({"true", "false", "1", "0", "yes", "no"})
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@dataclass(frozen=True)
class Issue:
    """A single validation error or warning."""

    code: str
    severity: str  # "error" or "warning"
    message: str
    key: Optional[str] = None
    line_number: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "code": self.code,
            "severity": self.severity,
            "key": self.key,
            "line_number": self.line_number,
            "message": self.message,
        }


@dataclass
class ValidationReport:
    """Aggregated result of validating a .env file."""

    issues: List[Issue] = field(default_factory=list)
    checked_keys: int = 0

    @property
    def errors(self) -> List[Issue]:
        return [i for i in self.issues if i.severity == "error"]

    @property
    def warnings(self) -> List[Issue]:
        return [i for i in self.issues if i.severity == "warning"]

    @property
    def ok(self) -> bool:
        return len(self.errors) == 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "ok": self.ok,
            "checked_keys": self.checked_keys,
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
            "issues": [issue.to_dict() for issue in self.issues],
        }


def _validate_type(value: str, value_type: str) -> bool:
    if value_type == "int":
        try:
            int(value)
            return True
        except ValueError:
            return False
    if value_type == "float":
        try:
            float(value)
            return True
        except ValueError:
            return False
    if value_type == "bool":
        return value.lower() in BOOL_VALUES
    if value_type == "url":
        parsed = urlparse(value)
        return bool(parsed.scheme and parsed.netloc)
    if value_type == "email":
        return bool(EMAIL_PATTERN.match(value))
    return True


def validate_env(
    env: EnvFile,
    example: EnvFile,
    *,
    strict: bool = False,
) -> ValidationReport:
    """Validate parsed .env entries against parsed .env.example schema."""
    report = ValidationReport(checked_keys=len(example.entries))

    # Syntax errors
    for line_no, msg in example.parse_errors:
        report.issues.append(
            Issue(code="SYNTAX_ERROR", severity="error", line_number=line_no, message=f"Template {msg}")
        )
    for line_no, msg in env.parse_errors:
        report.issues.append(
            Issue(code="SYNTAX_ERROR", severity="error", line_number=line_no, message=f".env {msg}")
        )

    # Duplicate keys
    for key, first_line, dup_line in env.duplicates:
        report.issues.append(
            Issue(
                code="DUPLICATE_KEY",
                severity="error",
                key=key,
                line_number=dup_line,
                message=f"Duplicate key '{key}' in .env (first defined at line {first_line}).",
            )
        )
    for key, first_line, dup_line in example.duplicates:
        report.issues.append(
            Issue(
                code="DUPLICATE_TEMPLATE_KEY",
                severity="warning",
                key=key,
                line_number=dup_line,
                message=f"Duplicate key '{key}' in template (first defined at line {first_line}).",
            )
        )

    # Validate each key defined in .env.example
    for key in example.ordered_keys:
        tmpl_entry = example.entries[key]
        rule = tmpl_entry.rule

        for bad_dir in rule.invalid_directives:
            report.issues.append(
                Issue(
                    code="INVALID_DIRECTIVE",
                    severity="warning",
                    key=key,
                    line_number=tmpl_entry.line_number,
                    message=f"Ignored invalid schema directive '{bad_dir}' on '{key}'.",
                )
            )

        is_required = rule.required if rule.required is not None else True

        if key not in env.entries:
            if is_required:
                report.issues.append(
                    Issue(
                        code="MISSING_KEY",
                        severity="error",
                        key=key,
                        message=f"Missing required key '{key}' (defined in template line {tmpl_entry.line_number}).",
                    )
                )
            continue

        actual_entry = env.entries[key]
        val = actual_entry.value

        if not val:
            if is_required:
                report.issues.append(
                    Issue(
                        code="EMPTY_VALUE",
                        severity="error",
                        key=key,
                        line_number=actual_entry.line_number,
                        message=f"Required key '{key}' has an empty value.",
                    )
                )
            continue

        if rule.value_type and not _validate_type(val, rule.value_type):
            report.issues.append(
                Issue(
                    code="TYPE_MISMATCH",
                    severity="error",
                    key=key,
                    line_number=actual_entry.line_number,
                    message=f"Key '{key}' expects type '{rule.value_type}', got '{val}'.",
                )
            )

        if rule.regex and not re.search(rule.regex, val):
            report.issues.append(
                Issue(
                    code="REGEX_MISMATCH",
                    severity="error",
                    key=key,
                    line_number=actual_entry.line_number,
                    message=f"Key '{key}' value does not match pattern '{rule.regex}'.",
                )
            )

    # Check extra keys in .env not present in .env.example
    for key in env.ordered_keys:
        if key not in example.entries:
            entry = env.entries[key]
            report.issues.append(
                Issue(
                    code="EXTRA_KEY",
                    severity="error" if strict else "warning",
                    key=key,
                    line_number=entry.line_number,
                    message=f"Key '{key}' exists in .env but is not documented in template.",
                )
            )

    return report


def validate_files(
    env_path: Path,
    example_path: Path,
    *,
    strict: bool = False,
) -> ValidationReport:
    """Load and validate .env and .env.example from disk."""
    env = parse_env_file(env_path)
    example = parse_env_file(example_path)
    return validate_env(env, example, strict=strict)
