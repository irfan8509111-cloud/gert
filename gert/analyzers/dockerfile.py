"""Dockerfile analyzer with built-in parsing."""

from typing import List, Optional
from pathlib import Path
import re

from gert.analyzers import BaseAnalyzer
from gert.models import Issue, Severity


class DockerfileAnalyzer(BaseAnalyzer):
    """Analyze Dockerfile for common issues."""

    def analyze(self) -> List[Issue]:
        issues = []

        # Check for FROM instruction
        if not self._has_from():
            issues.append(self._create_issue(
                title="Missing FROM instruction",
                severity=Severity.CRITICAL,
                description="Dockerfile must start with a FROM instruction specifying the base image.",
                recommendation="Add a FROM instruction at the top of your Dockerfile (e.g., FROM python:3.11-slim).",
                rule_id="dockerfile-missing-from",
            ))

        # Check for running as root
        issues.extend(self._check_root_user())

        # Check for HEALTHCHECK
        issues.extend(self._check_healthcheck())

        # Check for COPY vs ADD
        issues.extend(self._check_add_vs_copy())

        # Check for pinned base image
        issues.extend(self._check_pinned_base_image())

        # Check for USER instruction
        issues.extend(self._check_user_instruction())

        # Check for WORKDIR
        issues.extend(self._check_workdir())

        # Check for exposed ports documentation
        issues.extend(self._check_expose())

        # Check for latest tag
        issues.extend(self._check_latest_tag())

        return issues

    def _has_from(self) -> bool:
        return any(line.strip().upper().startswith("FROM ") for line in self.lines)

    def _check_root_user(self) -> List[Issue]:
        issues = []
        has_user = any(line.strip().upper().startswith("USER ") for line in self.lines)
        if not has_user:
            from_line_num = self._find_line(r"^FROM ")
            issues.append(self._create_issue(
                title="Container runs as root",
                severity=Severity.HIGH,
                line_number=from_line_num,
                description="No USER instruction found. Container will run as root, which is a security risk.",
                recommendation="Add a non-root user and switch to it: RUN useradd -m appuser && USER appuser",
                rule_id="dockerfile-runs-as-root",
            ))
        return issues

    def _check_healthcheck(self) -> List[Issue]:
        issues = []
        if not any(line.strip().upper().startswith("HEALTHCHECK ") for line in self.lines):
            issues.append(self._create_issue(
                title="Missing HEALTHCHECK",
                severity=Severity.MEDIUM,
                description="No HEALTHCHECK instruction found. Docker won't know if the container is healthy.",
                recommendation="Add a HEALTHCHECK instruction, e.g., HEALTHCHECK CMD curl -f http://localhost/ || exit 1",
                rule_id="dockerfile-missing-healthcheck",
                confidence=0.9,
            ))
        return issues

    def _check_add_vs_copy(self) -> List[Issue]:
        issues = []
        for i, line in enumerate(self.lines, 1):
            if line.strip().upper().startswith("ADD "):
                issues.append(self._create_issue(
                    title="Prefer COPY over ADD",
                    severity=Severity.LOW,
                    line_number=i,
                    description="ADD has extra functionality (URL fetching, tar extraction) that can be unexpected. COPY is more transparent.",
                    recommendation="Use COPY instead of ADD unless you specifically need ADD's features.",
                    rule_id="dockerfile-prefer-copy",
                ))
        return issues

    def _check_pinned_base_image(self) -> List[Issue]:
        issues = []
        for i, line in enumerate(self.lines, 1):
            if line.strip().upper().startswith("FROM "):
                parts = line.split()
                if len(parts) >= 2:
                    image = parts[1]
                    # Check if it has a tag or digest
                    if ":" not in image and "@" not in image:
                        issues.append(self._create_issue(
                            title="Unpinned base image tag",
                            severity=Severity.HIGH,
                            line_number=i,
                            description=f"Base image '{image}' uses implicit 'latest' tag. This can cause unexpected changes.",
                            recommendation=f"Pin the image to a specific tag or digest, e.g., {image}:3.11-slim",
                            rule_id="dockerfile-unpinned-base-image",
                        ))
        return issues

    def _check_user_instruction(self) -> List[Issue]:
        issues = []
        user_lines = [i for i, line in enumerate(self.lines, 1) if line.strip().upper().startswith("USER ")]
        if user_lines:
            last_user_line = user_lines[-1]
            user_parts = self.lines[last_user_line - 1].split()
            if len(user_parts) >= 2 and user_parts[1].lower() == "root":
                issues.append(self._create_issue(
                    title="USER set to root",
                    severity=Severity.HIGH,
                    line_number=last_user_line,
                    description="Explicitly setting USER to root defeats the purpose of non-root user.",
                    recommendation="Switch to a non-root user instead.",
                    rule_id="dockerfile-user-root",
                ))
        return issues

    def _check_workdir(self) -> List[Issue]:
        issues = []
        if not any(line.strip().upper().startswith("WORKDIR ") for line in self.lines):
            issues.append(self._create_issue(
                title="Missing WORKDIR",
                severity=Severity.LOW,
                description="No WORKDIR instruction. Working directory defaults to / which can cause permission issues.",
                recommendation="Add WORKDIR /app (or your preferred directory) to set a clear working directory.",
                rule_id="dockerfile-missing-workdir",
            ))
        return issues

    def _check_expose(self) -> List[Issue]:
        issues = []
        if not any(line.strip().upper().startswith("EXPOSE ") for line in self.lines):
            issues.append(self._create_issue(
                title="Missing EXPOSE documentation",
                severity=Severity.LOW,
                description="No EXPOSE instruction to document which ports the container listens on.",
                recommendation="Add EXPOSE <port> to document expected ports (doesn't actually publish them).",
                rule_id="dockerfile-missing-expose",
                confidence=0.7,
            ))
        return issues

    def _check_latest_tag(self) -> List[Issue]:
        issues = []
        for i, line in enumerate(self.lines, 1):
            if line.strip().upper().startswith("FROM ") and ":latest" in line.lower():
                issues.append(self._create_issue(
                    title="Using 'latest' tag explicitly",
                    severity=Severity.MEDIUM,
                    line_number=i,
                    description="Explicit 'latest' tag has the same problems as implicit latest - it can change unexpectedly.",
                    recommendation="Pin to a specific version tag or digest.",
                    rule_id="dockerfile-explicit-latest",
                ))
        return issues
