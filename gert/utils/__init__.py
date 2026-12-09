"""Utility functions for Gert."""

import os
from pathlib import Path
from typing import List, Set


def find_files(root: Path, patterns: List[str]) -> List[Path]:
    """Find files matching patterns in root directory."""
    results = []
    for pattern in patterns:
        results.extend(root.rglob(pattern))
    return results


def is_safe_path(path: Path, base: Path) -> bool:
    """Check if path is within base directory (prevent path traversal)."""
    try:
        path.resolve().relative_to(base.resolve())
        return True
    except ValueError:
        return False


def read_file_safely(path: Path, max_size: int = 1024 * 1024) -> str:
    """Read file with size limit and safety checks."""
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    if path.stat().st_size > max_size:
        raise ValueError(f"File too large: {path} ({path.stat().st_size} bytes)")
    return path.read_text(encoding="utf-8", errors="replace")


def redact_secrets(text: str) -> str:
    """Redact common secret patterns from text."""
    import re
    patterns = [
        (r'(password|passwd|pwd)\s*[:=]\s*\S+', r'\1=***REDACTED***'),
        (r'(api[_-]?key|apikey)\s*[:=]\s*\S+', r'\1=***REDACTED***'),
        (r'(secret|token)\s*[:=]\s*\S+', r'\1=***REDACTED***'),
        (r'(authorization|bearer)\s*[:=]\s*\S+', r'\1=***REDACTED***'),
        (r'(\w+_KEY)\s*[:=]\s*\S+', r'\1=***REDACTED***'),
    ]
    result = text
    for pattern, replacement in patterns:
        result = re.sub(pattern, replacement, result, flags=re.IGNORECASE)
    return result


def get_relative_path(path: Path, base: Path) -> str:
    """Get relative path from base, or absolute if not relative."""
    try:
        return str(path.relative_to(base))
    except ValueError:
        return str(path)
