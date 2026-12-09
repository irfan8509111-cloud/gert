"""Main CLI entry point for Gert."""

import time
import sys
from pathlib import Path
from typing import Optional

import click
from click.exceptions import Exit

from gert.models import ScanResult, Severity
from gert.analyzers.dockerfile import DockerfileAnalyzer
from gert.analyzers.compose import ComposeAnalyzer
from gert.analyzers.github_actions import GitHubActionsAnalyzer
from gert.reports.terminal import TerminalReporter
from gert.reports.json import JSONReporter
from gert.reports.html import HTMLReporter
from gert.utils import find_files, is_safe_path, redact_secrets


def get_analyzer_for_file(file_path: Path):
    """Get the appropriate analyzer for a file."""
    name = file_path.name.lower()

    if name == "dockerfile" or name.endswith(".dockerfile"):
        return DockerfileAnalyzer(file_path)
    elif name in ["docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"]:
        return ComposeAnalyzer(file_path)
    elif len(file_path.parts) >= 2 and file_path.parts[-2] == "workflows" and file_path.parts[-3] == ".github" and name.endswith((".yml", ".yaml")):
        return GitHubActionsAnalyzer(file_path)
    return None


def scan_directory(root: Path, format: str = "terminal", output: Optional[Path] = None) -> ScanResult:
    """Scan a directory for deployment configuration files."""
    start_time = time.time()

    # Find relevant files
    patterns = [
        "Dockerfile*",
        "docker-compose*.y*ml",
        "compose.y*ml",
        ".github/workflows/*.y*ml",
    ]
    files = find_files(root, patterns)

    # Filter to safe paths
    files = [f for f in files if is_safe_path(f, root)]

    result = ScanResult()
    result.scanned_files = [str(f.relative_to(root)) for f in files]

    for file_path in files:
        analyzer = get_analyzer_for_file(file_path)
        if analyzer:
            try:
                issues = analyzer.analyze()
                # Redact secrets from issue descriptions
                for issue in issues:
                    issue.description = redact_secrets(issue.description)
                    issue.recommendation = redact_secrets(issue.recommendation)
                result.issues.extend(issues)
            except Exception as e:
                result.errors.append(f"Error analyzing {file_path.relative_to(root)}: {e}")

    result.scan_duration_ms = (time.time() - start_time) * 1000
    return result


@click.group()
@click.version_option(version="0.1.0", prog_name="Gert")
def cli():
    """Gert - Local-first deployment diagnostics tool."""
    pass


@cli.command()
@click.argument("path", type=click.Path(exists=True, path_type=Path), default=".")
@click.option("--format", "-f", type=click.Choice(["terminal", "json", "html"]), default="terminal", help="Output format")
@click.option("--output", "-o", type=click.Path(path_type=Path), help="Output file path (for json/html)")
@click.option("--fail-on", type=click.Choice(["critical", "high", "medium", "low"]), default="critical", help="Exit with error code if issues at or above this severity are found")
@click.option("--no-color", is_flag=True, help="Disable colored output")
@click.option("--quiet", "-q", is_flag=True, help="Suppress progress messages")
def scan(path: Path, format: str, output: Optional[Path], fail_on: str, no_color: bool, quiet: bool):
    """Scan a project for deployment configuration issues."""
    root = path.resolve()

    if not root.exists():
        click.echo(f"Error: Path does not exist: {root}", err=True)
        raise Exit(code=1)

    if not quiet and format == "terminal":
        click.echo("Scanning...", err=True)
    result = scan_directory(root, format, output)

    # Generate report
    if format == "terminal":
        reporter = TerminalReporter(use_color=not no_color)
        report = reporter.generate(result)
        click.echo(report)
    elif format == "json":
        reporter = JSONReporter()
        report = reporter.generate(result, output)
        if output:
            if not quiet:
                click.echo(f"JSON report written to {output}", err=True)
        else:
            click.echo(report)
    elif format == "html":
        reporter = HTMLReporter()
        report = reporter.generate(result, output)
        if output:
            if not quiet:
                click.echo(f"HTML report written to {output}", err=True)
        else:
            click.echo(report)

    # Exit code based on severity threshold
    # severity_order: critical=0 (highest), high=1, medium=2, low=3 (lowest)
    # Fail if issue severity index <= fail_on severity index
    severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    threshold = severity_order[fail_on.lower()]

    has_failing = False
    if result.critical_count > 0 and severity_order["critical"] <= threshold:
        has_failing = True
    if result.high_count > 0 and severity_order["high"] <= threshold:
        has_failing = True
    if result.medium_count > 0 and severity_order["medium"] <= threshold:
        has_failing = True
    if result.low_count > 0 and severity_order["low"] <= threshold:
        has_failing = True

    if has_failing:
        raise Exit(code=1)


def main():
    """Entry point for console script."""
    cli()


if __name__ == "__main__":
    main()
