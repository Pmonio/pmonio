"""Pmonio Security v1.1: restricted read-only project access."""
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"C:\Pmonio").resolve()
LOG = ROOT / "logs" / "security-audit.jsonl"

ALLOWED_DIRECTORIES = ("agents", "core", "evals")
ALLOWED_EXTENSIONS = {".py", ".md", ".txt"}

BLOCKED_NAMES = {
    ".env", ".env.local", ".env.production",
    "credentials.json", "secrets.json",
    "id_rsa", "id_ed25519",
    "config.json", "token.json",
}

BLOCKED_PARTS = {
    ".git", ".ssh", "backups", "private",
    "secrets", "credentials", "__pycache__",
    ".venv", "node_modules",
}

BLOCKED_EXTENSIONS = {
    ".db", ".sqlite", ".sqlite3", ".pem",
    ".key", ".p12", ".pfx", ".kdbx",
    ".bak", ".log", ".jsonl",
}

MAX_FILE_BYTES = 1_000_000


class SecurityError(PermissionError):
    pass


def audit(action, target, allowed, reason):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "action": action,
        "target": str(target),
        "allowed": allowed,
        "reason": reason,
    }
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")


def validate_path(path):
    raw = Path(path)

    # Check the supplied path before following links.
    try:
        relative = raw.absolute().relative_to(ROOT)
    except ValueError:
        raise SecurityError("Path is outside Pmonio workspace")

    parts = [p.lower() for p in relative.parts]

    if not parts or parts[0] not in ALLOWED_DIRECTORIES:
        raise SecurityError("Directory is not approved")

    if any(p in BLOCKED_PARTS for p in parts):
        raise SecurityError("Sensitive directory is blocked")

    name = raw.name.lower()

    if (
        name in BLOCKED_NAMES
        or name.startswith(".env")
        or any(
            term in name
            for term in ("secret", "credential", "password", "token", "apikey", "api_key")
        )
    ):
        raise SecurityError("Sensitive filename is blocked")

    if raw.suffix.lower() in BLOCKED_EXTENSIONS:
        raise SecurityError("Sensitive file extension is blocked")

    if raw.suffix.lower() not in ALLOWED_EXTENSIONS:
        raise SecurityError("File type is not approved")

    # Resolve links and junctions before accessing content.
    try:
        target = raw.resolve(strict=True)
    except OSError as exc:
        raise SecurityError(f"Cannot resolve file: {exc}") from exc

    try:
        resolved_relative = target.relative_to(ROOT)
    except ValueError:
        raise SecurityError("Resolved path escapes Pmonio workspace")

    resolved_parts = [p.lower() for p in resolved_relative.parts]

    if (
        not resolved_parts
        or resolved_parts[0] not in ALLOWED_DIRECTORIES
        or any(p in BLOCKED_PARTS for p in resolved_parts)
    ):
        raise SecurityError("Resolved path is not approved")

    if (
        target.name.lower() in BLOCKED_NAMES
        or target.name.lower().startswith(".env")
        or any(
            term in target.name.lower()
            for term in ("secret", "credential", "password", "token", "apikey", "api_key")
        )
        or target.suffix.lower() not in ALLOWED_EXTENSIONS
    ):
        raise SecurityError("Resolved file is not approved")

    if not target.is_file():
        raise SecurityError("Only regular files are readable")

    return target


def read_file(path):
    try:
        target = validate_path(path)

        if target.stat().st_size > MAX_FILE_BYTES:
            raise SecurityError("File exceeds 1 MB read limit")

        content = target.read_text(encoding="utf-8")

        if len(content.encode("utf-8")) > MAX_FILE_BYTES:
            raise SecurityError("File exceeds 1 MB read limit")

        audit("read", target, True, "Approved text file")
        return content

    except (OSError, UnicodeError, SecurityError) as exc:
        audit("read", path, False, str(exc))
        raise SecurityError(str(exc)) from exc


def write_file(path, content, approved=False):
    audit("write", path, False, "Writes disabled in Security v1.1")
    raise SecurityError("Writes are disabled")


def execute_command(command, approved=False):
    audit("execute", command, False, "Execution disabled in Security v1.1")
    raise SecurityError("Command execution is disabled")


def read_research_security_source(path):
    """Read only this security module for local research."""
    approved = ROOT / "security" / "security.py"

    try:
        raw = Path(path).absolute()

        if raw != approved:
            raise SecurityError("Research source is not approved")

        # Do not permit a link or junction to redirect this read.
        resolved = raw.resolve(strict=True)

        if resolved != approved:
            raise SecurityError("Research source resolves elsewhere")

        if not resolved.is_file():
            raise SecurityError("Research source is not a regular file")

        if resolved.stat().st_size > MAX_FILE_BYTES:
            raise SecurityError("File exceeds 1 MB read limit")

        content = resolved.read_text(encoding="utf-8")

        if len(content.encode("utf-8")) > MAX_FILE_BYTES:
            raise SecurityError("File exceeds 1 MB read limit")

        audit("research_read", resolved, True, "Approved security source")
        return content

    except (OSError, UnicodeError, SecurityError) as exc:
        audit("research_read", path, False, str(exc))
        raise SecurityError(str(exc)) from exc
