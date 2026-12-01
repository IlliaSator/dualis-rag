"""DUALIS RAG ship helper.

Implements the Git protocol from TECHNICAL_SPECIFICATION.md §2.9:

    make ship MSG="feat(api): add SSE query endpoint" PATHS="src/... tests/..."

Contract:
  1. Current branch must start with ``agent/`` (unless ``--bootstrap``).
  2. ``PATHS`` must be non-empty and contain no forbidden files.
  3. Run ``make verify-fast``.
  4. Secret-scan staged files (best effort; skipped if gitleaks is absent).
  5. Reject any file larger than 5 MB.
  6. ``git add --`` only the given paths (never ``-A``/``.``).
  7. Validate the commit message against Conventional Commits.
  8. Commit.
  9. Fetch/rebase; re-run fast checks if rebase changed anything.
 10. Push.
 11. Compare remote SHA with local SHA.
 12. Print ``PUSH_OK sha=<sha> branch=<branch>`` or
     ``PUSH_FAILED stage=<stage> error=<code>``.

Exit codes: 0 ok, 10 checks, 11 secret, 12 push, 13 nothing to commit,
14 wrong branch.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from dataclasses import dataclass

AGENT_BRANCH_PREFIX = "agent/"
MAX_FILE_BYTES = 5 * 1024 * 1024

CONVENTIONAL_RE = re.compile(
    r"^(?P<type>feat|fix|test|docs|refactor|perf|build|ci|chore|security)"
    r"(?:\((?P<scope>[a-z0-9-]+)\))?"
    r": (?P<subject>.+)$"
)

FORBIDDEN_PATH_FRAGMENTS = (
    ".env",
    "node_modules/",
    ".venv/",
    "dist/",
    "build/",
    "secrets/",
    ".pem",
    ".key",
    ".bin",
    ".safetensors",
    ".gguf",
    ".dump",
    ".snapshot",
)
FORBIDDEN_EXACT = {".env"}
ALLOWED_EXACT = {".env.example"}
ALLOWED_PDF_PREFIX = "tests/fixtures/"


@dataclass
class ShipError(Exception):
    stage: str
    code: int

    def __str__(self) -> str:  # pragma: no cover - trivial
        return f"{self.stage}:{self.code}"


def parse_paths(raw: str) -> list[str]:
    """Split a comma/space separated PATHS value into a clean list."""
    parts = re.split(r"[,\s]+", raw.strip())
    return [p for p in parts if p]


def is_forbidden_path(path: str) -> bool:
    """Return True if the path must never be committed."""
    normalized = path.replace("\\", "/")
    if normalized.startswith("./"):
        normalized = normalized[2:]
    if normalized in ALLOWED_EXACT:
        return False
    if normalized in FORBIDDEN_EXACT:
        return True
    if normalized.endswith(".pdf") and not normalized.startswith(ALLOWED_PDF_PREFIX):
        return True
    return any(frag in normalized for frag in FORBIDDEN_PATH_FRAGMENTS)


def is_valid_conventional_commit(message: str) -> bool:
    """Validate a Conventional Commits subject line (<=72 chars, no period)."""
    first = message.splitlines()[0] if message.strip() else ""
    match = CONVENTIONAL_RE.match(first)
    if not match:
        return False
    subject = match.group("subject")
    if len(first) > 72:
        return False
    return not subject.endswith(".")


def _run(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True, **kwargs)  # type: ignore[arg-type]


def _current_branch() -> str:
    return _run(["git", "branch", "--show-current"]).stdout.strip()


def _remote_sha(branch: str) -> str:
    out = _run(["git", "ls-remote", "--heads", "origin", branch]).stdout
    for line in out.splitlines():
        return line.split()[0]
    return ""


def _local_sha() -> str:
    return _run(["git", "rev-parse", "HEAD"]).stdout.strip()


def _verify_fast() -> None:
    result = _run(["make", "verify-fast"])
    if result.returncode != 0:
        sys.stderr.write(result.stdout + result.stderr)
        raise ShipError("checks", 10)


def _secret_scan() -> None:
    if _run(["git", "rev-parse", "--is-inside-work-tree"]).returncode != 0:
        return
    result = _run(["gitleaks", "protect", "--staged", "--redact"])
    if result.returncode == 127:  # command not found
        return
    if result.returncode != 0:
        sys.stderr.write(result.stdout + result.stderr)
        raise ShipError("secret", 11)


def _check_sizes(paths: list[str]) -> None:
    import os

    for path in paths:
        if os.path.isfile(path) and os.path.getsize(path) > MAX_FILE_BYTES:
            raise ShipError(f"size:{path}", 11)


def ship(message: str, paths: list[str], bootstrap: bool = False) -> int:
    branch = _current_branch()
    if not bootstrap and not branch.startswith(AGENT_BRANCH_PREFIX):
        raise ShipError("branch", 14)
    if not paths:
        raise ShipError("paths", 13)
    for path in paths:
        if is_forbidden_path(path):
            raise ShipError(f"forbidden:{path}", 11)
    if not is_valid_conventional_commit(message):
        raise ShipError("message", 10)

    _verify_fast()
    _secret_scan()
    _check_sizes(paths)

    _run(["git", "add", "--", *paths])
    staged = _run(["git", "diff", "--cached", "--name-only"]).stdout.strip()
    if not staged:
        raise ShipError("nothing", 13)

    _run(["git", "commit", "-m", message])

    _run(["git", "fetch", "origin"])
    remote_ref = f"origin/{branch}"
    if _run(["git", "ls-remote", "--exit-code", "--heads", "origin", branch]).returncode == 0:
        _run(["git", "rebase", remote_ref])
        _verify_fast()

    push = _run(["git", "push", "-u", "origin", branch])
    if push.returncode != 0:
        sys.stderr.write(push.stdout + push.stderr)
        raise ShipError("push", 12)

    local = _local_sha()
    remote = _remote_sha(branch)
    if local != remote:
        raise ShipError("sha-mismatch", 12)
    print(f"PUSH_OK sha={local} branch={branch}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="agent_ship", description="Ship a green increment")
    parser.add_argument("--msg", required=True, help="Conventional Commit message")
    parser.add_argument("--paths", required=True, help="Comma/space separated paths")
    parser.add_argument("--bootstrap", action="store_true", help="Allow non-agent branch")
    args = parser.parse_args(argv)
    try:
        return ship(args.msg, parse_paths(args.paths), bootstrap=args.bootstrap)
    except ShipError as err:
        print(f"PUSH_FAILED stage={err.stage} error={err.code}")
        return err.code


if __name__ == "__main__":
    sys.exit(main())
