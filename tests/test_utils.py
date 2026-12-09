"""Tests for utility functions."""

import pytest
from pathlib import Path
import tempfile

from gert.utils import find_files, is_safe_path, read_file_safely, redact_secrets, get_relative_path


class TestFindFiles:
    def test_find_files(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "Dockerfile").write_text("FROM python:3.11")
            (root / "docker-compose.yml").write_text("version: '3'")
            (root / "subdir").mkdir(parents=True)
            (root / "subdir" / "Dockerfile").write_text("FROM node:18")

            files = find_files(root, ["Dockerfile*", "docker-compose*.yml"])
            assert len(files) == 3


class TestIsSafePath:
    def test_safe_path(self):
        base = Path("/home/user/project")
        path = Path("/home/user/project/Dockerfile")
        assert is_safe_path(path, base) is True

    def test_unsafe_path(self):
        base = Path("/home/user/project")
        path = Path("/etc/passwd")
        assert is_safe_path(path, base) is False

    def test_path_traversal(self):
        base = Path("/home/user/project")
        path = Path("/home/user/project/../../etc/passwd")
        assert is_safe_path(path, base) is False


class TestReadFileSafely:
    def test_read_normal_file(self):
        with tempfile.NamedTemporaryFile(mode="w", delete=False) as f:
            f.write("test content")
            f.flush()
            content = read_file_safely(Path(f.name))
            assert content == "test content"

    def test_read_nonexistent_file(self):
        with pytest.raises(FileNotFoundError):
            read_file_safely(Path("/nonexistent/file"))


class TestRedactSecrets:
    def test_redact_password(self):
        text = "password: secret123"
        result = redact_secrets(text)
        assert "secret123" not in result
        assert "***REDACTED***" in result

    def test_redact_api_key(self):
        text = "api_key = 'abc123'"
        result = redact_secrets(text)
        assert "abc123" not in result
        assert "***REDACTED***" in result

    def test_redact_multiple(self):
        text = "password: pass123\ntoken: tok456"
        result = redact_secrets(text)
        assert result.count("***REDACTED***") == 2


class TestGetRelativePath:
    def test_relative_path(self):
        base = Path("/home/user/project")
        path = Path("/home/user/project/Dockerfile")
        assert get_relative_path(path, base) == "Dockerfile"

    def test_absolute_path_when_not_relative(self):
        base = Path("/home/user/project")
        path = Path("/etc/passwd")
        assert get_relative_path(path, base) == "/etc/passwd"
