"""Integration tests for CLI."""

import pytest
from pathlib import Path
import tempfile
import json
from click.testing import CliRunner

from gert.cli.main import cli, scan_directory


class TestCLI:
    def test_version(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["--version"])
        assert result.exit_code == 0
        assert "Gert" in result.output

    def test_help(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "Gert" in result.output
        assert "scan" in result.output

    def test_scan_empty_directory(self, tmp_path):
        runner = CliRunner()
        result = runner.invoke(cli, ["scan", str(tmp_path), "--fail-on", "high"])
        assert result.exit_code == 0
        assert "No issues found" in result.output

    def test_scan_with_dockerfile(self, tmp_path):
        dockerfile = tmp_path / "Dockerfile"
        dockerfile.write_text("FROM python:latest\nRUN echo hello")
        runner = CliRunner()
        result = runner.invoke(cli, ["scan", str(tmp_path), "--fail-on", "high"])
        assert result.exit_code == 1  # Should fail due to issues
        assert "Unpinned base image" in result.output or "latest" in result.output

    def test_scan_json_format(self, tmp_path):
        dockerfile = tmp_path / "Dockerfile"
        dockerfile.write_text("FROM python:3.11")
        runner = CliRunner()
        result = runner.invoke(cli, ["scan", str(tmp_path), "--format", "json"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert "summary" in data
        assert "issues" in data

    def test_scan_html_format(self, tmp_path):
        dockerfile = tmp_path / "Dockerfile"
        dockerfile.write_text("FROM python:3.11")
        runner = CliRunner()
        result = runner.invoke(cli, ["scan", str(tmp_path), "--format", "html"])
        assert result.exit_code == 0
        assert "<!DOCTYPE html>" in result.output
        assert "Gert Scan Report" in result.output

    def test_scan_output_file(self, tmp_path):
        dockerfile = tmp_path / "Dockerfile"
        dockerfile.write_text("FROM python:3.11")
        output_file = tmp_path / "report.json"
        runner = CliRunner()
        result = runner.invoke(cli, ["scan", str(tmp_path), "--format", "json", "--output", str(output_file)])
        assert result.exit_code == 0
        assert output_file.exists()
        data = json.loads(output_file.read_text())
        assert data["summary"]["total_issues"] >= 0

    def test_fail_on_medium(self, tmp_path):
        dockerfile = tmp_path / "Dockerfile"
        dockerfile.write_text("FROM python:3.11\nUSER appuser")  # Missing healthcheck = medium
        runner = CliRunner()
        result = runner.invoke(cli, ["scan", str(tmp_path), "--fail-on", "medium"])
        assert result.exit_code == 1

    def test_fail_on_high_passes_for_medium(self, tmp_path):
        dockerfile = tmp_path / "Dockerfile"
        dockerfile.write_text("FROM python:3.11\nUSER appuser")  # Missing healthcheck = medium
        runner = CliRunner()
        result = runner.invoke(cli, ["scan", str(tmp_path), "--fail-on", "high"])
        assert result.exit_code == 0  # Medium is below high threshold
