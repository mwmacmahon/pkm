#!/usr/bin/env python3
"""
sync-projects.py

Syncs content TO project claude_sync/ directories:
1. Shared prompts from pkm/prompts/ -> each project's claude_sync/
2. PKM System Reference from docs/ -> each project's claude_sync/
3. Project's own content (prompts/, reference/) -> that project's claude_sync/
4. Key files from other projects -> planning's claude_sync/ (with project prefix)

The claude_sync/ folder is what gets loaded into Claude Projects. It contains:
- Shared prompts (same across all projects)
- PKM System Reference (same across all projects)
- Project-specific prompt (e.g., Prompt - Work.md)
- Project-specific reference docs (Document Inventory, History Tracker, etc.)

Planning's claude_sync/ also gets cross-project files like:
- "WORK - Prompt - Work.md", "HOME - Quick Start.md", etc.

Auto-detects which projects exist locally (handles omitted projects for privacy).

Usage:
    python sync-projects.py [--dry-run] [--verbose] [--summaries {all,unmined,none}]
"""

import os
import sys
import shutil
import argparse
from pathlib import Path
from datetime import datetime

# Add helpers to path for sync_config import
sys.path.insert(0, str(Path(__file__).parent))
from helpers.sync_config import CROSS_PROJECT_RULES, CrossProjectRule

# Configuration - script auto-detects PKM_ROOT relative to itself
SCRIPT_DIR = Path(__file__).parent.resolve()
PKM_ROOT = SCRIPT_DIR.parent
SHARED_PROMPTS_DIR = PKM_ROOT / "prompts"
DOCS_DIR = PKM_ROOT / "docs"
PROJECTS_DIR = PKM_ROOT / "projects"
SYNC_SUBDIR = "claude_sync"

# Files to sync TO each project's claude_sync/
SHARED_PROMPTS = [
    "Prompt - Export.md",
    "Prompt - Transcription.md",
    "Prompt - Sanitization.md",
    "Prompt - Desanitization.md",
    "Prompt - Reference Doc Create Update.md",
    "Prompt - Incognito Primer.md",
    "Prompt - Reminders Integration.md",
    "Template - Sanitization Key.md",
]

# Reference docs to sync TO each project's claude_sync/
SHARED_DOCS = [
    "PKM System Reference.md",
]

# Files to sync FROM other projects TO planning's claude_sync/ (with project prefix)
# These are the only files that get aggregated for cross-project visibility
PROJECT_CONTENT_FILES = [
    ("prompts", "Prompt - *.md"),      # Project prompts
    ("reference", "Document Inventory.md"),
    ("reference", "History Tracker.md"),
    ("reference", "Quick Start.md"),
]


def discover_projects(projects_dir: Path) -> list:
    """Find all project directories that exist locally."""
    if not projects_dir.exists():
        return []

    projects = []
    for item in projects_dir.iterdir():
        if item.is_dir() and not item.name.startswith('.'):
            projects.append(item.name)

    return sorted(projects)


def strip_frontmatter(content: str) -> str:
    """Remove YAML frontmatter from markdown content."""
    if not content.startswith('---'):
        return content

    # Find the closing ---
    lines = content.split('\n')
    in_frontmatter = False
    end_idx = 0

    for i, line in enumerate(lines):
        if line.strip() == '---':
            if not in_frontmatter:
                in_frontmatter = True
            else:
                end_idx = i + 1
                break

    if end_idx > 0:
        # Skip any blank lines after frontmatter
        while end_idx < len(lines) and not lines[end_idx].strip():
            end_idx += 1
        return '\n'.join(lines[end_idx:])

    return content


def sync_file(src: Path, dest: Path, dry_run: bool, verbose: bool) -> bool:
    """
    Copy a single file if it's newer or doesn't exist at destination.
    Returns True if file was copied, False otherwise.
    """
    if not src.exists():
        if verbose:
            print(f"    SKIP (missing): {src.name}")
        return False

    needs_copy = False
    reason = ""

    if not dest.exists():
        needs_copy = True
        reason = "new"
    else:
        src_mtime = src.stat().st_mtime
        dest_mtime = dest.stat().st_mtime
        if src_mtime > dest_mtime:
            needs_copy = True
            reason = "updated"

    # Show dest name if different from src (e.g., prefixed files)
    display_name = dest.name if dest.name != src.name else src.name

    if needs_copy:
        if dry_run:
            print(f"    WOULD COPY ({reason}): {display_name}")
        else:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)
            if verbose:
                print(f"    COPIED ({reason}): {display_name}")
        return True
    else:
        if verbose:
            print(f"    SKIP (current): {display_name}")
        return False


