from __future__ import annotations

from typing import Any


class GmailTool:
    """Placeholder for optional Gmail OAuth integration.

    The assignment can run with dummy data. To enable Gmail later, replace
    fetch_mails() with Google OAuth and Gmail API calls, then return raw mails
    in the same shape used by data/dummy_mails.json.
    """

    def fetch_mails(self) -> list[dict[str, Any]]:
        raise NotImplementedError(
            "Gmail OAuth is optional in this implementation. Use --source dummy."
        )

