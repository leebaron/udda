#!/usr/bin/env python3
"""
snapshot_commit.py — Bind system snapshot to git commit

Creates a snapshot and records the git commit hash + timestamp
inside the snapshot manifest for full traceability.

Usage:
  python tools/snapshot_commit.py [output_dir]
  python tools/snapshot_commit.py snapshots/2026-06-16T23-20
"""

import sys
import os
import subprocess
import json
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gen_snapshot import generate


def get_git_info():
    """Get current git commit hash and branch."""
    try:
        commit = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            capture_output=True, text=True, check=True
        ).stdout.strip()
        branch = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True, text=True, check=True
        ).stdout.strip()
        dirty = subprocess.run(
            ["git", "status", "--porcelain"],
            capture_output=True, text=True, check=True
        ).stdout.strip() != ""
        return {
            "commit": commit,
            "commit_short": commit[:12],
            "branch": branch,
            "dirty": dirty,
        }
    except (subprocess.CalledProcessError, FileNotFoundError):
        return {"commit": "none", "commit_short": "none", "branch": "none", "dirty": False}


def bind(output_dir: str = ""):
    """Generate snapshot and write git binding into manifest."""
    git = get_git_info()
    git_label = f"{git['branch']} @ {git['commit_short']}"
    if git['dirty']:
        git_label += " (dirty)"
    print(f"[Git] {git_label}")

    path = generate(output_dir)

    # Update manifest with git binding
    manifest_path = os.path.join(path, "manifest.json")
    if os.path.exists(manifest_path):
        with open(manifest_path) as f:
            manifest = json.load(f)
        manifest["git"] = git
        manifest["snapshot_version"] = "1.0-git"
        with open(manifest_path, "w") as f:
            json.dump(manifest, f, indent=2, ensure_ascii=False)
        print(f"[Bind] Commit {git['commit_short']} written to manifest")

    # Write git state file
    git_state = {
        "snapshot_path": path,
        "git": git,
        "created_iso": datetime.utcnow().isoformat() + "Z",
    }
    git_state_path = os.path.join(path, "git_state.json")
    with open(git_state_path, "w") as f:
        json.dump(git_state, f, indent=2)
    print(f"[Bind] git_state.json written")

    print(f"\n✅ Snapshot bound to git: {path}")
    print(f"   Branch: {git['branch']}  Commit: {git['commit_short']}")
    return path


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else ""
    bind(path)
