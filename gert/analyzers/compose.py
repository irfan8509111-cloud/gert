"""Docker Compose analyzer."""

from typing import List
from pathlib import Path
import yaml

from gert.analyzers import BaseAnalyzer
from gert.models import Issue, Severity


class ComposeAnalyzer(BaseAnalyzer):
    """Analyze Docker Compose files for issues."""

    def analyze(self) -> List[Issue]:
        issues = []

        try:
            data = yaml.safe_load(self.content)
        except yaml.YAMLError as e:
            issues.append(self._create_issue(
                title="Invalid YAML syntax",
                severity=Severity.CRITICAL,
                description=f"Failed to parse Docker Compose file: {e}",
                recommendation="Fix the YAML syntax error.",
                rule_id="compose-invalid-yaml",
            ))
            return issues

        if not data:
            issues.append(self._create_issue(
                title="Empty Compose file",
                severity=Severity.CRITICAL,
                description="The Docker Compose file is empty.",
                recommendation="Add service definitions to the Compose file.",
                rule_id="compose-empty",
            ))
            return issues

        if "services" not in data:
            issues.append(self._create_issue(
                title="Missing services section",
                severity=Severity.CRITICAL,
                description="No 'services' section found in Docker Compose file.",
                recommendation="Add a 'services' section with your service definitions.",
                rule_id="compose-missing-services",
            ))
            return issues

        services = data.get("services", {})
        for service_name, service_config in services.items():
            issues.extend(self._analyze_service(service_name, service_config, data))

        # Check for version (deprecated but still common)
        if "version" in data:
            issues.append(self._create_issue(
                title="Using deprecated 'version' field",
                severity=Severity.LOW,
                description="The 'version' field is deprecated in Docker Compose v2+. Compose v2 ignores it.",
                recommendation="Remove the 'version' field.",
                rule_id="compose-deprecated-version",
            ))

        return issues

    def _analyze_service(self, name: str, config: dict, full_config: dict) -> List[Issue]:
        issues = []

        # Check for image or build
        if "image" not in config and "build" not in config:
            issues.append(self._create_issue(
                title=f"Service '{name}' missing image or build",
                severity=Severity.CRITICAL,
                description="Service must have either 'image' or 'build' specified.",
                recommendation="Add 'image: your-image:tag' or 'build: ./path/to/dockerfile'.",
                rule_id="compose-service-missing-image",
            ))

        # Check for unpinned image
        if "image" in config:
            image = config["image"]
            if isinstance(image, str) and ":" not in image and "@" not in image:
                issues.append(self._create_issue(
                    title=f"Service '{name}' uses unpinned image",
                    severity=Severity.HIGH,
                    description=f"Image '{image}' has no tag or digest. Uses implicit 'latest'.",
                    recommendation=f"Pin the image: {image}:specific-tag",
                    rule_id="compose-unpinned-image",
                ))

        # Check for privileged mode
        if config.get("privileged", False):
            issues.append(self._create_issue(
                title=f"Service '{name}' runs in privileged mode",
                severity=Severity.CRITICAL,
                description="Privileged mode gives the container full access to the host. Major security risk.",
                recommendation="Remove 'privileged: true' unless absolutely necessary. Use specific capabilities instead.",
                rule_id="compose-privileged",
            ))

        # Check for host network mode
        if config.get("network_mode") == "host":
            issues.append(self._create_issue(
                title=f"Service '{name}' uses host network mode",
                severity=Severity.HIGH,
                description="Host network mode shares the host's network stack. Reduces isolation.",
                recommendation="Use bridge network mode (default) or define custom networks.",
                rule_id="compose-host-network",
            ))

        # Check for PID namespace sharing
        if config.get("pid") == "host":
            issues.append(self._create_issue(
                title=f"Service '{name}' shares host PID namespace",
                severity=Severity.HIGH,
                description="Sharing host PID namespace allows seeing all host processes. Security risk.",
                recommendation="Remove 'pid: host' unless absolutely necessary.",
                rule_id="compose-host-pid",
            ))

        # Check for volume mounts
        volumes = config.get("volumes", [])
        for vol in volumes:
            if isinstance(vol, str) and vol.startswith("/"):
                # Bind mount from host root - potential security issue
                if vol.startswith("/etc") or vol.startswith("/var/run") or vol.startswith("/proc") or vol.startswith("/sys"):
                    issues.append(self._create_issue(
                        title=f"Service '{name}' mounts sensitive host path",
                        severity=Severity.CRITICAL,
                        description=f"Mounting '{vol}' from host exposes sensitive system directories.",
                        recommendation="Avoid mounting sensitive host paths. Use named volumes or specific subdirectories.",
                        rule_id="compose-sensitive-mount",
                    ))

        # Check for environment file
        if "env_file" in config:
            env_files = config["env_file"]
            if isinstance(env_files, str):
                env_files = [env_files]
            for ef in env_files:
                issues.append(self._create_issue(
                    title=f"Service '{name}' uses env_file",
                    severity=Severity.MEDIUM,
                    description=f"Uses env_file: '{ef}'. Ensure this file is not committed to version control.",
                    recommendation="Add env_file to .gitignore. Consider using Docker secrets for sensitive values.",
                    rule_id="compose-env-file",
                    confidence=0.8,
                ))

        # Check for restart policy
        restart = config.get("restart", "no")
        if restart == "no":
            issues.append(self._create_issue(
                title=f"Service '{name}' has no restart policy",
                severity=Severity.LOW,
                description="Default restart policy is 'no'. Container won't restart on failure.",
                recommendation="Set 'restart: unless-stopped' or 'restart: on-failure' for production services.",
                rule_id="compose-no-restart-policy",
                confidence=0.7,
            ))

        # Check for missing healthcheck
        if "healthcheck" not in config:
            issues.append(self._create_issue(
                title=f"Service '{name}' missing healthcheck",
                severity=Severity.MEDIUM,
                description="No healthcheck defined. Docker Compose can't verify service health.",
                recommendation="Add a healthcheck configuration to the service.",
                rule_id="compose-missing-healthcheck",
                confidence=0.8,
            ))

        # Check for deploy resources (only in swarm mode)
        if "deploy" in config:
            deploy = config["deploy"]
            if "resources" not in deploy:
                issues.append(self._create_issue(
                    title=f"Service '{name}' missing resource limits",
                    severity=Severity.LOW,
                    description="No CPU/memory limits defined. Container can consume all host resources.",
                    recommendation="Add 'deploy.resources.limits' and 'deploy.resources.reservations'.",
                    rule_id="compose-missing-resources",
                    confidence=0.6,
                ))

        return issues