def sync_shared_to_project(project_name: str, dry_run: bool, verbose: bool) -> dict:
    """Sync shared prompts and docs TO a project's claude_sync directory."""
    project_sync_dir = PROJECTS_DIR / project_name / SYNC_SUBDIR

    # Create sync dir if it doesn't exist
    if not project_sync_dir.exists():
        if dry_run:
            print(f"    WOULD CREATE: {project_sync_dir}")
        else:
            project_sync_dir.mkdir(parents=True, exist_ok=True)
            if verbose:
                print(f"    CREATED: {project_sync_dir}")

    stats = {"copied": 0, "skipped": 0, "missing": 0}

    # Sync shared prompts
    for prompt_name in SHARED_PROMPTS:
        src = SHARED_PROMPTS_DIR / prompt_name
        dest = project_sync_dir / prompt_name

        if not src.exists():
            stats["missing"] += 1
            if verbose:
                print(f"    MISSING: {prompt_name}")
            continue

        if sync_file(src, dest, dry_run, verbose):
            stats["copied"] += 1
        else:
            stats["skipped"] += 1

    # Sync shared docs
    for doc_name in SHARED_DOCS:
        src = DOCS_DIR / doc_name
        dest = project_sync_dir / doc_name

        if not src.exists():
            stats["missing"] += 1
            if verbose:
                print(f"    MISSING: {doc_name}")
            continue

        if sync_file(src, dest, dry_run, verbose):
            stats["copied"] += 1
        else:
            stats["skipped"] += 1

    return stats


def create_truncated_prompt(project_name: str, dry_run: bool, verbose: bool) -> bool:
    """
    Create _truncated_prompt.md - the project prompt without frontmatter.
    Useful for copy-pasting into Claude Projects GUI.
    Returns True if file was created/updated.
    """
    project_dir = PROJECTS_DIR / project_name
    project_sync_dir = project_dir / SYNC_SUBDIR
    prompts_dir = project_dir / "prompts"

    # Find the project prompt
    prompt_pattern = f"Prompt - {project_name.title()}.md"
    prompt_files = list(prompts_dir.glob(prompt_pattern))

    if not prompt_files:
        # Try case-insensitive
        for f in prompts_dir.glob("Prompt - *.md"):
            if project_name.lower() in f.name.lower():
                prompt_files = [f]
                break

    if not prompt_files:
        if verbose:
            print(f"    No project prompt found for {project_name}")
        return False

    src_file = prompt_files[0]
    dest_file = project_sync_dir / "_truncated_prompt.md"

    # Check if we need to update
    needs_update = False
    if not dest_file.exists():
        needs_update = True
    else:
        if src_file.stat().st_mtime > dest_file.stat().st_mtime:
            needs_update = True

    if not needs_update:
        if verbose:
            print(f"    SKIP (current): _truncated_prompt.md")
        return False

    if dry_run:
        print(f"    WOULD CREATE: _truncated_prompt.md")
        return True

    # Read, strip frontmatter, write
    content = src_file.read_text(encoding='utf-8')
    truncated = strip_frontmatter(content)

    project_sync_dir.mkdir(parents=True, exist_ok=True)
    dest_file.write_text(truncated, encoding='utf-8')

    if verbose:
        print(f"    CREATED: _truncated_prompt.md")

    return True


