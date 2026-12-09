"""Tests for GitHub Actions analyzer."""

import pytest
from pathlib import Path
import tempfile

from gert.analyzers.github_actions import GitHubActionsAnalyzer
from gert.models import Severity


def create_workflow(content: str) -> GitHubActionsAnalyzer:
    with tempfile.NamedTemporaryFile(mode="w", suffix=".yml", delete=False, dir="/tmp") as f:
        f.write(content)
        f.flush()
        # Create the .github/workflows directory structure
        workflow_path = Path(f.name)
        github_dir = workflow_path.parent / ".github" / "workflows"
        github_dir.mkdir(parents=True, exist_ok=True)
        final_path = github_dir / workflow_path.name
        workflow_path.rename(final_path)
        return GitHubActionsAnalyzer(final_path)


class TestGitHubActionsAnalyzer:
    def test_invalid_yaml(self):
        analyzer = create_workflow("invalid: [}")
        issues = analyzer.analyze()
        assert any(i.rule_id == "gha-invalid-yaml" for i in issues)

    def test_empty_file(self):
        analyzer = create_workflow("")
        issues = analyzer.analyze()
        assert any(i.rule_id == "gha-empty" for i in issues)

    def test_missing_name(self):
        analyzer = create_workflow("on: [push]\njobs:\n  test:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo hello")
        issues = analyzer.analyze()
        assert any(i.rule_id == "gha-missing-name" for i in issues)

    def test_missing_trigger(self):
        analyzer = create_workflow("name: Test\njobs:\n  test:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo hello")
        issues = analyzer.analyze()
        assert any(i.rule_id == "gha-missing-trigger" for i in issues)

    def test_push_all_branches(self):
        analyzer = create_workflow("""
name: Test
on:
  push:
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - run: echo hello
""")
        issues = analyzer.analyze()
        assert any(i.rule_id == "gha-push-all-branches" for i in issues)

    def test_push_specific_branches(self):
        analyzer = create_workflow("""
name: Test
on:
  push:
    branches: [main]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - run: echo hello
""")
        issues = analyzer.analyze()
        assert not any(i.rule_id == "gha-push-all-branches" for i in issues)

    def test_no_jobs(self):
        analyzer = create_workflow("name: Test\non: [push]")
        issues = analyzer.analyze()
        assert any(i.rule_id == "gha-no-jobs" for i in issues)

    def test_job_missing_runs_on(self):
        analyzer = create_workflow("""
name: Test
on: [push]
jobs:
  test:
    steps:
      - run: echo hello
""")
        issues = analyzer.analyze()
        assert any(i.rule_id == "gha-missing-runs-on" for i in issues)

    def test_job_missing_timeout(self):
        analyzer = create_workflow("""
name: Test
on: [push]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - run: echo hello
""")
        issues = analyzer.analyze()
        assert any(i.rule_id == "gha-missing-timeout" for i in issues)

    def test_action_not_pinned(self):
        analyzer = create_workflow("""
name: Test
on: [push]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
""")
        issues = analyzer.analyze()
        assert any(i.rule_id == "gha-unpinned-action" for i in issues)

    def test_action_pinned_to_sha(self):
        analyzer = create_workflow("""
name: Test
on: [push]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683
""")
        issues = analyzer.analyze()
        assert not any(i.rule_id == "gha-unpinned-action" for i in issues)

    def test_secret_in_run(self):
        analyzer = create_workflow("""
name: Test
on: [push]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - run: echo ${{ secrets.MY_SECRET }}
""")
        issues = analyzer.analyze()
        assert any(i.rule_id == "gha-secret-in-run" for i in issues)

    def test_missing_permissions(self):
        analyzer = create_workflow("""
name: Test
on: [push]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - run: echo hello
""")
        issues = analyzer.analyze()
        assert any(i.rule_id == "gha-missing-permissions" for i in issues)
