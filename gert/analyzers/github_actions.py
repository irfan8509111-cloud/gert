"""GitHub Actions workflow analyzer."""

from typing import List
from pathlib import Path
import yaml
import re

from gert.analyzers import BaseAnalyzer
from gert.models import Issue, Severity


class GitHubActionsAnalyzer(BaseAnalyzer):
    """Analyze GitHub Actions workflow files for issues."""

    def analyze(self) -> List[Issue]:
        issues = []

        try:
            data = yaml.safe_load(self.content)
        except yaml.YAMLError as e:
            issues.append(self._create_issue(
                title="Invalid YAML syntax",
                severity=Severity.CRITICAL,
                description=f"Failed to parse GitHub Actions workflow: {e}",
                recommendation="Fix the YAML syntax error.",
                rule_id="gha-invalid-yaml",
            ))
            return issues

        if not data:
            issues.append(self._create_issue(
                title="Empty workflow file",
                severity=Severity.CRITICAL,
                description="The workflow file is empty.",
                recommendation="Add workflow configuration.",
                rule_id="gha-empty",
            ))
            return issues

        # Check for name
        if "name" not in data:
            issues.append(self._create_issue(
                title="Missing workflow name",
                severity=Severity.LOW,
                description="Workflow has no 'name' field. Hard to identify in UI.",
                recommendation="Add a descriptive 'name' field.",
                rule_id="gha-missing-name",
            ))

        # Check triggers
        issues.extend(self._check_triggers(data))

        # Check jobs
        jobs = data.get("jobs", {})
        if not jobs:
            issues.append(self._create_issue(
                title="No jobs defined",
                severity=Severity.CRITICAL,
                description="Workflow has no jobs. It won't do anything.",
                recommendation="Add at least one job under 'jobs'.",
                rule_id="gha-no-jobs",
            ))

        for job_name, job_config in jobs.items():
            issues.extend(self._analyze_job(job_name, job_config))

        # Check for permissions
        if "permissions" not in data:
            issues.append(self._create_issue(
                title="Missing workflow permissions",
                severity=Severity.MEDIUM,
                description="No explicit 'permissions' set. Defaults to read-all for GITHUB_TOKEN.",
                recommendation="Add 'permissions: {}' for least privilege, or specify required permissions.",
                rule_id="gha-missing-permissions",
            ))

        return issues

    def _check_triggers(self, data: dict) -> List[Issue]:
        issues = []
        # PyYAML parses unquoted `on:` as boolean True per YAML 1.1
        on_config = data["on"] if "on" in data else data.get(True, {})

        if not on_config:
            issues.append(self._create_issue(
                title="Missing 'on' trigger",
                severity=Severity.CRITICAL,
                description="Workflow has no trigger. It will never run.",
                recommendation="Add an 'on' section with triggers (push, pull_request, schedule, etc.).",
                rule_id="gha-missing-trigger",
            ))
            return issues

        # Handle different trigger formats
        # on: push (string)
        # on: [push, pull_request] (list)
        # on: {push: {branches: [main]}} (dict)
        if isinstance(on_config, str):
            # Single trigger as string, no branch filtering possible
            if on_config == "push":
                issues.append(self._create_issue(
                    title="Push trigger runs on all branches",
                    severity=Severity.MEDIUM,
                    description="Push trigger without branch filter runs on every branch push.",
                    recommendation="Use object syntax with branches filter: on: push: branches: [main]",
                    rule_id="gha-push-all-branches",
                ))
        elif isinstance(on_config, list):
            # List of triggers
            if "push" in on_config:
                issues.append(self._create_issue(
                    title="Push trigger runs on all branches",
                    severity=Severity.MEDIUM,
                    description="Push trigger without branch filter runs on every branch push.",
                    recommendation="Use object syntax with branches filter.",
                    rule_id="gha-push-all-branches",
                ))
        elif isinstance(on_config, dict):
            # Dict with detailed config
            # Check for push without branch filter
            if "push" in on_config:
                push_config = on_config["push"]
                if push_config is None or (isinstance(push_config, dict) and "branches" not in push_config):
                    issues.append(self._create_issue(
                        title="Push trigger runs on all branches",
                        severity=Severity.MEDIUM,
                        description="Push trigger without branch filter runs on every branch push.",
                        recommendation="Add 'branches: [main]' or specific branches to limit runs.",
                        rule_id="gha-push-all-branches",
                    ))

            # Check for pull_request without branch filter
            if "pull_request" in on_config:
                pr_config = on_config["pull_request"]
                if pr_config is None or (isinstance(pr_config, dict) and "branches" not in pr_config):
                    issues.append(self._create_issue(
                        title="Pull request trigger runs on all branches",
                        severity=Severity.LOW,
                        description="PR trigger without branch filter runs for PRs to any branch.",
                        recommendation="Add 'branches: [main]' to limit to target branches.",
                        rule_id="gha-pr-all-branches",
                    ))

        return issues

    def _analyze_job(self, job_name: str, config: dict) -> List[Issue]:
        issues = []

        # Check for runs-on
        if "runs-on" not in config:
            issues.append(self._create_issue(
                title=f"Job '{job_name}' missing 'runs-on'",
                severity=Severity.CRITICAL,
                description="Job must specify 'runs-on' to define the runner.",
                recommendation="Add 'runs-on: ubuntu-latest' or appropriate runner.",
                rule_id="gha-missing-runs-on",
            ))

        # Check for timeout
        if "timeout-minutes" not in config:
            issues.append(self._create_issue(
                title=f"Job '{job_name}' missing timeout",
                severity=Severity.MEDIUM,
                description="No timeout set. Job can run indefinitely (max 6 hours).",
                recommendation="Add 'timeout-minutes: 30' or appropriate limit.",
                rule_id="gha-missing-timeout",
            ))

        # Check permissions at job level
        if "permissions" not in config:
            issues.append(self._create_issue(
                title=f"Job '{job_name}' missing permissions",
                severity=Severity.LOW,
                description="Job has no explicit permissions. Inherits from workflow or defaults.",
                recommendation="Add 'permissions: {}' for least privilege.",
                rule_id="gha-job-missing-permissions",
            ))

        # Check steps
        steps = config.get("steps", [])
        if not steps:
            issues.append(self._create_issue(
                title=f"Job '{job_name}' has no steps",
                severity=Severity.CRITICAL,
                description="Job has no steps to execute.",
                recommendation="Add steps under the job.",
                rule_id="gha-no-steps",
            ))

        uses_actions = set()
        for i, step in enumerate(steps):
            issues.extend(self._analyze_step(job_name, step, i, uses_actions))

        return issues

    def _analyze_step(self, job_name: str, step: dict, index: int, uses_actions: set) -> List[Issue]:
        issues = []

        # Check for uses (action)
        if "uses" in step:
            uses = step["uses"]
            if "@" in uses:
                action, version = uses.split("@", 1)
                if version in uses_actions:
                    issues.append(self._create_issue(
                        title=f"Job '{job_name}' step {index+1}: Duplicate action '{action}'",
                        severity=Severity.LOW,
                        description=f"Same action used multiple times in this job.",
                        recommendation="Consider consolidating or using a composite action.",
                        rule_id="gha-duplicate-action",
                    ))
                uses_actions.add(version)

                # Check for unpinned action (no commit SHA)
                if not re.match(r"^[a-f0-9]{40}$", version) and not re.match(r"^v?\d+\.\d+\.\d+$", version):
                    if version not in ["main", "master"]:
                        issues.append(self._create_issue(
                            title=f"Job '{job_name}' step {index+1}: Action not pinned to SHA",
                            severity=Severity.HIGH,
                            description=f"Action '{uses}' uses movable tag '{version}'. Can change unexpectedly.",
                            recommendation=f"Pin to commit SHA, e.g., {action}@sha1234567890abcdef...",
                            rule_id="gha-unpinned-action",
                        ))

        # Check for run with secrets in plain text
        if "run" in step:
            run_cmd = step["run"]
            if "${{" in run_cmd and ("secret" in run_cmd.lower() or "password" in run_cmd.lower() or "token" in run_cmd.lower()):
                issues.append(self._create_issue(
                    title=f"Job '{job_name}' step {index+1}: Potential secret in run command",
                    severity=Severity.CRITICAL,
                    description="Secrets may be exposed in shell command and appear in logs.",
                    recommendation="Use environment variables for secrets: env: MY_SECRET: ${{ secrets.MY_SECRET }}",
                    rule_id="gha-secret-in-run",
                ))

        # Check for shell injection risk
        if "run" in step and "env" in step:
            env = step["env"]
            for key, value in env.items():
                if isinstance(value, str) and "${{" in value and "github.event" in value:
                    issues.append(self._create_issue(
                        title=f"Job '{job_name}' step {index+1}: Potential shell injection via untrusted input",
                        severity=Severity.HIGH,
                        description=f"Environment variable '{key}' uses github.event data which may be attacker-controlled.",
                        recommendation="Validate/sanitize github.event data before using in shell commands.",
                        rule_id="gha-shell-injection",
                    ))

        return issues
