from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any


class Category(StrEnum):
    SPAM = "SPAM"
    NO_RESPONSE_NEEDED = "NO_RESPONSE_NEEDED"
    NEEDS_HUMAN_DECISION = "NEEDS_HUMAN_DECISION"
    NO_DECISION_NEEDED = "NO_DECISION_NEEDED"
    AUTO_REPLY = "AUTO_REPLY"


@dataclass(frozen=True)
class ClassificationResult:
    mail_id: str
    category: Category
    reason: str
    confidence: float
    required_actions: list[str]
    priority: str
    matched_keywords: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "mail_id": self.mail_id,
            "category": self.category.value,
            "reason": self.reason,
            "confidence": self.confidence,
            "required_actions": self.required_actions,
            "priority": self.priority,
            "matched_keywords": self.matched_keywords,
        }


class ClassifierAgent:
    """Keyword-based classifier that can be replaced with an LLM later."""

    SPAM_KEYWORDS = [
        "광고",
        "무료",
        "당첨",
        "카지노",
        "대출",
        "수익 보장",
        "클릭",
        "limited offer",
    ]
    NO_RESPONSE_KEYWORDS = ["공지", "뉴스레터", "확인 바랍니다", "읽어주세요", "업데이트 안내"]
    HUMAN_DECISION_KEYWORDS = [
        "승인",
        "계약",
        "결제",
        "채용",
        "중요 결정",
        "견적",
        "첨부",
        "검토",
    ]
    AUTO_REPLY_KEYWORDS = [
        "회의",
        "일정",
        "가능하신가요",
        "문의",
        "질문",
        "예약",
        "참석",
    ]
    NO_DECISION_KEYWORDS = ["시스템 알림", "완료 보고", "처리 완료", "백업 완료", "배포 완료"]

    def classify(self, mail: dict[str, Any]) -> ClassificationResult:
        text = f"{mail.get('subject', '')} {mail.get('body', '')}".lower()
        attachments = mail.get("attachments", [])

        if attachments:
            return ClassificationResult(
                mail_id=mail["id"],
                category=Category.NEEDS_HUMAN_DECISION,
                reason="첨부파일이 포함되어 사람의 검토가 필요합니다.",
                confidence=0.9,
                required_actions=["queue_human_review"],
                priority="high",
                matched_keywords=["attachment"],
            )

        category_rules = [
            (
                Category.SPAM,
                self.SPAM_KEYWORDS,
                "스팸성 키워드가 포함되어 있습니다.",
                ["update_spam_list"],
                "low",
                0.92,
            ),
            (
                Category.NEEDS_HUMAN_DECISION,
                self.HUMAN_DECISION_KEYWORDS,
                "승인/계약/결제 등 사람의 판단이 필요한 내용입니다.",
                ["queue_human_review"],
                "high",
                0.86,
            ),
            (
                Category.AUTO_REPLY,
                self.AUTO_REPLY_KEYWORDS,
                "일정 확인 또는 간단한 문의로 자동 답장 생성이 가능합니다.",
                ["generate_reply"],
                "medium",
                0.84,
            ),
            (
                Category.NO_RESPONSE_NEEDED,
                self.NO_RESPONSE_KEYWORDS,
                "공지 또는 뉴스레터 성격으로 별도 응답이 필요하지 않습니다.",
                [],
                "low",
                0.8,
            ),
            (
                Category.NO_DECISION_NEEDED,
                self.NO_DECISION_KEYWORDS,
                "단순 상태 알림으로 의사 결정이 필요하지 않습니다.",
                [],
                "low",
                0.82,
            ),
        ]

        for category, keywords, reason, actions, priority, confidence in category_rules:
            matched = self._matched_keywords(text, keywords)
            if matched:
                actions = list(actions)
                if category == Category.AUTO_REPLY and self._contains_schedule_signal(text):
                    actions.append("update_schedule")
                return ClassificationResult(
                    mail_id=mail["id"],
                    category=category,
                    reason=reason,
                    confidence=confidence,
                    required_actions=actions,
                    priority=priority,
                    matched_keywords=matched,
                )

        return ClassificationResult(
            mail_id=mail["id"],
            category=Category.NO_DECISION_NEEDED,
            reason="명확한 위험 또는 후속 조치 신호가 없어 단순 확인 메일로 분류했습니다.",
            confidence=0.58,
            required_actions=[],
            priority="medium",
            matched_keywords=[],
        )

    @staticmethod
    def _matched_keywords(text: str, keywords: list[str]) -> list[str]:
        return [keyword for keyword in keywords if keyword.lower() in text]

    @staticmethod
    def _contains_schedule_signal(text: str) -> bool:
        schedule_terms = ["회의", "일정", "오전", "오후", "월요일", "화요일", "수요일", "목요일", "금요일"]
        return any(term in text for term in schedule_terms)

