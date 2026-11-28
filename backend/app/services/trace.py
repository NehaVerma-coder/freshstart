"""Per-run trace bus feeding the UI 'Agent trace' panel over SSE."""

from __future__ import annotations

import queue
import threading
import time
from typing import Any

_DONE = object()
_lock = threading.Lock()
_runs: dict[str, dict[str, Any]] = {}


def open_run(run_id: str) -> None:
    """Initialize a new trace queue for a run."""
    with _lock:
        _runs[run_id] = {"q": queue.Queue(), "events": []}


def emit(
    run_id: str,
    node: str,
    status: str,
    tier_used: str | None = None,
    ms: int = 0,
    email_id: str | None = None,
    tool: str | None = None,
    verdict: str | None = None,
    **extra: Any,
) -> None:
    """Emit a trace event to the in-memory queue and event history."""
    ev = {
        "run_id": run_id,
        "email_id": email_id,
        "node": node,
        "status": status,
        "tier_used": tier_used,
        "tool": tool,
        "ms": ms,
        "verdict": verdict,
        "ts": time.time(),
        **extra,
    }
    with _lock:
        run = _runs.get(run_id)
        if run is not None:
            run["events"].append(ev)
            run["q"].put(ev)


def close(run_id: str) -> None:
    """Signal completion of the run trace stream."""
    with _lock:
        run = _runs.get(run_id)
        if run is not None:
            run["q"].put(_DONE)


def events(run_id: str) -> list[dict[str, Any]]:
    """Return historical events for a given run."""
    with _lock:
        return list(_runs.get(run_id, {}).get("events", []))


def next_event(run_id: str, timeout: float = 15.0) -> Any:
    """Blocking get; returns None on timeout (send keepalive), _DONE sentinel at end."""
    with _lock:
        run = _runs.get(run_id)
        if run is None:
            return None
        q = run["q"]
    try:
        return q.get(timeout=timeout)
    except queue.Empty:
        return None


def is_done(ev: Any) -> bool:
    """Check if event is the terminal _DONE sentinel."""
    return ev is _DONE


def reset_for_tests() -> None:
    """Clear all active run traces."""
    with _lock:
        _runs.clear()
