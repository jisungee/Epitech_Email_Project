from __future__ import annotations

from pathlib import Path
from typing import Any

from tools.storage import write_json


class SpamDbTool:
    def __init__(self, path: Path) -> None:
        self.path = path

    def save_spam_records(self, records: list[dict[str, Any]]) -> None:
        write_json(self.path, records)

