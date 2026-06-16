#!/usr/bin/env python3
"""
notion_sync_engine — One-way push: Snapshot → Notion

Rules (NON-NEGOTIABLE):
  1. Notion is NEVER an input source. Read only for human view.
  2. Notion NEVER participates in runtime decisions. TAL/kernel/OpenClaw cannot read Notion for decisions.
  3. Notion only accepts snapshots, never raw event streams. No dual-write drift.

Architecture:
  Ledger (event truth) → Snapshot Builder → Notion Sync → Human-readable dashboard
  GitHub (control plane)         ↗
"""

import os
import sys
import json
import hashlib
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path

UDDA_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, UDDA_DIR)

# ── Config ──
NOTION_API_KEY_PATH = os.path.expanduser("~/.config/notion/api_key")

# Database IDs (set after creation, or autodetect via search)
SNAPSHOT_DB_ID = os.environ.get("NOTION_SNAPSHOT_DB", "")
LEDGER_DB_ID = os.environ.get("NOTION_LEDGER_DB", "")
DRIFT_DB_ID = os.environ.get("NOTION_DRIFT_DB", "")


def _read_api_key() -> str | None:
    if os.path.exists(NOTION_API_KEY_PATH):
        with open(NOTION_API_KEY_PATH) as f:
            return f.read().strip()
    return os.environ.get("NOTION_API_TOKEN")


def _notion_api(method: str, path: str, body: dict | None = None) -> dict:
    """Raw Notion API call via curl."""
    api_key = _read_api_key()
    if not api_key:
        print("❌ No Notion API key found")
        return {"error": "no_api_key"}

    url = f"https://api.notion.com/v1/{path}"
    cmd = [
        "curl", "-sS",
        "-X", method,
        "-H", f"Authorization: Bearer {api_key}",
        "-H", "Notion-Version: 2026-03-11",
        "-H", "Content-Type: application/json",
    ]
    if body:
        tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False)
        json.dump(body, tmp)
        tmp.close()
        cmd.extend(["-d", f"@{tmp.name}"])
        result = subprocess.run(cmd, capture_output=True, text=True)
        os.unlink(tmp.name)
    else:
        result = subprocess.run(cmd, capture_output=True, text=True)

    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError:
        return {"error": result.stdout, "stderr": result.stderr}


def search_databases(query: str = "UDDA") -> list[dict]:
    """Search for databases matching query."""
    result = _notion_api("POST", "search", {
        "query": query,
        "filter": {"property": "object", "value": "database"},
        "sort": {"direction": "descending", "timestamp": "last_edited_time"},
    })
    return result.get("results", [])


