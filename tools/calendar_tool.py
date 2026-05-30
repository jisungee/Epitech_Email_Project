from __future__ import annotations

from pathlib import Path
from typing import Any

from tools.storage import write_json


class CalendarTool:
    def __init__(self, path: Path) -> None:
        self.path = path

    def save_schedules(self, schedules: list[dict[str, Any]]) -> None:
        write_json(self.path, schedules)