def sync_project_own_content(project_name: str, dry_run: bool, verbose: bool,
                             summary_mode: str = "all") -> dict:
    """
    Sync a project's own content TO its claude_sync directory.
    This includes project-specific prompts, reference docs, and transcript summaries.

    summary_mode options:
      - "all": Sync all summaries including mined (recursive)
      - "unmined": Only sync summaries not in mined/ subdirectory
      - "none": Don't sync any transcript summaries
    """
    project_dir = PROJECTS_DIR / project_name
    project_sync_dir = project_dir / SYNC_SUBDIR

    # Create sync dir if it doesn't exist
    if not project_sync_dir.exists():
        if dry_run:
            print(f"    WOULD CREATE: {project_sync_dir}")
        else:
            project_sync_dir.mkdir(parents=True, exist_ok=True)
            if verbose:
                print(f"    CREATED: {project_sync_dir}")

    stats = {"copied": 0, "skipped": 0}

    # Sync from prompts/ and reference/
    for subdir in ["prompts", "reference"]:
        src_dir = project_dir / subdir
        if not src_dir.exists():
            continue

        for src_file in src_dir.glob("*.md"):
            # Skip hidden files
            if src_file.name.startswith('.'):
                continue

            dest_file = project_sync_dir / src_file.name

            if sync_file(src_file, dest_file, dry_run, verbose):
                stats["copied"] += 1
            else:
                stats["skipped"] += 1

    # Sync history content based on mode
    # Summaries live in history/summary/ (unmined) and history/mined/ (mined)
    # Knowledge-capture files (Transcript -, Artifact -) live in history/knowledge-capture/
    # Raw files are NOT synced (claudeignored)
    history_dir = project_dir / "history"
    if history_dir.exists() and summary_mode != "none":
        patterns = []
        if summary_mode == "all":
            # Both summary/ and mined/ subdirectories, plus knowledge-capture/
            patterns = [
                "summary/Summary - *.md",
                "mined/Summary - *.md",
                "knowledge-capture/Transcript - *.md",
                "knowledge-capture/Artifact - *.md",
            ]
        else:  # "unmined"
            # Only summary/ and knowledge-capture/ (not mined/)
            patterns = [
                "summary/Summary - *.md",
                "knowledge-capture/Transcript - *.md",
                "knowledge-capture/Artifact - *.md",
            ]

        for pattern in patterns:
            for src_file in history_dir.glob(pattern):
                if src_file.name.startswith('.'):
                    continue

                dest_file = project_sync_dir / src_file.name

                if sync_file(src_file, dest_file, dry_run, verbose):
                    stats["copied"] += 1
                else:
                    stats["skipped"] += 1

    # Create truncated prompt for easy GUI copy-paste
    if create_truncated_prompt(project_name, dry_run, verbose):
        stats["copied"] += 1
    else:
        stats["skipped"] += 1

    return stats


def sync_cross_project_rules(projects: list, dry_run: bool, verbose: bool) -> dict:
    """
    Execute cross-project sync rules from CROSS_PROJECT_RULES config.

    Handles:
    - Specific project-to-project rules (e.g., home -> planning)
    - Wildcard "*" source (all projects except target)
    - File prefixing with source project name
    """
    stats = {"copied": 0, "skipped": 0}

    for rule in CROSS_PROJECT_RULES:
        # Skip rules where target project doesn't exist locally
        if rule.to_project not in projects:
            if verbose:
                print(f"  SKIP rule: {rule.from_project} -> {rule.to_project} (target not found)")
            continue

        dest_sync_dir = PROJECTS_DIR / rule.to_project / SYNC_SUBDIR

        # Determine source projects
        if rule.from_project == "*":
            source_projects = [p for p in projects if p != rule.to_project]
            rule_label = f"* -> {rule.to_project}"
        else:
            if rule.from_project not in projects:
                if verbose:
                    print(f"  SKIP rule: {rule.from_project} -> {rule.to_project} (source not found)")
                continue
            source_projects = [rule.from_project]
            rule_label = f"{rule.from_project} -> {rule.to_project}"

        print(f"  Cross-project: {rule_label}")

        for src_project in source_projects:
            project_dir = PROJECTS_DIR / src_project
            prefix = rule.prefix if rule.prefix else src_project.upper()
            proj_stats = {"copied": 0, "skipped": 0}

            for subdir, pattern in rule.sources:
                src_dir = project_dir / subdir
                if not src_dir.exists():
                    continue

                for src_file in src_dir.glob(pattern):
                    if src_file.name.startswith('.'):
                        continue

                    # Check excludes list
                    if src_file.name in rule.excludes:
                        continue

                    dest_name = f"{prefix} - {src_file.name}"
                    dest_file = dest_sync_dir / dest_name

                    if sync_file(src_file, dest_file, dry_run, verbose):
                        proj_stats["copied"] += 1
                    else:
                        proj_stats["skipped"] += 1

            # Show per-project stats for wildcard rules
            if rule.from_project == "*":
                print(f"    [{src_project}] {proj_stats['copied']} copied, {proj_stats['skipped']} current")

            # Accumulate totals
            stats["copied"] += proj_stats["copied"]
            stats["skipped"] += proj_stats["skipped"]

        # Show stats for single-project rules
        if rule.from_project != "*":
            print(f"    {stats['copied']} copied, {stats['skipped']} current")

    return stats


