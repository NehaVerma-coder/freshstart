"""Tests for kill-switch stub flag, lock file, and token re-arm."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.services import killswitch


def test_killswitch_stop_and_rearm(isolated_env: Path) -> None:
    _ = isolated_env
    assert not killswitch.is_stopped("run-1")
    killswitch.check("run-1")

    token = killswitch.request_stop()
    assert killswitch.is_locked()
    assert killswitch.is_stopped("run-1")
    with pytest.raises(killswitch.KillSwitchTriggered):
        killswitch.check("run-1")

    assert killswitch.rearm("wrong-token") is False
    assert killswitch.is_locked()

    assert killswitch.rearm(token) is True
    assert not killswitch.is_locked()
    assert not killswitch.is_stopped("run-1")


def test_kill_mid_verify(isolated_env: Path) -> None:
    _ = isolated_env
    run_id = "run-mid-verify"

    # Initially safe
    killswitch.check(run_id)

    # Trigger stop mid-execution
    killswitch.request_stop()
    assert killswitch.is_stopped(run_id)

    with pytest.raises(killswitch.KillSwitchTriggered):
        killswitch.check(run_id)
