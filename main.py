from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from agents.classifier_agent import Category, ClassifierAgent
from agents.reply_agent import ReplyAgent
from agents.schedule_agent import ScheduleAgent
from agents.spam_agent import SpamAgent
from tools.calendar_tool import CalendarTool
from tools.dummy_mail_tool import DummyMailTool
from tools.gmail_tool import GmailTool
from tools.json_converter import JsonConverter
from tools.reply_tool import ReplyTool
from tools.spam_db_tool import SpamDbTool
from tools.storage import write_json


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "outputs"


@dataclass
class MailProcessResult:
    mail: dict[str, Any]
    classification: dict[str, Any]
    action_payloads: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    processing_log: list[dict[str, Any]] = field(default_factory=list)

    def to_output(self) -> dict[str, Any]:
        return {
            "mail": self.mail,
            "classification": self.classification,
            "action_payloads": self.action_payloads,
            "processing_log": self.processing_log,
        }


class EmailPipeline:
    def __init__(self, max_workers: int = 5) -> None:
        self.max_workers = max_workers
        self.converter = JsonConverter()
        self.classifier = ClassifierAgent()
        self.spam_agent = SpamAgent()
        self.reply_agent = ReplyAgent()
        self.schedule_agent = ScheduleAgent()

    def run(self, source: str = "dummy") -> dict[str, Any]:
        raw_mails = self._load_raw_mails(source)
        normalized_mails = [self.converter.convert(raw_mail) for raw_mail in raw_mails]

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_mail = {
                executor.submit(self.process_mail, mail): mail for mail in normalized_mails
            }
            processed = [future.result() for future in as_completed(future_to_mail)]

        processed.sort(key=lambda item: item.mail["id"])
        artifacts = self._build_artifacts(processed)
        self._persist_artifacts(artifacts)
        return artifacts

    def process_mail(self, mail: dict[str, Any]) -> MailProcessResult:
        logs: list[dict[str, Any]] = []
        action_payloads: dict[str, list[dict[str, Any]]] = {
            "spam_records": [],
            "sent_mails": [],
            "schedules": [],
            "human_review_queue": [],
        }

        self._log(logs, mail["id"], "classifier_agent", "started")
        classification = self.classifier.classify(mail)
        self._log(
            logs,
            mail["id"],
            "classifier_agent",
            "completed",
            {"category": classification.category.value},
        )

        if classification.category == Category.SPAM:
            self._log(logs, mail["id"], "spam_agent", "started")
            action_payloads["spam_records"].append(
                self.spam_agent.create_spam_record(mail, classification.reason)
            )
            self._log(logs, mail["id"], "spam_agent", "completed")

        if "generate_reply" in classification.required_actions:
            self._log(logs, mail["id"], "reply_agent", "started")
            action_payloads["sent_mails"].append(self.reply_agent.generate_reply(mail))
            self._log(logs, mail["id"], "reply_agent", "completed")

        if "update_schedule" in classification.required_actions:
            self._log(logs, mail["id"], "schedule_agent", "started")
            action_payloads["schedules"].append(self.schedule_agent.create_schedule(mail))
            self._log(logs, mail["id"], "schedule_agent", "completed")

        if "queue_human_review" in classification.required_actions:
            action_payloads["human_review_queue"].append(
                {
                    "mail_id": mail["id"],
                    "reason": classification.reason,
                    "priority": classification.priority,
                    "sender": mail["sender"],
                    "subject": mail["subject"],
                }
            )

        return MailProcessResult(
            mail=mail,
            classification=classification.to_dict(),
            action_payloads=action_payloads,
            processing_log=logs,
        )

    def _load_raw_mails(self, source: str) -> list[dict[str, Any]]:
        if source == "dummy":
            return DummyMailTool(DATA_DIR / "dummy_mails.json").fetch_mails()
        if source == "gmail":
            return GmailTool().fetch_mails()
        raise ValueError(f"Unsupported source: {source}")

    @staticmethod
    def _build_artifacts(processed: list[MailProcessResult]) -> dict[str, Any]:
        classifications = [item.classification for item in processed]
        counts = Counter(item["category"].lower() for item in classifications)
        summary = {
            "total": len(processed),
            "spam": counts["spam"],
            "auto_reply": counts["auto_reply"],
            "needs_human_decision": counts["needs_human_decision"],
            "no_response_needed": counts["no_response_needed"],
            "no_decision_needed": counts["no_decision_needed"],
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }

        artifacts: dict[str, Any] = {
            "classified_results": [item.to_output() for item in processed],
            "summary": summary,
            "spam_records": [],
            "sent_mails": [],
            "schedules": [],
            "human_review_queue": [],
            "processing_logs": [],
            "failed_mails": [],
        }

        for item in processed:
            artifacts["processing_logs"].extend(item.processing_log)
            for key in ["spam_records", "sent_mails", "schedules", "human_review_queue"]:
                artifacts[key].extend(item.action_payloads.get(key, []))

        return artifacts

    @staticmethod
    def _persist_artifacts(artifacts: dict[str, Any]) -> None:
        SpamDbTool(DATA_DIR / "spam_list.json").save_spam_records(artifacts["spam_records"])
        ReplyTool(DATA_DIR / "sent_mails.json").save_sent_mails(artifacts["sent_mails"])
        CalendarTool(DATA_DIR / "schedules.json").save_schedules(artifacts["schedules"])
        write_json(DATA_DIR / "human_review_queue.json", artifacts["human_review_queue"])
        write_json(OUTPUT_DIR / "classified_results.json", artifacts["classified_results"])
        write_json(OUTPUT_DIR / "summary.json", artifacts["summary"])
        write_json(OUTPUT_DIR / "processing_logs.json", artifacts["processing_logs"])
        write_json(OUTPUT_DIR / "failed_mails.json", artifacts["failed_mails"])

    @staticmethod
    def _log(
        logs: list[dict[str, Any]],
        mail_id: str,
        agent: str,
        status: str,
        extra: dict[str, Any] | None = None,
    ) -> None:
        entry = {
            "mail_id": mail_id,
            "agent": agent,
            "status": status,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        if extra:
            entry.update(extra)
        logs.append(entry)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Multi-agent email classification pipeline")
    parser.add_argument(
        "--source",
        choices=["dummy", "gmail"],
        default="dummy",
        help="Mail input source. Gmail is a documented optional extension.",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=5,
        help="Number of parallel worker agents.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    pipeline = EmailPipeline(max_workers=args.workers)
    artifacts = pipeline.run(source=args.source)
    summary = artifacts["summary"]
    print("Email pipeline completed.")
    print(f"Total: {summary['total']}")
    print(f"SPAM: {summary['spam']}")
    print(f"AUTO_REPLY: {summary['auto_reply']}")
    print(f"NEEDS_HUMAN_DECISION: {summary['needs_human_decision']}")
    print(f"NO_RESPONSE_NEEDED: {summary['no_response_needed']}")
    print(f"NO_DECISION_NEEDED: {summary['no_decision_needed']}")


if __name__ == "__main__":
    main()

