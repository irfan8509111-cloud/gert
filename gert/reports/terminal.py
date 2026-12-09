"""Terminal report generator using ANSI colors."""

import sys
from gert.models import ScanResult, Issue, Severity


class TerminalReporter:
    """Generate colored terminal output using ANSI codes."""

    # ANSI color codes
    RESET = "\033[0m"
    BOLD = "\033[1m"
    UNDERLINE = "\033[4m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    DIM = "\033[2m"

    SEVERITY_COLORS = {
        Severity.CRITICAL: BOLD + RED,
        Severity.HIGH: RED,
        Severity.MEDIUM: YELLOW,
        Severity.LOW: BLUE,
    }

    SEVERITY_ICONS = {
        Severity.CRITICAL: "✗",
        Severity.HIGH: "✗",
        Severity.MEDIUM: "⚠",
        Severity.LOW: "ℹ",
    }

    def __init__(self, use_color: bool = None):
        if use_color is None:
            self.use_color = sys.stdout.isatty()
        else:
            self.use_color = use_color

    def _color(self, text: str, color: str) -> str:
        if self.use_color:
            return f"{color}{text}{self.RESET}"
        return text

    def generate(self, result: ScanResult, output_path: str = None) -> str:
        lines = []

        def add(line: str = ""):
            lines.append(line)

        # Header
        add()
        header = f"{self.BOLD}Gert Scan Results{self.RESET}\nScanned {len(result.scanned_files)} files • {result.total_count} issues found"
        add(self._color("╭" + "─" * 60 + "╮", self.BLUE))
        add(self._color("│ ", self.BLUE) + self._color("Gert Scan Results", self.BOLD + self.BLUE) + self._color(" " * (58 - 26) + " │", self.BLUE))
        add(self._color("│ ", self.BLUE) + f"Scanned {len(result.scanned_files)} files • {result.total_count} issues found" + " " * (58 - len(f"Scanned {len(result.scanned_files)} files • {result.total_count} issues found")) + self._color(" │", self.BLUE))
        add(self._color("╰" + "─" * 60 + "╯", self.BLUE))
        add()

        if result.total_count == 0:
            add(self._color("✓ No issues found!", self.GREEN))
            add()
            return "\n".join(lines)

        # Summary table
        add(self._color("Issue Summary:", self.BOLD))
        add()
        for severity in [Severity.CRITICAL, Severity.HIGH, Severity.MEDIUM, Severity.LOW]:
            count = getattr(result, f"{severity.value.lower()}_count")
            if count > 0:
                color = self.SEVERITY_COLORS[severity]
                icon = self.SEVERITY_ICONS[severity]
                add(f"  {self._color(icon, color)} {self._color(severity.value.ljust(10), color)} {count}")
        add()

        # Issues grouped by file
        files_with_issues = {}
        for issue in result.issues:
            if issue.file_path not in files_with_issues:
                files_with_issues[issue.file_path] = []
            files_with_issues[issue.file_path].append(issue)

        for file_path, issues in files_with_issues.items():
            add(self._color(self._color(file_path, self.BOLD + self.UNDERLINE), self.CYAN))
            add()

            for issue in issues:
                color = self.SEVERITY_COLORS[issue.severity]
                icon = self.SEVERITY_ICONS[issue.severity]

                location = ""
                if issue.line_number:
                    location = f":{issue.line_number}"
                    if issue.column:
                        location += f":{issue.column}"

                # Issue header
                add(f"  {self._color(icon, color)} {self._color(issue.severity.value, color)} {issue.title} {self._color(f'({file_path}{location})', self.DIM)}")
                add(f"    {self._color('Rule:', self.DIM)} {issue.rule_id}")

                if issue.description:
                    add(f"    {self._color('Why:', self.DIM)} {issue.description}")

                if issue.recommendation:
                    add(f"    {self._color('Fix:', self.GREEN)} {issue.recommendation}")

                if issue.confidence < 1.0:
                    add(f"    {self._color(f'Confidence: {issue.confidence:.0%}', self.DIM)}")

                add()

        # Errors
        if result.errors:
            add(self._color("Errors:", self.BOLD + self.RED))
            for error in result.errors:
                add(f"  {self._color('✗', self.RED)} {error}")
            add()

        # Footer
        add(self._color(f"Scan completed in {result.scan_duration_ms:.1f}ms", self.DIM))

        return "\n".join(lines)
