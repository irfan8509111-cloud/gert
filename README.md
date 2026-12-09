# Gert

**Deployment diagnostics for people who ship.**

Gert is a local-first CLI that scans your project's Dockerfiles, Docker Compose files, and GitHub Actions workflows, then tells you what will break in production — before it does. Every finding comes with a severity, a file and line reference, the *reason it matters*, and a concrete fix.

No cloud. No account. No source code leaves your machine.

---

## Why Gert

Most deployment failures aren't caused by code. They're caused by configuration: a container that relies on root, an unversioned base image, a workflow that echoes a secret into the logs. These problems are invisible during development and expensive to debug once you're triggered deploying at 2am.

Gert catches them in a single scan and hands you a fix.

- **Local-first:** your code never leaves your machine.
- **Actionable:** every issue includes *why it matters* and *how to fix it*.
- **CI-ready:** exit codes let you gate pull requests on severity.
- **Three formats:** terminal, JSON, and standalone HTML.

---

## Installation

Gert requires **Python 3.10+**.

From source:

```bash
git clone https://github.com/irfan8509111-cloud/gert.git
cd gert
pip install .
```

Or run it straight from the repository without installing:

```bash
python3 -m gert --version
```

---

## Quick start

```bash
# Scan the current project
gert scan .

# Scan a specific directory
gert scan ./my-project

# Structured JSON for CI or tooling
gert scan . --format json

# A self-contained HTML report
gert scan . --format html --output report.html

# Fail the build if anything High or worse is found
gert scan . --fail-on high
```

---

## What Gert checks

### Dockerfile
- Runs as root (Security risk)
- Missing `HEALTHCHECK` (Reliability)
- Unpinned base image (Silent `latest`)
- Missing `WORKDIR` / `EXPOSE`
- `ADD` vs `COPY` (Transparency)

### Docker Compose
- Unpinned images
- Privileged mode (Security risk)
- Sensitive host mounts (`/etc`, `/proc`)
- Missing healthcheck/restart/resources
- Deprecated `version` field

### GitHub Actions
- Missing triggers
- Unpinned actions (not SHA)
- Secrets echoed in `run` commands
- Shell injection risks
- Missing permissions/timeouts

---

## Exit codes (for CI)

| Code | Meaning |
|------|---------|
| `0` | No issues at or above the `--fail-on` threshold. |
| `1` | At least one issue at or above the threshold. |

---

## Security & privacy

- Gert scans **locally**. It never uploads your code.
- **Secret redaction:** passwords, API keys, and tokens are masked in output.
- **Path traversal protection:** it will not read outside the scanned directory.
- **No execution:** scanned files are treated as untrusted text, never run.

---

## How to upload to GitHub

1. **Create the repo** on GitHub as `irfan8509111-cloud/gert`.
2. **On your machine** (in your `~/gert` folder):
   ```bash
   git init
   git remote add origin https://github.com/irfan8509111-cloud/gert.git
   git add .
   git commit -m "Initial commit: Gert MVP"
   git branch -M main
   git push -u origin main
   ```
   *(Enter your GitHub username + personal access token when prompted.)*

---

## License

MIT
