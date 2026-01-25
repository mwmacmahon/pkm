"""
Sync configuration for cross-project syncing.

This module defines rules for syncing content between projects.
Edit CROSS_PROJECT_RULES to add new cross-project sync relationships.
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class CrossProjectRule:
    """
    A rule for syncing content from one project to another.

    Attributes:
        from_project: Source project name, or "*" for all projects except target
        to_project: Destination project name
        sources: List of (subdir, glob_pattern) tuples to match files
        prefix: Prefix for destination filenames. Defaults to from_project.upper()
        excludes: List of exact filenames to exclude from sync
    """
    from_project: str
    to_project: str
    sources: list[tuple[str, str]]
    prefix: Optional[str] = None
    excludes: list[str] = field(default_factory=list)


# Cross-project sync rules
# Each rule syncs matched files FROM from_project TO to_project's claude_sync/
CROSS_PROJECT_RULES: list[CrossProjectRule] = [
    # Home reference docs -> Personal claude_sync/
    # Gives Personal project visibility into Home scope (actual docs, not meta files)
    CrossProjectRule(
        from_project="home",
        to_project="personal",
        sources=[
            ("reference", "*.md"),
        ],
        prefix="HOME",
        excludes=[
            "Quick Start.md",
        ],
    ),

    # Personal reference docs -> Home claude_sync/
    # Gives Home project visibility into Personal scope (bidirectional with above)
    CrossProjectRule(
        from_project="personal",
        to_project="home",
        sources=[
            ("reference", "*.md"),
        ],
        prefix="PERSONAL",
        excludes=[
            "Document Inventory.md",
            "History Tracker.md",
            "Quick Start.md",
        ],
    ),

    # Home -> Planning claude_sync/
    # Planning gets visibility for system-level work
    CrossProjectRule(
        from_project="home",
        to_project="planning",
        sources=[
            ("prompts", "Prompt - *.md"),
            ("reference", "Document Inventory.md"),
            ("reference", "History Tracker.md"),
            ("reference", "Quick Start.md"),
        ],
    ),

    # Work -> Planning claude_sync/
    CrossProjectRule(
        from_project="work",
        to_project="planning",
        sources=[
            ("prompts", "Prompt - *.md"),
            ("reference", "Document Inventory.md"),
            ("reference", "History Tracker.md"),
            ("reference", "Quick Start.md"),
        ],
    ),

    # Personal -> Planning claude_sync/
    # ONLY prompts - no reference docs for privacy
    CrossProjectRule(
        from_project="personal",
        to_project="planning",
        sources=[
            ("prompts", "Prompt - *.md"),
        ],
    ),
]
