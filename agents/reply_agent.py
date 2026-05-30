from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


class ReplyAgent:
    """Creates draft replies for emails that can be handled automatically."""

    def generate_reply(self, mail: dict[str, Any]) -> dict[str, Any]:
        subject = mail.get("subject", "")
        body = mail.get("body", "")
        reply_body = self._build_reply_body(body)

        return {
            "to": mail["sender"],
            "subject": subject if subject.lower().startswith("re:") else f"Re: {subject}",
            "body": reply_body,
            "source_mail_id": mail["id"],
            "status": "drafted",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

    @staticmethod
    def _build_reply_body(body: str) -> str:
        if any(term in body for term in ["회의", "일정", "가능하신가요", "참석"]):
            return "안녕하세요. 요청하신 일정 확인했습니다. 제안해주신 시간으로 진행 가능합니다."
        if "문의" in body or "질문" in body:
            return "안녕하세요. 문의 주셔서 감사합니다. 요청하신 내용은 확인 후 안내드리겠습니다."
        return "안녕하세요. 메일 확인했습니다. 감사합니다."

