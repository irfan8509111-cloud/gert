"""Analyzers for different deployment configuration files."""

from abc import ABC, abstractmethod
from typing import List, Optional
from pathlib import Path

from gert.models import Issue, Severity


class BaseAnalyzer(ABC):
    """Base class for file analyzers."""

    def __init__(self, file_path: Path):
        self.file_path = file_path
        self.content = file_path.read_text(encoding="utf-8", errors="replace")
        self.lines = self.content.splitlines()

    @abstractmethod
    def analyze(self) -> List[Issue]:
        """Analyze the file and return issues."""
        pass

    def _create_issue(
        self,
        title: str,
        severity: Severity,
        line_number: Optional[int] = None,
        description: str = "",
        recommendation: str = "",
        confidence: float = 1.0,
        rule_id: str = "",
    ) -> Issue:
        """Helper to create an issue with common fields."""
        return Issue(
            title=title,
            severity=severity,
            file_path=str(self.file_path),
            line_number=line_number,
            description=description,
            recommendation=recommendation,
            confidence=confidence,
            rule_id=rule_id,
            analyzer=self.__class__.__name__,
        )

    def _find_line(self, pattern: str, start: int = 0) -> Optional[int]:
        """Find line number containing pattern (1-indexed)."""
        import re
        for i, line in enumerate(self.lines[start:], start=start + 1):
            if re.search(pattern, line, re.IGNORECASE):
                return i
        return None

    def _find_all_lines(self, pattern: str) -> List[int]:
        """Find all line numbers containing pattern (1-indexed)."""
        import re
        return [
            i + 1
            for i, line in enumerate(self.lines)
            if re.search(pattern, line, re.IGNORECASE)
        ]