class NotionSync:
    """One-way snapshot sync to Notion (read-only projection)."""

    def __init__(self):
        self.api_key = _read_api_key()
        if not self.api_key:
            raise RuntimeError("Notion API key not found")

    def push_snapshot(self, snapshot_path: str) -> bool:
        """Push a snapshot to Notion System Snapshot database."""
        snap = self._load_snapshot(snapshot_path)
        if not snap:
            return False

        parent = {"type": "database_id", "database_id": SNAPSHOT_DB_ID}
        if not parent["database_id"]:
            print("❌ NOTION_SNAPSHOT_DB not set")
            return False

        props = self._snapshot_properties(snap)
        body = {
            "parent": parent,
            "properties": props,
        }

        result = _notion_api("POST", "pages", body)
        if "error" in result or "object" not in result:
            print(f"❌ Failed to push snapshot: {result.get('message', result.get('error', 'unknown'))}")
            return False

        print(f"✅ Snapshot pushed to Notion: {snap.get('snapshot_id', '?')}")
        return True

    def push_event_batch(self, events: list[dict]) -> bool:
        """Push a batch of ledger events to Notion Event Ledger View."""
        parent = {"type": "database_id", "database_id": LEDGER_DB_ID}
        if not parent["database_id"]:
            print("❌ NOTION_LEDGER_DB not set")
            return False

        success = 0
        for event in events[:50]:  # batch limit
            props = self._event_properties(event)
            body = {"parent": parent, "properties": props}
            result = _notion_api("POST", "pages", body)
            if "object" in result:
                success += 1

        print(f"✅ {success}/{len(events)} events pushed to Notion")
        return success > 0

    def push_drift_report(self, report: dict) -> bool:
        """Push a drift/anomaly report to Notion."""
        parent = {"type": "database_id", "database_id": DRIFT_DB_ID}
        if not parent["database_id"]:
            print("❌ NOTION_DRIFT_DB not set")
            return False

        props = self._drift_properties(report)
        body = {"parent": parent, "properties": props}
        result = _notion_api("POST", "pages", result)
        if "object" in result:
            print(f"✅ Drift report pushed to Notion")
            return True
        print(f"❌ Drift report failed: {result.get('message', result.get('error', 'unknown'))}")
        return False

    # ── Property builders ──

    def _load_snapshot(self, path: str) -> dict | None:
        manifest_path = os.path.join(path, "manifest.json")
        git_state_path = os.path.join(path, "git_state.json")

        snap = {}
        if os.path.exists(manifest_path):
            with open(manifest_path) as f:
                snap.update(json.load(f))
        if os.path.exists(git_state_path):
            with open(git_state_path) as f:
                snap.update(json.load(f))

        if not snap:
            print(f"❌ No manifest found in {path}")
            return None

        snap["snapshot_id"] = snap.get("snapshot_id", snap.get("id", os.path.basename(path)))
        snap["git"] = snap.get("git", {})
        snap["files"] = snap.get("files", [])
        return snap

    def _snapshot_properties(self, snap: dict) -> dict:
        git = snap.get("git", {})
        sig = snap.get("integrity", snap.get("integrity_hash", ""))

        # Compute l1/l2 hashes from file contents
        file_map = {f.get("name", ""): f.get("hash", "") for f in snap.get("files", [])}
        l1_hash = file_map.get("l1_trace_events.json", sig)
        l2_hash = file_map.get("l2_event_store.json", sig)

        return {
            "Name": {"title": [{"text": {"content": snap.get("snapshot_id", "")}}]},
            "Git Commit": {"rich_text": [{"text": {"content": git.get("commit_short", git.get("commit", ""))}}]},
            "Branch": {"select": {"name": git.get("branch", "main")}},
            "Timestamp": {"date": {"start": snap.get("created_iso", datetime.utcnow().isoformat())}},
            "L1 Hash": {"rich_text": [{"text": {"content": l1_hash[:16]}}]},
            "L2 Hash": {"rich_text": [{"text": {"content": l2_hash[:16]}}]},
            "Drift Score": {"number": snap.get("drift_score", 0)},
            "TAL Status": {"select": {"name": snap.get("tal_status", "unknown")}},
            "Files": {"number": len(snap.get("files", []))},
            "Dirty": {"checkbox": git.get("dirty", False)},
        }

    def _event_properties(self, event: dict) -> dict:
        task = event.get("task", {})
        source = event.get("source", {})
        src_tag = source.get("tag", source.get("classification", "unknown"))
        return {
            "Name": {"title": [{"text": {"content": task.get("title", event.get("event_id", "?"))[:100]}}]},
            "Layer": {"select": {"name": event.get("layer", event.get("gate", "?"))}},
            "Decision": {"select": {"name": event.get("decision", "unknown")}},
            "Source": {"select": {"name": src_tag}},
            "Hash": {"rich_text": [{"text": {"content": event.get("hash", event.get("event_id", ""))[:16]}}]},
            "Timestamp": {"date": {"start": event.get("timestamp", event.get("created_at", ""))}},
        }

    def _drift_properties(self, report: dict) -> dict:
        return {
            "Name": {"title": [{"text": {"content": report.get("type", "Drift Check")}}]},
            "Severity": {"select": {"name": report.get("severity", "low")}},
            "Type": {"select": {"name": report.get("type", "drift")}},
            "Count": {"number": report.get("count", 0)},
            "Event Ref": {"rich_text": [{"text": {"content": report.get("event_ref", "")[:100]}}]},
            "Timestamp": {"date": {"start": report.get("created_iso", datetime.utcnow().isoformat())}},
        }


# ── Database Schema Templates ──

