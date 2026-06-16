"""
adapter_notion.py — Production Write Adapter for Notion API

Best-effort sink. Ledger is truth; Notion is a derived projection.

Invariants:
  - Ledger-first: adapter failure never blocks the pipeline
  - Idempotent: same record never creates duplicate Notion blocks
  - Deterministic retry: linear backoff only (no jitter)
  - Failure containment: API error → silent fallback to ledger only

Usage:
    adapter = NotionAdapter(token=NOTION_TOKEN)
    adapter.write_block(page_id, record)
"""

import hashlib
import os
import time
from typing import Optional

NOTION_API = "https://api.notion.com/v1/pages"
NOTION_VERSION = "2022-06-28"
DEFAULT_RETRIES = 3


class NotionAdapter:
    """
    Notion write adapter with idempotency and deterministic retry.

    Args:
        token: Notion API integration token.
        retries: Max retry attempts (default 3).
    """

    def __init__(self, token: str, retries: int = DEFAULT_RETRIES):
        self.token = token
        self.retries = retries

        # Lazy import requests only when adapter is instantiated
        import requests as _requests
        self._requests = _requests

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.token}",
            "Notion-Version": NOTION_VERSION,
            "Content-Type": "application/json",
        }

    def _idempotency_key(self, record: dict) -> str:
        """Deterministic idempotency key from record fields."""
        raw = f"{record.get('session_id', '?')}|{record.get('event_type', '?')}|{record.get('ts', 0)}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def write_block(
        self,
        page_id: str,
        record: dict,
        retries: Optional[int] = None,
        dry_run: bool = False,
    ) -> dict:
        """
        Append a block to a Notion page.

        Args:
            page_id: Notion page ID (hex string, no dashes).
            record: The ledger entry dict to write as a child block.
            retries: Override max retries (defaults to instance value).
            dry_run: If True, skip API call and return success placeholder.

        Returns:
            dict: API response on success, or failure placeholder.

        Idempotency:
            Uses Idempotency-Key header so identical records within
            Notion's dedup window produce exactly one block.

        Failure:
            Returns {"status": "FAILED", "mode": "ledger_only"} on all errors.
            Never raises. Never blocks the caller.
        """
        retries = retries if retries is not None else self.retries

        if dry_run:
            return {"status": "DRY_RUN", "page_id": page_id, "event_type": record.get("event_type")}

        # Build Notion append payload
        title_text = record.get("event_type", "UNKNOWN")
        body_text = str(record)

        payload = {
            "parent": {"page_id": page_id},
            "properties": {
                "title": {
                    "title": [{"text": {"content": title_text}}]
                }
            },
            "children": [
                {
                    "object": "block",
                    "type": "paragraph",
                    "paragraph": {
                        "rich_text": [{"text": {"content": body_text}}]
                    },
                }
            ],
        }

        headers = self._headers()
        headers["Idempotency-Key"] = self._idempotency_key(record)

        # Deterministic retry loop (no jitter, no random)
        last_error = None
        for attempt in range(retries):
            try:
                response = self._requests.post(
                    NOTION_API,
                    headers=headers,
                    json=payload,
                    timeout=10,
                )

                if response.status_code < 300:
                    return response.json()

                # Non-fatal HTTP error: will retry
                last_error = f"HTTP {response.status_code}: {response.text[:200]}"

            except Exception as e:
                last_error = str(e)

            # Linear backoff (deterministic, no jitter)
            if attempt < retries - 1:
                time.sleep(0.2 * (attempt + 1))

        # All retries exhausted — fallback
        return {
            "status": "FAILED",
            "mode": "ledger_only",
            "error": last_error,
        }


# ── Singleton (lazy init from env) ────────────────────────────────────

_ADAPTER: Optional[NotionAdapter] = None


def get_adapter(token: Optional[str] = None) -> NotionAdapter:
    """
    Get or create the singleton NotionAdapter.

    Token resolution order:
      1. Explicit token argument
      2. NOTION_API_KEY environment variable
      3. Load from ~/.gsai/apikeys.env

    Raises ValueError if no token found.
    """
    global _ADAPTER

    if _ADAPTER is not None:
        return _ADAPTER

    resolved_token = token or os.environ.get("NOTION_API_KEY")

    if not resolved_token:
        # Try loading from env file
        env_path = os.path.expanduser("~/.gsai/apikeys.env")
        if os.path.exists(env_path):
            with open(env_path) as f:
                for line in f:
                    if line.startswith("NOTION_API_KEY="):
                        resolved_token = line.strip().split("=", 1)[1].strip('"\'')
                        break

    if not resolved_token:
        raise ValueError(
            "Notion token not found. Set NOTION_API_KEY env var "
            "or ensure ~/.gsai/apikeys.env contains it."
        )

    _ADAPTER = NotionAdapter(token=resolved_token)
    return _ADAPTER


# ── Convenience write function ────────────────────────────────────────

def write_to_notion(
    page_id: str,
    record: dict,
    dry_run: bool = False,
    retries: int = DEFAULT_RETRIES,
) -> dict:
    """
    One-shot: get adapter + write block.
    Use this if you don't need a persistent adapter instance.
    """
    adapter = get_adapter()
    return adapter.write_block(page_id, record, retries=retries, dry_run=dry_run)


if __name__ == "__main__":
    import sys

    dry_run = "--dry-run" in sys.argv
    test_page_id = "36aee3356a9e815a9d08f0cb8060eb12"
    test_record = {
        "ts": 1700000000,
        "session_id": "test_session",
        "event_type": "SYSTEM_STATE",
        "agent_role": "GSAI_BASE",
        "payload": {"action": "adapter_test"},
    }

    result = write_to_notion(test_page_id, test_record, dry_run=dry_run)
    print(result)
