"""JSON report generator."""

import json
from dataclasses import asdict
from pathlib import Path

from gert.models import ScanResult, Issue, Severity


class JSONReporter:
    """Generate JSON report."""

    def generate(self, result: ScanResult, output_path: Path = None) -> str:
        def issue_to_dict(issue: Issue) -> dict:
            d = asdict(issue)
            d["severity"] = issue.severity.value
            return d

        data = {
            "summary": {
                "total_issues": result.total_count,
                "critical": result.critical_count,
                "high": result.high_count,
                "medium": result.medium_count,
                "low": result.low_count,
                "scanned_files": len(result.scanned_files),
                "scan_duration_ms": result.scan_duration_ms,
            },
            "issues": [issue_to_dict(i) for i in result.issues],
            "errors": result.errors,
            "scanned_files": result.scanned_files,
        }

        json_str = json.dumps(data, indent=2)

        if output_path:
            output_path.write_text(json_str)

        return json_str
