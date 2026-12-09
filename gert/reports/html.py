"""HTML report generator."""

from pathlib import Path

from gert.models import ScanResult, Issue, Severity


class HTMLReporter:
    """Generate HTML report."""

    def generate(self, result: ScanResult, output_path: Path = None) -> str:
        html = self._generate_html(result)

        if output_path:
            output_path.write_text(html)

        return html

    def _generate_html(self, result: ScanResult) -> str:
        issues_by_file = {}
        for issue in result.issues:
            if issue.file_path not in issues_by_file:
                issues_by_file[issue.file_path] = []
            issues_by_file[issue.file_path].append(issue)

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Gert Scan Report</title>
    <style>
        * {{ box-sizing: border-box; }}
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.6; color: #1f2937; max-width: 1000px; margin: 0 auto; padding: 20px; background: #f9fafb; }}
        .container {{ background: white; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); padding: 32px; }}
        h1 {{ color: #111827; margin-top: 0; }}
        .summary {{ display: flex; gap: 16px; flex-wrap: wrap; margin-bottom: 24px; }}
        .stat {{ background: #f3f4f6; padding: 16px 24px; border-radius: 6px; min-width: 100px; text-align: center; }}
        .stat-value {{ font-size: 28px; font-weight: 700; }}
        .stat-label {{ font-size: 14px; color: #6b7280; text-transform: uppercase; }}
        .stat.critical .stat-value {{ color: #dc2626; }}
        .stat.high .stat-value {{ color: #ef4444; }}
        .stat.medium .stat-value {{ color: #f59e0b; }}
        .stat.low .stat-value {{ color: #3b82f6; }}
        .stat.ok .stat-value {{ color: #16a34a; }}
        .file-section {{ margin-bottom: 32px; }}
        .file-header {{ background: #f3f4f6; padding: 12px 16px; border-radius: 6px 6px 0 0; font-weight: 600; font-family: monospace; font-size: 14px; }}
        .issue {{ border: 1px solid #e5e7eb; border-radius: 0 0 6px 6px; margin-top: -1px; overflow: hidden; }}
        .issue-header {{ display: flex; align-items: center; gap: 12px; padding: 12px 16px; background: #fafafa; }}
        .issue-severity {{ display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px; border-radius: 4px; font-size: 12px; font-weight: 600; text-transform: uppercase; }}
        .issue-title {{ font-weight: 600; flex: 1; }}
        .issue-location {{ font-family: monospace; font-size: 12px; color: #6b7280; }}
        .issue-body {{ padding: 12px 16px; }}
        .issue-field {{ margin-bottom: 8px; }}
        .issue-field:last-child {{ margin-bottom: 0; }}
        .issue-field-label {{ font-weight: 600; font-size: 13px; color: #374151; }}
        .issue-field-value {{ margin-top: 4px; color: #4b5563; }}
        .confidence {{ font-size: 12px; color: #6b7280; }}
        .error {{ color: #dc2626; padding: 12px; background: #fef2f2; border-radius: 6px; margin-bottom: 8px; }}
        .footer {{ margin-top: 32px; padding-top: 16px; border-top: 1px solid #e5e7eb; color: #6b7280; font-size: 14px; }}
        .severity-CRITICAL {{ background: #fef2f2; color: #dc2626; }}
        .severity-HIGH {{ background: #fef2f2; color: #ef4444; }}
        .severity-MEDIUM {{ background: #fffbeb; color: #f59e0b; }}
        .severity-LOW {{ background: #eff6ff; color: #3b82f6; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Gert Scan Report</h1>
        <div class="summary">
            <div class="stat critical">
                <div class="stat-value">{result.critical_count}</div>
                <div class="stat-label">Critical</div>
            </div>
            <div class="stat high">
                <div class="stat-value">{result.high_count}</div>
                <div class="stat-label">High</div>
            </div>
            <div class="stat medium">
                <div class="stat-value">{result.medium_count}</div>
                <div class="stat-label">Medium</div>
            </div>
            <div class="stat low">
                <div class="stat-value">{result.low_count}</div>
                <div class="stat-label">Low</div>
            </div>
            <div class="stat ok">
                <div class="stat-value">{len(result.scanned_files)}</div>
                <div class="stat-label">Files Scanned</div>
            </div>
        </div>

        {"".join(self._render_file_section(file_path, issues) for file_path, issues in issues_by_file.items())}

        {self._render_errors(result.errors)}

        <div class="footer">
            Scan completed in {result.scan_duration_ms:.1f}ms • Gert v0.1.0
        </div>
    </div>
</body>
</html>"""
        return html

    def _render_file_section(self, file_path: str, issues: list) -> str:
        issues_html = ""
        for issue in issues:
            severity_class = f"severity-{issue.severity.value.upper()}"
            location = ""
            if issue.line_number:
                location = f":{issue.line_number}"
                if issue.column:
                    location += f":{issue.column}"

            issues_html += f"""
            <div class="issue">
                <div class="issue-header">
                    <span class="issue-severity {severity_class}">{issue.severity.value}</span>
                    <span class="issue-title">{issue.title}</span>
                    <span class="issue-location">{file_path}{location}</span>
                </div>
                <div class="issue-body">
                    <div class="issue-field">
                        <div class="issue-field-label">Rule ID</div>
                        <div class="issue-field-value">{issue.rule_id}</div>
                    </div>
                    {f'<div class="issue-field"><div class="issue-field-label">Why it matters</div><div class="issue-field-value">{issue.description}</div></div>' if issue.description else ''}
                    {f'<div class="issue-field"><div class="issue-field-label">Recommended fix</div><div class="issue-field-value">{issue.recommendation}</div></div>' if issue.recommendation else ''}
                    {f'<div class="confidence">Confidence: {issue.confidence:.0%}</div>' if issue.confidence < 1.0 else ''}
                </div>
            </div>"""

        return f"""
        <div class="file-section">
            <div class="file-header">{file_path}</div>
            {issues_html}
        </div>"""

    def _render_errors(self, errors: list) -> str:
        if not errors:
            return ""
        errors_html = "".join(f'<div class="error">✗ {error}</div>' for error in errors)
        return f'<div class="file-section"><div class="file-header">Errors</div>{errors_html}</div>'
