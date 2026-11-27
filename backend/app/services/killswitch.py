"""Kill-switch stub (stop flag + lock file) expanded in S3."""

from __future__ import annotations

import secrets
from pathlib import Path

from app.config import get_settings


class KillSwitchTriggered(RuntimeError):
    """Raised when a run is halted by the kill switch."""


_stop_requested: bool = False
_expected_rearm_token: str | None = None


def _lock_path() -> Path:
    return Path(get_settings().lock_file_path)


def is_locked() -> bool:
    """Return True when the kill-switch lock file is present."""
    return _lock_path().exists()


def is_stopped(run_id: str | None = None) -> bool:
    """Return True if an immediate stop has been requested or the lock is active."""
    _ = run_id
    return _stop_requested or is_locked()


def check(run_id: str) -> None:
    """Check kill switch at node entry; raise KillSwitchTriggered if stopped."""
    if is_stopped(run_id):
        raise KillSwitchTriggered(f"run {run_id} stopped by kill switch")


def request_stop() -> str:
    """Set the stop flag, create the lock file, and return a one-time re-arm token."""
    global _stop_requested, _expected_rearm_token
    _stop_requested = True
    path = _lock_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    token = secrets.token_urlsafe(16)
    _expected_rearm_token = token
    path.write_text(token, encoding="utf-8")
    return token


def rearm(token: str) -> bool:
    """Clear the stop flag and remove the lock file if the provided token matches."""
    global _stop_requested, _expected_rearm_token
    path = _lock_path()
    expected = _expected_rearm_token
    if not expected and path.exists():
        expected = path.read_text(encoding="utf-8").strip()
    if not expected or not secrets.compare_digest(token.strip(), expected):
        return False
    _stop_requested = False
    _expected_rearm_token = None
    if path.exists():
        path.unlink()
    return True


def reset_for_tests() -> None:
    """Reset in-memory and lock-file state during unit tests."""
    global _stop_requested, _expected_rearm_token
    _stop_requested = False
    _expected_rearm_token = None
    path = _lock_path()
    if path.exists():
        path.unlink()
