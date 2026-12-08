"""envguard: Zero-dependency .env schema validator."""

from .parser import EnvEntry, EnvFile, SchemaRule, parse_env_file, parse_env_text
from .sync import render_redacted_example
from .validator import Issue, ValidationReport, validate_env, validate_files

__all__ = [
    "EnvEntry",
    "EnvFile",
    "Issue",
    "SchemaRule",
    "ValidationReport",
    "parse_env_file",
    "parse_env_text",
    "render_redacted_example",
    "validate_env",
    "validate_files",
]

__version__ = "0.1.0"
