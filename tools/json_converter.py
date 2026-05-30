from __future__ import annotations

from typing import Any


class JsonConverter:
    """Normalizes raw dummy/Gmail-like mail records into one internal schema."""

    REQUIRED_FIELDS = ["id", "sender", "receiver", "subject", "body", "received_at"]

    def convert(self, raw_mail: dict[str, Any]) -> dict[str, Any]:
        normalized = {
            "id": str(raw_mail.get("id", "")).strip(),
            "sender": raw_mail.get("sender") or raw_mail.get("from") or "",
            "receiver": raw_mail.get("receiver") or raw_mail.get("to") or "",
            "subject": raw_mail.get("subject") or "",
            "body": raw_mail.get("body") or "",
            "received_at": raw_mail.get("received_at") or raw_mail.get("date") or "",
            "attachments": raw_mail.get("attachments") or [],
            "metadata": raw_mail.get("metadata") or {},
            "raw": raw_mail.get("raw") or self._compose_raw(raw_mail),
        }
        missing = [field for field in self.REQUIRED_FIELDS if not normalized[field]]
        if missing:
            raise ValueError(f"Mail is missing required fields {missing}: {raw_mail}")
        return normalized

    @staticmethod
    def _compose_raw(raw_mail: dict[str, Any]) -> str:
        sender = raw_mail.get("sender") or raw_mail.get("from") or ""
        receiver = raw_mail.get("receiver") or raw_mail.get("to") or ""
        subject = raw_mail.get("subject") or ""
        body = raw_mail.get("body") or ""
        return f"From: {sender}\nTo: {receiver}\nSubject: {subject}\n\n{body}"