def main():
    parser = argparse.ArgumentParser(
        description="Sync shared content to projects and aggregate project content",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
What gets synced:

Phase 1 - TO each project's claude_sync/:
  - Shared prompts from pkm/prompts/
  - PKM System Reference from pkm/docs/

Phase 2 - TO each project's claude_sync/:
  - Project-specific prompt (e.g., Prompt - Work.md) from prompts/
  - Reference docs (Document Inventory, History Tracker, etc.) from reference/
  - Transcript summaries (controlled by --summaries flag)

Phase 3 - Cross-project sync (from helpers/sync_config.py):
  - Configurable rules for syncing between projects
  - Default: All projects -> Planning for cross-project visibility
  - Files prefixed with source project name (e.g., "HOME - Quick Start.md")
  - Edit scripts/helpers/sync_config.py to add new rules

Summary modes (--summaries):
  - all (default): Include summaries and knowledge-capture from history/ and history/mined/
  - unmined: Only include summaries and knowledge-capture from history/ (not mined/)
  - none: Don't sync any history content
        """
    )
    parser.add_argument("--dry-run", "-n", action="store_true",
                        help="Show what would be done without doing it")
    parser.add_argument("--verbose", "-v", action="store_true",
                        help="Show detailed output")
    parser.add_argument("--summaries", "-s", choices=["all", "unmined", "none"],
                        default="all",
                        help="Transcript summary sync mode: all (default), unmined, or none")
    args = parser.parse_args()

    print(f"PKM Project Sync - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    if args.dry_run:
        print("DRY RUN - no changes will be made")
    print(f"Summary mode: {args.summaries}")
    print()

    print(f"PKM Root: {PKM_ROOT}")
    print()

    # Check paths exist
    if not PKM_ROOT.exists():
        print(f"ERROR: PKM root not found: {PKM_ROOT}")
        return 1

    # Discover projects
    projects = discover_projects(PROJECTS_DIR)
    if not projects:
        print(f"WARNING: No projects found in {PROJECTS_DIR}")
        return 0

    print(f"Found projects: {', '.join(projects)}")
    print()

    # Phase 1: Sync shared content TO each project's claude_sync/
    print("=" * 50)
    print("PHASE 1: Sync shared content TO projects' claude_sync/")
    print("=" * 50)
    print()

    total_shared_stats = {"copied": 0, "skipped": 0, "missing": 0}

    for project in projects:
        print(f"[{project}] shared prompts + docs")
        stats = sync_shared_to_project(project, args.dry_run, args.verbose)

        for key in total_shared_stats:
            total_shared_stats[key] += stats[key]

        if not args.verbose:
            print(f"    {stats['copied']} copied, {stats['skipped']} current, {stats['missing']} missing")
        print()

    # Phase 2: Sync each project's own content TO its claude_sync/
    print("=" * 50)
    summary_label = {"all": "+ all summaries", "unmined": "+ unmined summaries", "none": "(no summaries)"}
    print(f"PHASE 2: Sync project-specific content TO claude_sync/ {summary_label[args.summaries]}")
    print("=" * 50)
    print()

    total_own_stats = {"copied": 0, "skipped": 0}

    for project in projects:
        print(f"[{project}] prompts/ + reference/")
        stats = sync_project_own_content(project, args.dry_run, args.verbose, args.summaries)

        for key in total_own_stats:
            total_own_stats[key] += stats[key]

        if not args.verbose:
            print(f"    {stats['copied']} copied, {stats['skipped']} current")
        print()

    # Phase 3: Cross-project sync (configurable rules)
    print("=" * 50)
    print("PHASE 3: Cross-project sync (from helpers/sync_config.py)")
    print("=" * 50)
    print()

    cross_stats = sync_cross_project_rules(projects, args.dry_run, args.verbose)
    print()

    # Summary
    print("=" * 50)
    print("SUMMARY")
    print("=" * 50)
    print(f"Phase 1 - Shared -> claude_sync/: {total_shared_stats['copied']} copied, {total_shared_stats['skipped']} current")
    print(f"Phase 2 - Project own -> claude_sync/: {total_own_stats['copied']} copied, {total_own_stats['skipped']} current")
    print(f"Phase 3 - Cross-project sync: {cross_stats['copied']} copied, {cross_stats['skipped']} current")

    if total_shared_stats['missing'] > 0:
        print(f"\nNOTE: {total_shared_stats['missing']} shared files not found")
        print("Check that files exist in prompts/ and docs/")

    return 0


if __name__ == "__main__":
    exit(main())
