"""Data models for Gert diagnostics."""

from enum import Enum
from dataclasses import dataclass, field
from typing import Optional, List
from pathlib import Path


class Severity(str, Enum):
    """Issue severity levels."""
    CRITICAL = "Critical"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


@dataclass
class Issue:
    """A single diagnostic issue."""
    title: str
    severity: Severity
    file_path: str
    line_number: Optional[int] = None
    column: Optional[int] = None
    description: str = ""
    recommendation: str = ""
    confidence: float = 1.0
    rule_id: str = ""
    analyzer: str = ""

    def __post_init__(self):
        if not self.rule_id:
            self.rule_id = self.title.lower().replace(" ", "-").replace(":", "")


@dataclass
class ScanResult:
    """Result of scanning a project."""
    issues: List[Issue] = field(default_factory=list)
    scanned_files: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    scan_duration_ms: float = 0.0

    @property
    def critical_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == Severity.CRITICAL)

    @property
    def high_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == Severity.HIGH)

    @property
    def medium_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == Severity.MEDIUM)

    @property
    def low_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == Severity.LOW)

    @property
    def total_count(self) -> int:
        return len(self.issues)

    def issues_by_severity(self, severity: Severity) -> List[Issue]:
        return [i for i in self.issues if i.severity == severity]

    def issues_by_file(self, file_path: str) -> List[Issue]:
        return [i for i in self.issues if i.file_path == file_path]
