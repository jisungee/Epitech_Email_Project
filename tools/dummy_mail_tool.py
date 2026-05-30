from __future__ import annotations

from pathlib import Path
from typing import Any

from tools.storage import read_json


class DummyMailTool:
    def __init__(self, path: Path) -> None:
        self.path = path

    def fetch_mails(self) -> list[dict[str, Any]]:
        data = read_json(self.path, default=[])
        if not isinstance(data, list):
            raise ValueError(f"Dummy mail file must contain a list: {self.path}")
        return data

