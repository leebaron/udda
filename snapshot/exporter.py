"""
exporter.py — Snapshot Exporter

Exports the full CSCO system state:
  - L1 (Notion truth) via trace events
  - L2 (Ledger dump) from JSONL
  - L3 (Runtime config) from kernel
  - TAL policy snapshot
  - Manifest with integrity hash

Pure read: no mutations, no side effects on source data.
"""

import json
import hashlib
import os
import time
from datetime import datetime
from typing import Any, Optional


class SnapshotExporter:
    """
    Creates a portable, verifiable snapshot of the entire CSCO system.

    Output structure:
      <output_dir>/
        manifest.json          — metadata, version, creation timestamp
        l1_trace_events.json    — L1 truth events from trace buffer
        l2_ledger_dump.jsonl    — full ledger event history
        l2_query_ledger.jsonl   — query-format ledger events
        l3_runtime_config.json  — kernel + bootstrap + TAL config
        tal_policy.json         — classifier + arbiter rules
        strategy_signals.jsonl   — CSL feedback loop output
        convergence.json        — structural integrity check
        integrity.sha256        — combined hash of all files
    """

    def export(self,
               output_dir: str,
               trace_events: list,
               ledger_paths: Optional[list[str]] = None,
               runtime_config: Optional[dict] = None,
               tal_config: Optional[dict] = None,
               strategy_signals_path: Optional[str] = None) -> str:
        """
        Full system snapshot.

        Args:
            output_dir: target directory
            trace_events: list of trace_manager events
            ledger_paths: paths to ledger JSONL files
            runtime_config: dict of kernel/runtime metadata
            tal_config: dict of TAL policy/version
            strategy_signals_path: path to strategy_signals.jsonl

        Returns:
            output_dir path
        """
        if ledger_paths is None:
            base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            ledger_paths = [
                os.path.join(base, "l2", "query", "query_ledger.jsonl"),
                os.path.join(base, "l2", "event_store.jsonl"),
                os.path.join(base, "l2", "ledger.jsonl"),
            ]

        if runtime_config is None:
            runtime_config = self._default_runtime()

        if tal_config is None:
            tal_config = self._default_tal()

        os.makedirs(output_dir, exist_ok=True)

        snapshot_files = {}

        # ── Manifest (always first) ──
        manifest = self._build_manifest()
        self._write_json(output_dir, "manifest.json", manifest)
        snapshot_files["manifest.json"] = manifest

        # ── L1: Trace events ──
        l1_data = self._export_trace_events(trace_events)
        self._write_json(output_dir, "l1_trace_events.json", l1_data)
        snapshot_files["l1_trace_events.json"] = l1_data

        # ── L2: Ledger dumps ──
        for ledger_path in ledger_paths:
            if os.path.exists(ledger_path):
                data = self._export_ledger(ledger_path)
                basename = os.path.basename(ledger_path)
                out_name = f"l2_{basename.replace('.jsonl', '.json').replace('.json', '.json')}"
                self._write_json(output_dir, out_name, data)
                snapshot_files[out_name] = data

        # ── L3: Runtime config ──
        self._write_json(output_dir, "l3_runtime_config.json", runtime_config)
        snapshot_files["l3_runtime_config.json"] = runtime_config

        # ── TAL policy ──
        self._write_json(output_dir, "tal_policy.json", tal_config)
        snapshot_files["tal_policy.json"] = tal_config

        # ── Strategy signals ──
        if strategy_signals_path and os.path.exists(strategy_signals_path):
            data = self._export_ledger(strategy_signals_path)
            self._write_json(output_dir, "strategy_signals.json", data)
            snapshot_files["strategy_signals.json"] = data

        # ── Convergence check ──
        convergence = self._check_convergence(snapshot_files)
        self._write_json(output_dir, "convergence.json", convergence)
        snapshot_files["convergence.json"] = convergence

        # ── Integrity hash ──
        integrity = self._compute_integrity(snapshot_files)
        with open(os.path.join(output_dir, "integrity.sha256"), "w") as f:
            f.write(integrity + "\n")

        print(f"\n✅ Snapshot exported to {output_dir}")
        print(f"   Files: {len(snapshot_files)} | Integrity: {integrity[:16]}...")
        return output_dir

    # ── Internal helpers ──

    def _build_manifest(self) -> dict:
        return {
            "snapshot_version": "1.0",
            "created_at": int(time.time() * 1_000_000),
            "created_iso": datetime.utcnow().isoformat() + "Z",
            "system": "CSCO / GSAI / OpenClaw",
            "layers": {
                "L1": "Canonical Truth (Notion / trace events)",
                "L2": "Event Ledger (append-only history)",
                "L3": "Runtime Execution (OpenClaw / GSAI Kernel)",
            },
            "components": {
                "tal": "enabled",
                "ledger": "append_only",
                "query_engine": "enabled",
                "cli": "enabled",
                "csl": "enabled",
            },
            "hashing": "sha256",
            "integrity_mode": "strict",
        }

    def _default_runtime(self) -> dict:
        return {
            "env": "production",
            "execution_mode": "OECP",
            "openclaw_mode": "restricted_execution",
            "kernel_layer": "L3",
            "version": "udda_v1.1",
        }

    def _default_tal(self) -> dict:
        return {
            "version": "1.0",
            "classifier": "active",
            "arbiter": "active",
            "rules": {
                "canonical": {"can_write_state": True},
                "derived": {"can_write_state": False},
                "simulation": {"can_write_state": False},
                "untrusted": {"can_write_state": False},
            },
        }

    def _export_trace_events(self, events: list) -> list[dict]:
        return [
            {
                "trace_id": e.trace_id,
                "layer": e.layer,
                "event_type": e.event_type,
                "timestamp": e.timestamp,
                "payload": e.payload,
            }
            for e in events
        ]

    def _export_ledger(self, path: str) -> list[dict]:
        events = []
        with open(path, "r") as f:
            for line in f:
                line = line.strip()
                if line:
                    events.append(json.loads(line))
        return events

    def _write_json(self, output_dir: str, filename: str, data: Any):
        path = os.path.join(output_dir, filename)
        with open(path, "w") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def _compute_integrity(self, files: dict) -> str:
        hasher = hashlib.sha256()
        for name in sorted(files.keys()):
            raw = json.dumps(files[name], sort_keys=True, default=str).encode()
            hasher.update(raw)
        return hasher.hexdigest()

    def _check_convergence(self, files: dict) -> dict:
        """Structural integrity check on snapshot contents."""
        checks = {
            "has_manifest": "manifest.json" in files,
            "has_l1": any(k.startswith("l1_") for k in files),
            "has_l2": any(k.startswith("l2_") for k in files),
            "has_l3": "l3_runtime_config.json" in files,
            "has_tal": "tal_policy.json" in files,
            "has_integrity": True,
            "layer_count": 0,
        }
        if checks["has_l1"]:
            checks["layer_count"] += 1
        if checks["has_l2"]:
            checks["layer_count"] += 1
        if checks["has_l3"]:
            checks["layer_count"] += 1

        checks["converged"] = (
            checks["has_manifest"]
            and checks["has_l1"]
            and checks["has_l2"]
            and checks["has_l3"]
            and checks["has_tal"]
            and checks["layer_count"] == 3
        )
        return checks
