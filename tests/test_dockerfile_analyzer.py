"""Tests for Dockerfile analyzer."""

import pytest
from pathlib import Path
import tempfile

from gert.analyzers.dockerfile import DockerfileAnalyzer
from gert.models import Severity


def create_dockerfile(content: str) -> DockerfileAnalyzer:
    with tempfile.NamedTemporaryFile(mode="w", suffix="Dockerfile", delete=False) as f:
        f.write(content)
        f.flush()
        return DockerfileAnalyzer(Path(f.name))


class TestDockerfileAnalyzer:
    def test_missing_from(self):
        analyzer = create_dockerfile("RUN echo hello")
        issues = analyzer.analyze()
        assert any(i.rule_id == "dockerfile-missing-from" for i in issues)

    def test_has_from(self):
        analyzer = create_dockerfile("FROM python:3.11\nRUN echo hello")
        issues = analyzer.analyze()
        assert not any(i.rule_id == "dockerfile-missing-from" for i in issues)

    def test_runs_as_root(self):
        analyzer = create_dockerfile("FROM python:3.11\nRUN echo hello")
        issues = analyzer.analyze()
        assert any(i.rule_id == "dockerfile-runs-as-root" for i in issues)

    def test_not_root_with_user(self):
        analyzer = create_dockerfile("FROM python:3.11\nUSER appuser\nRUN echo hello")
        issues = analyzer.analyze()
        assert not any(i.rule_id == "dockerfile-runs-as-root" for i in issues)

    def test_missing_healthcheck(self):
        analyzer = create_dockerfile("FROM python:3.11")
        issues = analyzer.analyze()
        assert any(i.rule_id == "dockerfile-missing-healthcheck" for i in issues)

    def test_has_healthcheck(self):
        analyzer = create_dockerfile("FROM python:3.11\nHEALTHCHECK CMD curl -f http://localhost/ || exit 1")
        issues = analyzer.analyze()
        assert not any(i.rule_id == "dockerfile-missing-healthcheck" for i in issues)

    def test_prefer_copy_over_add(self):
        analyzer = create_dockerfile("FROM python:3.11\nADD . /app")
        issues = analyzer.analyze()
        assert any(i.rule_id == "dockerfile-prefer-copy" for i in issues)

    def test_unpinned_base_image(self):
        analyzer = create_dockerfile("FROM python\nRUN echo hello")
        issues = analyzer.analyze()
        assert any(i.rule_id == "dockerfile-unpinned-base-image" for i in issues)

    def test_pinned_base_image(self):
        analyzer = create_dockerfile("FROM python:3.11-slim\nRUN echo hello")
        issues = analyzer.analyze()
        assert not any(i.rule_id == "dockerfile-unpinned-base-image" for i in issues)

    def test_explicit_latest_tag(self):
        analyzer = create_dockerfile("FROM python:latest\nRUN echo hello")
        issues = analyzer.analyze()
        assert any(i.rule_id == "dockerfile-explicit-latest" for i in issues)

    def test_user_root_explicit(self):
        analyzer = create_dockerfile("FROM python:3.11\nUSER root")
        issues = analyzer.analyze()
        assert any(i.rule_id == "dockerfile-user-root" for i in issues)

    def test_missing_workdir(self):
        analyzer = create_dockerfile("FROM python:3.11")
        issues = analyzer.analyze()
        assert any(i.rule_id == "dockerfile-missing-workdir" for i in issues)

    def test_missing_expose(self):
        analyzer = create_dockerfile("FROM python:3.11")
        issues = analyzer.analyze()
        assert any(i.rule_id == "dockerfile-missing-expose" for i in issues)
