"""Tests for data models."""

import pytest
from gert.models import Issue, ScanResult, Severity


class TestSeverity:
    def test_severity_values(self):
        assert Severity.CRITICAL.value == "Critical"
        assert Severity.HIGH.value == "High"
        assert Severity.MEDIUM.value == "Medium"
        assert Severity.LOW.value == "Low"


class TestIssue:
    def test_issue_creation(self):
        issue = Issue(
            title="Test Issue",
            severity=Severity.HIGH,
            file_path="/test/Dockerfile",
            line_number=10,
            description="Test description",
            recommendation="Test recommendation",
        )
        assert issue.title == "Test Issue"
        assert issue.severity == Severity.HIGH
        assert issue.file_path == "/test/Dockerfile"
        assert issue.line_number == 10
        assert issue.confidence == 1.0

    def test_issue_auto_rule_id(self):
        issue = Issue(
            title="Missing HEALTHCHECK",
            severity=Severity.MEDIUM,
            file_path="/test/Dockerfile",
        )
        assert issue.rule_id == "missing-healthcheck"


class TestScanResult:
    def test_empty_result(self):
        result = ScanResult()
        assert result.total_count == 0
        assert result.critical_count == 0
        assert result.high_count == 0
        assert result.medium_count == 0
        assert result.low_count == 0

    def test_severity_counts(self):
        result = ScanResult(issues=[
            Issue(title="Critical", severity=Severity.CRITICAL, file_path="test"),
            Issue(title="High", severity=Severity.HIGH, file_path="test"),
            Issue(title="Medium", severity=Severity.MEDIUM, file_path="test"),
            Issue(title="Low", severity=Severity.LOW, file_path="test"),
        ])
        assert result.critical_count == 1
        assert result.high_count == 1
        assert result.medium_count == 1
        assert result.low_count == 1
        assert result.total_count == 4

    def test_filter_by_severity(self):
        result = ScanResult(issues=[
            Issue(title="Critical", severity=Severity.CRITICAL, file_path="test"),
            Issue(title="High", severity=Severity.HIGH, file_path="test"),
        ])
        critical = result.issues_by_severity(Severity.CRITICAL)
        assert len(critical) == 1
        assert critical[0].title == "Critical"

    def test_filter_by_file(self):
        result = ScanResult(issues=[
            Issue(title="Issue 1", severity=Severity.HIGH, file_path="Dockerfile"),
            Issue(title="Issue 2", severity=Severity.MEDIUM, file_path="docker-compose.yml"),
        ])
        dockerfile_issues = result.issues_by_file("Dockerfile")
        assert len(dockerfile_issues) == 1
        assert dockerfile_issues[0].title == "Issue 1"
