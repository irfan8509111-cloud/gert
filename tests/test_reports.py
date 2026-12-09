"""Tests for report generators."""

import pytest
from pathlib import Path

from gert.models import ScanResult, Issue, Severity
from gert.reports import TerminalReporter, JSONReporter, HTMLReporter


def create_test_result() -> ScanResult:
    return ScanResult(
        issues=[
            Issue(
                title="Missing HEALTHCHECK",
                severity=Severity.MEDIUM,
                file_path="Dockerfile",
                line_number=5,
                description="No healthcheck defined",
                recommendation="Add HEALTHCHECK",
                rule_id="dockerfile-missing-healthcheck",
            ),
            Issue(
                title="Running as root",
                severity=Severity.HIGH,
                file_path="Dockerfile",
                line_number=1,
                description="No USER instruction",
                recommendation="Add USER appuser",
                rule_id="dockerfile-runs-as-root",
            ),
            Issue(
                title="Unpinned image",
                severity=Severity.HIGH,
                file_path="docker-compose.yml",
                line_number=3,
                description="Image uses latest tag",
                recommendation="Pin to specific version",
                rule_id="compose-unpinned-image",
            ),
        ],
        scanned_files=["Dockerfile", "docker-compose.yml"],
        scan_duration_ms=150.5,
    )


class TestTerminalReporter:
    def test_generate(self):
        result = create_test_result()
        reporter = TerminalReporter()
        output = reporter.generate(result)
        assert "Gert Scan Results" in output
        assert "Missing HEALTHCHECK" in output
        assert "Running as root" in output
        assert "docker-compose.yml" in output


class TestJSONReporter:
    def test_generate(self):
        result = create_test_result()
        reporter = JSONReporter()
        output = reporter.generate(result)
        import json
        data = json.loads(output)
        assert data["summary"]["total_issues"] == 3
        assert data["summary"]["critical"] == 0
        assert data["summary"]["high"] == 2
        assert data["summary"]["medium"] == 1
        assert data["summary"]["low"] == 0
        assert len(data["issues"]) == 3
        assert data["issues"][0]["title"] == "Missing HEALTHCHECK"

    def test_generate_to_file(self, tmp_path):
        result = create_test_result()
        reporter = JSONReporter()
        output_file = tmp_path / "report.json"
        reporter.generate(result, output_file)
        assert output_file.exists()
        import json
        data = json.loads(output_file.read_text())
        assert data["summary"]["total_issues"] == 3


class TestHTMLReporter:
    def test_generate(self):
        result = create_test_result()
        reporter = HTMLReporter()
        output = reporter.generate(result)
        assert "<!DOCTYPE html>" in output
        assert "Gert Scan Report" in output
        assert "Missing HEALTHCHECK" in output
        assert "docker-compose.yml" in output
        assert "severity-MEDIUM" in output
        assert "severity-HIGH" in output

    def test_generate_to_file(self, tmp_path):
        result = create_test_result()
        reporter = HTMLReporter()
        output_file = tmp_path / "report.html"
        reporter.generate(result, output_file)
        assert output_file.exists()
        content = output_file.read_text()
        assert "Gert Scan Report" in content
