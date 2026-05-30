from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


class SpamAgent:
    """Builds spam database records from classified emails."""

    def create_spam_record(self, mail: dict[str, Any], reason: str) -> dict[str, Any]:
        return {
            "sender": mail["sender"],
            "reason": reason,
            "mail_id": mail["id"],
            "subject": mail.get("subject", ""),
            "registered_at": datetime.now(timezone.utc).isoformat(),
        }

