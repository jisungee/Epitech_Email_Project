from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agents.classifier_agent import Category, ClassifierAgent
from main import EmailPipeline
from tools.dummy_mail_tool import DummyMailTool
from tools.json_converter import JsonConverter


class PipelineTestCase(unittest.TestCase):
    def test_dummy_mails_have_minimum_scenarios(self) -> None:
        mails = DummyMailTool(ROOT / "data" / "dummy_mails.json").fetch_mails()
        self.assertGreaterEqual(len(mails), 10)

    def test_json_converter_normalizes_required_fields(self) -> None:
        raw_mail = {
            "id": "mail_test",
            "from": "sender@example.com",
            "to": "me@example.com",
            "subject": "테스트",
            "body": "본문",
            "date": "2026-05-30T10:00:00",
        }
        converted = JsonConverter().convert(raw_mail)
        self.assertEqual(converted["sender"], "sender@example.com")
        self.assertEqual(converted["receiver"], "me@example.com")
        self.assertEqual(converted["received_at"], "2026-05-30T10:00:00")
        self.assertEqual(converted["attachments"], [])

    def test_classifier_always_returns_known_category(self) -> None:
        classifier = ClassifierAgent()
        mail = {
            "id": "mail_test",
            "subject": "무료 쿠폰 당첨",
            "body": "광고 클릭",
            "attachments": [],
        }
        result = classifier.classify(mail)
        self.assertIn(result.category, set(Category))
        self.assertEqual(result.category, Category.SPAM)

    def test_pipeline_processes_all_dummy_mails(self) -> None:
        pipeline = EmailPipeline(max_workers=5)
        artifacts = pipeline.run(source="dummy")

        results = artifacts["classified_results"]
        categories = {item["classification"]["category"] for item in results}

        self.assertEqual(artifacts["summary"]["total"], len(results))
        self.assertGreaterEqual(len(results), 10)
        self.assertLessEqual(categories, {category.value for category in Category})
        self.assertTrue(artifacts["spam_records"])
        self.assertTrue(artifacts["sent_mails"])
        self.assertTrue(artifacts["schedules"])
        self.assertTrue(artifacts["human_review_queue"])


if __name__ == "__main__":
    unittest.main()
