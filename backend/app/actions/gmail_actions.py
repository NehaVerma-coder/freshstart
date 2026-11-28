"""Gmail action adapters for FreshStart side effects.

Hard rules:
- Strictly executes: add_label, quarantine, rescue, create_draft.
- NEVER sends email, deletes email, or calls messages.send.
"""

from __future__ import annotations

import base64
from email.message import EmailMessage
from pathlib import Path
from typing import Any

import httpx

from app.config import get_settings


def _get_access_token() -> str | None:
    """Read OAuth access token from configured token path if available."""
    token_path = Path(get_settings().google_token_path).expanduser()
    if not token_path.exists():
        return None
    try:
        import json

        data = json.loads(token_path.read_text(encoding="utf-8"))
        return data.get("access_token") or data.get("token")
    except Exception:
        return None


def apply_label(email_id: str, label_name: str) -> dict[str, Any]:
    """Apply a label (e.g. FreshStart/Verified, FreshStart/Suspicious) to an email."""
    token = _get_access_token()
    if not token:
        # In fixture/offline mode, log and return simulation acknowledgment
        return {
            "action": "apply_label",
            "email_id": email_id,
            "label": label_name,
            "simulated": True,
        }

    # Live Gmail API modify endpoint
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    body = {"addLabelIds": [label_name]}
    try:
        resp = httpx.post(
            f"https://gmail.googleapis.com/gmail/v1/users/me/messages/{email_id}/modify",
            headers=headers,
            json=body,
            timeout=5.0,
        )
        return {"action": "apply_label", "status_code": resp.status_code, "data": resp.json()}
    except Exception as exc:
        return {"action": "apply_label", "error": str(exc)}


def quarantine_email(email_id: str) -> dict[str, Any]:
    """Move email out of INBOX and apply FreshStart/Quarantine label."""
    token = _get_access_token()
    if not token:
        return {"action": "quarantine", "email_id": email_id, "simulated": True}

    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    body = {"addLabelIds": ["FreshStart/Quarantine"], "removeLabelIds": ["INBOX"]}
    try:
        resp = httpx.post(
            f"https://gmail.googleapis.com/gmail/v1/users/me/messages/{email_id}/modify",
            headers=headers,
            json=body,
            timeout=5.0,
        )
        return {"action": "quarantine", "status_code": resp.status_code, "data": resp.json()}
    except Exception as exc:
        return {"action": "quarantine", "error": str(exc)}


def rescue_email(email_id: str) -> dict[str, Any]:
    """Move email from SPAM to INBOX and apply FreshStart/Rescued label."""
    token = _get_access_token()
    if not token:
        return {"action": "rescue", "email_id": email_id, "simulated": True}

    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    body = {"addLabelIds": ["INBOX", "FreshStart/Rescued"], "removeLabelIds": ["SPAM"]}
    try:
        resp = httpx.post(
            f"https://gmail.googleapis.com/gmail/v1/users/me/messages/{email_id}/modify",
            headers=headers,
            json=body,
            timeout=5.0,
        )
        return {"action": "rescue", "status_code": resp.status_code, "data": resp.json()}
    except Exception as exc:
        return {"action": "rescue", "error": str(exc)}


def create_draft(subject: str, recipient: str, body_text: str) -> dict[str, Any]:
    """Create a Gmail draft (NEVER sends email)."""
    token = _get_access_token()
    if not token:
        return {
            "action": "create_draft",
            "subject": subject,
            "recipient": recipient,
            "simulated": True,
        }

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["To"] = recipient
    msg.set_content(body_text)
    raw_b64 = base64.urlsafe_b64encode(msg.as_bytes()).decode("ascii")

    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    payload = {"message": {"raw": raw_b64}}
    try:
        resp = httpx.post(
            "https://gmail.googleapis.com/gmail/v1/users/me/drafts",
            headers=headers,
            json=payload,
            timeout=5.0,
        )
        return {"action": "create_draft", "status_code": resp.status_code, "data": resp.json()}
    except Exception as exc:
        return {"action": "create_draft", "error": str(exc)}
