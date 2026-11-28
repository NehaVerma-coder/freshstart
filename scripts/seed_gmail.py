#!/usr/bin/env python3
"""Seed Gmail test inbox with the 12 fixture emails via Gmail API.

Inserts the fixtures with users.messages.insert (S3 into SPAM folder), keeping
all original headers intact. Note: Gmail does not compute SPF/DKIM/DMARC on
inserted mail; live demo uses SANDBOX_SIM_AUTH=1 which evaluates simulated headers
marked explicitly as 'simulated'.
"""

from __future__ import annotations

import base64
import os
import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from app.config import get_settings


def seed_gmail() -> None:
    settings = get_settings()
    token_path = Path(settings.google_token_path).expanduser()
    secret_path = Path(settings.google_client_secret_path).expanduser()

    fixtures_dir = Path(__file__).resolve().parent.parent / "fixtures" / "mailbox"
    if not fixtures_dir.exists():
        print(f"Error: Fixtures directory not found at {fixtures_dir}")
        sys.exit(1)

    if not token_path.exists() and not secret_path.exists():
        print("NOT CONFIGURED: Google OAuth credentials not found.")
        print(f"  Expected client_secret at: {secret_path}")
        print(f"  Expected token at: {token_path}")
        print("  To configure: see PLAYBOOK.md section A1 (Google Cloud Project freshstart-agentware).")
        return

    try:
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build

        creds = Credentials.from_authorized_user_file(str(token_path))
        service = build("gmail", "v1", credentials=creds)

        print("Connected to Gmail API. Inserting 12 fixture emails...")
        for eml_file in sorted(fixtures_dir.rglob("*.eml")):
            raw_content = eml_file.read_bytes()
            raw_b64 = base64.urlsafe_b64encode(raw_content).decode("utf-8")
            labels = ["SPAM"] if "s3" in eml_file.name.lower() or "spam" in eml_file.parts else ["INBOX"]

            body = {
                "raw": raw_b64,
                "labelIds": labels,
            }
            service.users().messages().insert(userId="me", body=body).execute()
            print(f"  Inserted {eml_file.name} -> Labels: {labels}")

        print("Successfully seeded test mailbox.")
    except Exception as e:
        print(f"Failed to seed Gmail: {e}")
        sys.exit(1)


if __name__ == "__main__":
    seed_gmail()
