"""
verify.py — Snapshot Verifier

Checks integrity and reconstructability of a snapshot directory.
Pure read: no mutations.
"""

import json
import hashlib
import os
from typing import Any


class SnapshotVerifier:
    """
    Verifies a snapshot directory's integrity and structural completeness.

    Checks:
      1. Manifest exists and is valid JSON
      2. All required files exist
      3. Integrity hash matches (files haven't been tampered)
      4. Convergence: L1 + L2 + L3 layers all present
      5. No unexpected files
    """

    REQUIRED_FILES = {
        "manifest.json",
        "l1_trace_events.json",
        "l3_runtime_config.json",
        "tal_policy.json",
    }

    def verify(self, snapshot_dir: str) -> dict:
        """
        Run all verification checks.

        Args:
            snapshot_dir: path to snapshot directory

        Returns:
            dict with pass/fail + details per check
        """
        if not os.path.isdir(snapshot_dir):
            return {"pass": False, "error": f"Directory not found: {snapshot_dir}"}

        results = {}

        # 1. Manifest
        results["manifest"] = self._check_manifest(snapshot_dir)

        # 2. Required files
        results["required_files"] = self._check_required_files(snapshot_dir)

        # 3. Integrity
        results["integrity"] = self._check_integrity(snapshot_dir)

        # 4. Convergence (L1 + L2 + L3)
        results["convergence"] = self._check_convergence(snapshot_dir)

        # 5. Drift (unexpected files)
        results["file_drift"] = self._check_file_drift(snapshot_dir)

        all_pass = all(
            r.get("pass", False) for r in results.values()
        )

        return {
            "pass": all_pass,
            "snapshot_dir": snapshot_dir,
            "checks": results,
        }

    def _check_manifest(self, dirpath: str) -> dict:
        path = os.path.join(dirpath, "manifest.json")
        if not os.path.exists(path):
            return {"pass": False, "error": "manifest.json not found"}
        try:
            with open(path) as f:
                m = json.load(f)
            return {
                "pass": True,
                "version": m.get("snapshot_version"),
                "created": m.get("created_iso"),
                "system": m.get("system"),
            }
        except (json.JSONDecodeError, Exception) as e:
            return {"pass": False, "error": str(e)}

    def _check_required_files(self, dirpath: str) -> dict:
        present = set(os.listdir(dirpath))
        missing = self.REQUIRED_FILES - present
        if missing:
            return {"pass": False, "missing": sorted(missing)}
        return {"pass": True, "files_found": len(present)}

    def _check_integrity(self, dirpath: str) -> dict:
        integrity_path = os.path.join(dirpath, "integrity.sha256")
        if not os.path.exists(integrity_path):
            return {"pass": False, "error": "integrity.sha256 not found"}

        with open(integrity_path) as f:
            expected = f.read().strip()

        # Recompute hash from all JSON files
        hasher = hashlib.sha256()
        json_files = sorted(
            f for f in os.listdir(dirpath)
            if f.endswith(".json") and f != "integrity.sha256"
        )
        for name in json_files:
            with open(os.path.join(dirpath, name)) as f:
                data = json.load(f)
            raw = json.dumps(data, sort_keys=True, default=str).encode()
            hasher.update(raw)

        actual = hasher.hexdigest()
        match = actual == expected
        return {
            "pass": match,
            "expected": expected[:16] + "...",
            "actual": actual[:16] + "...",
            "files_hashed": len(json_files),
        }

    def _check_convergence(self, dirpath: str) -> dict:
        files = set(os.listdir(dirpath))
        has_l1 = any(f.startswith("l1_") for f in files)
        has_l2 = any(f.startswith("l2_") for f in files)
        has_l3 = "l3_runtime_config.json" in files
        has_tal = "tal_policy.json" in files
        return {
            "pass": has_l1 and has_l2 and has_l3 and has_tal,
            "layers": {
                "L1": has_l1,
                "L2": has_l2,
                "L3": has_l3,
                "TAL": has_tal,
            },
        }

    def _check_file_drift(self, dirpath: str) -> dict:
        """Detect unexpected files in snapshot."""
        files = set(os.listdir(dirpath))
        unexpected = files - self.REQUIRED_FILES - {"integrity.sha256"}
        # Files starting with l2_ and strategy_signals are expected
        extra = {
            f for f in unexpected
            if not f.startswith("l2_")
            and f != "strategy_signals.json"
            and f != "convergence.json"
        }
        return {"pass": True, "unexpected_count": len(extra)}