DATABASE_SCHEMAS = {
    "snapshot": {
        "title": [{"type": "text", "text": {"content": "UDDA System Snapshots"}}],
        "description": [{"type": "text", "text": {"content": "One-way projection of system snapshots. Notion drives nothing."}}],
        "properties": {
            "Name": {"title": {}},
            "Git Commit": {"rich_text": {}},
            "Branch": {"select": {"options": [{"name": "main", "color": "green"}, {"name": "develop", "color": "yellow"}, {"name": "feature", "color": "blue"}]}},
            "Timestamp": {"date": {}},
            "L1 Hash": {"rich_text": {}},
            "L2 Hash": {"rich_text": {}},
            "Drift Score": {"number": {"format": "number"}},
            "TAL Status": {"select": {"options": [{"name": "approved", "color": "green"}, {"name": "observation", "color": "yellow"}, {"name": "rejected", "color": "red"}, {"name": "quarantined", "color": "orange"}, {"name": "unknown", "color": "gray"}]}},
            "Files": {"number": {"format": "number"}},
            "Dirty": {"checkbox": {}},
            "System State": {"rich_text": {}},
        },
    },
    "events": {
        "title": [{"type": "text", "text": {"content": "UDDA Event Ledger View"}}],
        "description": [{"type": "text", "text": {"content": "Read-only projection of ledger events."}}],
        "properties": {
            "Name": {"title": {}},
            "Layer": {"select": {"options": [{"name": "L1", "color": "blue"}, {"name": "L2", "color": "purple"}, {"name": "L3", "color": "orange"}]}},
            "Decision": {"select": {"options": [{"name": "approved", "color": "green"}, {"name": "observation_only", "color": "yellow"}, {"name": "rejected", "color": "red"}, {"name": "quarantined", "color": "orange"}, {"name": "processed", "color": "gray"}, {"name": "unknown", "color": "default"}]}},
            "Source": {"select": {"options": [{"name": "canonical", "color": "blue"}, {"name": "derived", "color": "purple"}, {"name": "simulation", "color": "yellow"}, {"name": "untrusted", "color": "red"}]}},
            "Hash": {"rich_text": {}},
            "Timestamp": {"date": {}},
        },
    },
    "drift": {
        "title": [{"type": "text", "text": {"content": "UDDA Drift & Anomalies"}}],
        "description": [{"type": "text", "text": {"content": "Auto-detected drift, inconsistencies, and anomalies."}}],
        "properties": {
            "Name": {"title": {}},
            "Severity": {"select": {"options": [{"name": "critical", "color": "red"}, {"name": "high", "color": "orange"}, {"name": "low", "color": "yellow"}]}},
            "Type": {"select": {"options": [{"name": "drift", "color": "red"}, {"name": "mismatch", "color": "orange"}, {"name": "missing_gate", "color": "yellow"}, {"name": "anomaly", "color": "gray"}]}},
            "Count": {"number": {"format": "number"}},
            "Event Ref": {"rich_text": {}},
            "Timestamp": {"date": {}},
        },
    },
}


def create_database(schema_name: str) -> dict | None:
    """Create a Notion database from schema template (requires parent page)."""
    parent_page_id = os.environ.get("NOTION_PARENT_PAGE")
    if not parent_page_id:
        print("❌ NOTION_PARENT_PAGE not set (needed to create a database)")
        return None

    schema = DATABASE_SCHEMAS.get(schema_name)
    if not schema:
        print(f"❌ Unknown schema: {schema_name}")
        print(f"   Available: {', '.join(DATABASE_SCHEMAS.keys())}")
        return None

    body = {
        "parent": {"page_id": parent_page_id},
        "title": schema["title"],
        "description": schema["description"],
        "properties": schema["properties"],
    }

    result = _notion_api("POST", "databases", body)
    if "object" in result:
        print(f"✅ Created Notion database: {schema_name}")
        print(f"   ID: {result.get('id', '?')}")
        return result
    else:
        print(f"❌ Failed to create database: {result.get('message', result.get('error', 'unknown'))}")
        return None


def setup_databases():
    """Create all three databases interactively."""
    print("Creating UDDA Notion databases...")
    print(f"Parent page: {os.environ.get('NOTION_PARENT_PAGE', '(not set)')}")
    print()

    for name in ["snapshot", "events", "drift"]:
        db = create_database(name)
        if db:
            print(f"  → Save this as environment variable:")
            print(f"    NOTION_{name.upper()}_DB={db['id']}")
        print()


def auto_publish():
    """GitHub Action-friendly: load snapshot + push to Notion."""
    # Find latest snapshot
    snaps_dir = os.path.join(UDDA_DIR, "snapshots")
    if not os.path.exists(snaps_dir):
        print(f"❌ No snapshots directory: {snaps_dir}")
        return False

    snapshots = sorted([d for d in os.listdir(snaps_dir) if os.path.isdir(os.path.join(snaps_dir, d))])
    if not snapshots:
        print(f"❌ No snapshots found")
        return False

    latest = os.path.join(snaps_dir, snapshots[-1])
    print(f"Found latest snapshot: {snapshots[-1]}")

    engine = NotionSync()
    return engine.push_snapshot(latest)


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Notion Sync Engine — one-way snapshot publisher")
    parser.add_argument("command", choices=["push", "setup", "search", "auto"])
    parser.add_argument("--snapshot", "-s", help="Snapshot directory path")
    parser.add_argument("--query", "-q", default="UDDA", help="Search query for databases")

    args = parser.parse_args()

    if args.command == "search":
        results = search_databases(args.query)
        if not results:
            print(f"No databases found matching '{args.query}'")
        else:
            print(f"Found {len(results)} databases:")
            for db in results:
                print(f"  {db['id']}  {db.get('title', [{}])[0].get('text', {}).get('content', '?')}")

    elif args.command == "setup":
        setup_databases()

    elif args.command == "push":
        if not args.snapshot:
            print("❌ --snapshot <path> required")
            return
        engine = NotionSync()
        engine.push_snapshot(args.snapshot)

    elif args.command == "auto":
        auto_publish()


if __name__ == "__main__":
    main()
