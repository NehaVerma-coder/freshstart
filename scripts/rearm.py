#!/usr/bin/env python3
"""CLI helper to inspect the kill switch lock file and print or clear the re-arm token."""

import sys
from pathlib import Path

# Ensure backend package is in pythonpath
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from app.config import get_settings
from app.services import killswitch


def main() -> None:
    lock_file = Path(get_settings().lock_file_path)
    if not lock_file.exists():
        print("Kill switch lock is not active (system is armed).")
        return

    token = lock_file.read_text(encoding="utf-8").strip()
    print(f"Active Kill Switch Re-arm Token: {token}")

    if "--clear" in sys.argv:
        success = killswitch.rearm(token)
        if success:
            print("Successfully cleared lock file and re-armed FreshStart.")
        else:
            print("Failed to clear lock file.")


if __name__ == "__main__":
    main()
