from __future__ import annotations

import re
from datetime import date, datetime, timedelta, timezone
from typing import Any


class ScheduleAgent:
    """Extracts a simple schedule candidate from Korean email text."""

    WEEKDAY_OFFSETS = {
        "월요일": 2,
        "화요일": 3,
        "수요일": 4,
        "목요일": 5,
        "금요일": 6,
        "토요일": 7,
        "일요일": 8,
    }

    def create_schedule(self, mail: dict[str, Any]) -> dict[str, Any]:
        text = f"{mail.get('subject', '')} {mail.get('body', '')}"
        schedule_date = self._extract_date(text)
        schedule_time = self._extract_time(text)

        return {
            "title": self._extract_title(mail),
            "date": schedule_date.isoformat(),
            "time": schedule_time,
            "source_mail_id": mail["id"],
            "participant": mail["sender"],
            "status": "tentative",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

    def _extract_date(self, text: str) -> date:
        today = date.today()
        if "내일" in text:
            return today + timedelta(days=1)
        if "다음 주" in text:
            for weekday, offset in self.WEEKDAY_OFFSETS.items():
                if weekday in text:
                    return today + timedelta(days=offset)
            return today + timedelta(days=7)

        explicit = re.search(r"(\d{4})[-./년 ]+(\d{1,2})[-./월 ]+(\d{1,2})", text)
        if explicit:
            year, month, day = map(int, explicit.groups())
            return date(year, month, day)

        return today

    @staticmethod
    def _extract_time(text: str) -> str:
        korean_time = re.search(r"(오전|오후)\s*(\d{1,2})시", text)
        if korean_time:
            meridiem, hour_text = korean_time.groups()
            hour = int(hour_text)
            if meridiem == "오후" and hour < 12:
                hour += 12
            if meridiem == "오전" and hour == 12:
                hour = 0
            return f"{hour:02d}:00"

        numeric_time = re.search(r"\b(\d{1,2}):(\d{2})\b", text)
        if numeric_time:
            hour, minute = map(int, numeric_time.groups())
            return f"{hour:02d}:{minute:02d}"

        return "09:00"

    @staticmethod
    def _extract_title(mail: dict[str, Any]) -> str:
        subject = mail.get("subject", "")
        if "회의" in subject:
            return "회의"
        if "면담" in subject:
            return "면담"
        if "예약" in subject:
            return "예약"
        return subject or "메일 기반 일정"

