"""Block accidental exposure of secrets and private data before anything is committed or pushed.

Run by the Git pre-commit hook (scripts/install_hooks.sh), and can be run by hand:
    python scripts/check_secrets.py            # check files staged for commit
    python scripts/check_secrets.py --all      # check every file Git tracks
    python scripts/check_secrets.py --history  # also search the whole Git history

Fails (exit code 1) if it finds an API key, a .env file, the database, product photos,
password hashes or the course data folder.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

PATTERNS = {
    "OpenAI API key": re.compile(r"sk-(?:proj-|svcacct-|admin-)?[A-Za-z0-9_\-]{20,}"),
    "Portkey / generic API key assignment": re.compile(r"(?i)(?:api[_-]?key|secret|token)\s*[=:]\s*['\"]?(?!your-|<|\$\{|\"\"|''|$)[A-Za-z0-9_\-]{24,}"),
    "Bearer token": re.compile(r"Bearer\s+[A-Za-z0-9._\-]{20,}"),
    "Password hash": re.compile(r"pbkdf2_sha256\$[^$\s\"']{4,}\$[0-9a-f]{32,}"),
    "Private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
}
BLOCKED_PATHS = [
    (re.compile(r"(^|/)\.env($|\.)(?!example)"), ".env file"),
    (re.compile(r"\.(db|sqlite|sqlite3)$"), "database file"),
    (re.compile(r"(^|/)data/"), "course data folder"),
    (re.compile(r"(^|/)data\.zip$"), "course data pack"),
    (re.compile(r"(^|/)(node_modules|\.venv)/"), "dependency folder"),
]
SKIP_SCAN = {"scripts/check_secrets.py"}  # contains the patterns themselves


def git(*args: str) -> str:
    out = subprocess.run(["git", *args], capture_output=True, check=True).stdout
    return out.decode("utf-8", errors="ignore")


BINARY = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".pdf", ".woff", ".woff2"}


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else "--staged"
    files = git("ls-files") if mode in ("--all", "--history") else git("diff", "--cached", "--name-only", "--diff-filter=ACM")
    problems = []
    for f in [x for x in files.splitlines() if x]:
        for rx, what in BLOCKED_PATHS:
            if rx.search(f):
                problems.append(f"{f}: {what} must not be committed")
        if f in SKIP_SCAN or not Path(f).is_file() or Path(f).suffix.lower() in BINARY:
            continue
        try:
            text = (git("show", f":{f}") if mode == "--staged" else Path(f).read_text(errors="ignore"))
        except subprocess.CalledProcessError:
            text = Path(f).read_text(errors="ignore")
        for what, rx in PATTERNS.items():
            if rx.search(text):
                problems.append(f"{f}: possible {what}")
    if mode == "--history":
        log = git("log", "-p", "--all")
        for what, rx in PATTERNS.items():
            if rx.search(log.replace(Path("scripts/check_secrets.py").read_text(), "")):
                problems.append(f"Git history: possible {what}")
    if problems:
        print("BLOCKED: possible secrets or private files:\n  " + "\n  ".join(sorted(set(problems))))
        return 1
    print(f"OK: no API keys, password hashes, .env, database or data files found ({mode}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
