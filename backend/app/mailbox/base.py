"""Base abstract class for mailbox providers."""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.agents.schemas import Email


class MailboxProvider(ABC):
    """Abstract mailbox interface supporting fixture and live providers."""

    @abstractmethod
    def list_messages(self) -> list[Email]:
        """Return all messages available in the mailbox provider."""
        raise NotImplementedError

    @abstractmethod
    def get_message(self, message_id: str) -> Email | None:
        """Fetch a specific message by its ID."""
        raise NotImplementedError
