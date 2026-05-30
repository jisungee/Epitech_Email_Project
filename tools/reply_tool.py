from __future__ import annotations

from pathlib import Path
from typing import Any

from tools.storage import write_json


class ReplyTool:
    def __init__(self, path: Path) -> None:
        self.path = path

    def save_sent_mails(self, sent_mails: list[dict[str, Any]]) -> None:
        write_json(self.path, sent_mails)

