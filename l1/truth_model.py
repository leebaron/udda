"""
truth_model.py — L1 Canonical Truth Data Model

Defines the canonical schema for task, role, and system config.
Only L1 sources (Notion / Primary DB) produce these models.
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Task:
    """A production task from Notion (L1 canonical source)."""
    title: str
    status: str = "PENDING"  # PENDING | IN_PROGRESS | DONE
    progress: str = ""
    source: str = "notion"
    category: str = ""
    estimate_hours: Optional[int] = None
    tags: list = field(default_factory=list)


@dataclass
class Role:
    """A GSAI role definition from Notion (L1 canonical source)."""
    code: str
    title: str
    category: str
    page_id: str
    description: str = ""


@dataclass
class SystemConfig:
    """System configuration from Notion (L1 canonical source)."""
    key: str
    value: str
    source: str = "notion"
