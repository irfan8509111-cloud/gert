"""Tests for Docker Compose analyzer."""

import pytest
from pathlib import Path
import tempfile

from gert.analyzers.compose import ComposeAnalyzer
from gert.models import Severity


def create_compose(content: str) -> ComposeAnalyzer:
    with tempfile.NamedTemporaryFile(mode="w", suffix="docker-compose.yml", delete=False) as f:
        f.write(content)
        f.flush()
        return ComposeAnalyzer(Path(f.name))


class TestComposeAnalyzer:
    def test_invalid_yaml(self):
        analyzer = create_compose("invalid: [}")
        issues = analyzer.analyze()
        assert any(i.rule_id == "compose-invalid-yaml" for i in issues)

    def test_empty_file(self):
        analyzer = create_compose("")
        issues = analyzer.analyze()
        assert any(i.rule_id == "compose-empty" for i in issues)

    def test_missing_services(self):
        analyzer = create_compose("version: '3'\nnetworks: {}")
        issues = analyzer.analyze()
        assert any(i.rule_id == "compose-missing-services" for i in issues)

    def test_service_missing_image(self):
        analyzer = create_compose("""
services:
  web:
    build: .
""")
        issues = analyzer.analyze()
        # Should not error - has build
        assert not any(i.rule_id == "compose-service-missing-image" for i in issues)

    def test_service_no_image_or_build(self):
        analyzer = create_compose("""
services:
  web:
    ports:
      - "8080:80"
""")
        issues = analyzer.analyze()
        assert any(i.rule_id == "compose-service-missing-image" for i in issues)

    def test_unpinned_image(self):
        analyzer = create_compose("""
services:
  web:
    image: nginx
""")
        issues = analyzer.analyze()
        assert any(i.rule_id == "compose-unpinned-image" for i in issues)

    def test_pinned_image(self):
        analyzer = create_compose("""
services:
  web:
    image: nginx:1.24
""")
        issues = analyzer.analyze()
        assert not any(i.rule_id == "compose-unpinned-image" for i in issues)

    def test_privileged_mode(self):
        analyzer = create_compose("""
services:
  web:
    image: nginx:1.24
    privileged: true
""")
        issues = analyzer.analyze()
        assert any(i.rule_id == "compose-privileged" for i in issues)

    def test_host_network(self):
        analyzer = create_compose("""
services:
  web:
    image: nginx:1.24
    network_mode: host
""")
        issues = analyzer.analyze()
        assert any(i.rule_id == "compose-host-network" for i in issues)

    def test_sensitive_mount(self):
        analyzer = create_compose("""
services:
  web:
    image: nginx:1.24
    volumes:
      - /etc:/host/etc
""")
        issues = analyzer.analyze()
        assert any(i.rule_id == "compose-sensitive-mount" for i in issues)

    def test_env_file_warning(self):
        analyzer = create_compose("""
services:
  web:
    image: nginx:1.24
    env_file: .env
""")
        issues = analyzer.analyze()
        assert any(i.rule_id == "compose-env-file" for i in issues)

    def test_no_restart_policy(self):
        analyzer = create_compose("""
services:
  web:
    image: nginx:1.24
""")
        issues = analyzer.analyze()
        assert any(i.rule_id == "compose-no-restart-policy" for i in issues)

    def test_missing_healthcheck(self):
        analyzer = create_compose("""
services:
  web:
    image: nginx:1.24
""")
        issues = analyzer.analyze()
        assert any(i.rule_id == "compose-missing-healthcheck" for i in issues)

    def test_deprecated_version(self):
        analyzer = create_compose("version: '3.8'\nservices:\n  web:\n    image: nginx:1.24")
        issues = analyzer.analyze()
        assert any(i.rule_id == "compose-deprecated-version" for i in issues)
