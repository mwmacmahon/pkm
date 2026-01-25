"""
History Tracker management for PKM intake processing.

This module handles all operations on the History Tracker files:
- Creating tracker files for new projects
- Adding entries to "Processed (Unmined)" section
- Removing entries from "Awaiting Processing" section
- Updating frontmatter timestamps

The tracker file format:
    ---
    version: 1.0.0
    updated: YYYY-MM-DD HH:MM
    type: tracker
    project: {project}
    ---
    # {Project} History Tracker

    ## Awaiting Processing
    | File | Description | Target Docs |
    |------|-------------|-------------|

    ## Processed (Unmined)
    | Date | Filename | Description | Target Docs | Notes |
    |------|----------|-------------|-------------|-------|

This module was recently updated to properly move entries from
"Awaiting Processing" to "Processed" when files are processed.

Usage:
    from helpers.tracker import update_tracker, ensure_tracker_exists
"""

import re
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

from .config import TRACKER_FILENAME, TRACKER_VERSION, REFERENCE_SUBDIR, PROJECT_TO_SCOPE


def get_current_timestamp() -> str:
    """
    Get current timestamp in YYYY-MM-DD HH:MM format.

    Returns:
        Formatted timestamp string
    """
    return datetime.now().strftime('%Y-%m-%d %H:%M')


def update_tracker_frontmatter(content: str) -> str:
    """
    Update the 'updated' timestamp in tracker frontmatter.

    Args:
        content: Full tracker file content

    Returns:
        Content with updated timestamp
    """
    new_timestamp = get_current_timestamp()
    return re.sub(
        r'(updated:\s*)[^\n]+',
        rf'\g<1>{new_timestamp}',
        content
    )


def get_tracker_path(pkm_root: Path, project: str) -> Path:
    """
    Get the path to the History Tracker for a project.

    Args:
        pkm_root: Root of the PKM repository
        project: Project name

    Returns:
        Path to the tracker file
    """
    return pkm_root / "projects" / project / REFERENCE_SUBDIR / TRACKER_FILENAME


def generate_frontmatter(file_type: str, project: str, filename_base: str) -> str:
    """
    Generate YAML frontmatter for output files with v6 tags.

    Args:
        file_type: One of 'reference-summary', 'reference-transcript', 'reference-raw'
        project: Project name (planning, work, home, personal)
        filename_base: The base filename (e.g., '2026-01-16-cursor-privacy')

    Returns:
        Frontmatter string including opening and closing ---
    """
    # Extract date from filename_base (expected format: YYYY-MM-DD-topic)
    date_match = re.match(r'^(\d{4}-\d{2}-\d{2})', filename_base)
    date_str = date_match.group(1) if date_match else get_current_timestamp().split()[0]

    # Map project to scope
    scope = PROJECT_TO_SCOPE.get(project, project)

    # Map file_type to v6 type tag
    type_mapping = {
        'reference-summary': 'summary',
        'reference-transcript': 'transcript',
        'reference-raw': 'transcript',  # raw is still a transcript variant
    }
    type_tag = type_mapping.get(file_type, 'reference')

    # Build tags list
    tags = [type_tag, scope, 'internal', 'unmined']

    return f"""---
version: 1.0.0
updated: {date_str}
type: {file_type}
project: {project}
tags: [{', '.join(tags)}]
---

"""


def ensure_tracker_exists(
    pkm_root: Path,
    project: str,
    logger: logging.Logger
) -> Path:
    """
    Create the History Tracker if it doesn't exist.

    Creates the tracker with proper initial structure including
    both "Awaiting Processing" and "Processed (Unmined)" sections.

    Args:
        pkm_root: Root of the PKM repository
        project: Project name
        logger: Logger for reporting

    Returns:
        Path to the tracker file (existing or newly created)
    """
    tracker_path = get_tracker_path(pkm_root, project)

    if not tracker_path.exists():
        timestamp = get_current_timestamp()
        initial_content = f"""---
version: {TRACKER_VERSION}
updated: {timestamp}
type: tracker
project: {project}
tags: []
---
# {project.title()} History Tracker

Conversations and artifacts queued for mining into reference docs.

---

## Awaiting Processing

Items in `intake/` that need to be processed into `history/`.

| File | Description | Target Docs |
|------|-------------|-------------|
| *(None yet)* | | |

---

## Processed (Unmined)

Items processed into `history/` but not yet mined for insights.

| Date | Filename | Description | Target Docs | Notes |
|------|----------|-------------|-------------|-------|
| *(None yet)* | | | | |

---

## Mined

Items fully mined - insights extracted into reference docs.

| Date | Filename | Description | Mined Into |
|------|----------|-------------|------------|
| *(None yet)* | | | |
"""
        tracker_path.parent.mkdir(parents=True, exist_ok=True)
        tracker_path.write_text(initial_content, encoding='utf-8')
        logger.info(f"  Created: {tracker_path.relative_to(pkm_root)}")

    return tracker_path


def update_tracker(
    pkm_root: Path,
    project: str,
    filename_base: str,
    brief_description: str,
    dry_run: bool,
    logger: logging.Logger
) -> bool:
    """
    Add entry to Processed section and remove from Awaiting section.

    This function:
    1. Finds any matching entry in "Awaiting Processing"
    2. Removes it from "Awaiting Processing"
    3. Adds a new entry to "Processed (Unmined)"
    4. Updates the frontmatter timestamp

    Matching logic:
    - Direct match on filename_base
    - Fuzzy match on date + slug words for legacy filenames

    Args:
        pkm_root: Root of the PKM repository
        project: Project name
        filename_base: The YYYY-MM-DD-slug format filename
        brief_description: One-line description for the entry
        dry_run: If True, don't actually write changes
        logger: Logger for reporting

    Returns:
        True if update succeeded, False otherwise
    """
    if dry_run:
        logger.info(f"  WOULD UPDATE tracker: {filename_base}")
        return False

    tracker_path = ensure_tracker_exists(pkm_root, project, logger)

    date_match = re.match(r'^(\d{4}-\d{2}-\d{2})', filename_base)
    date_str = date_match.group(1) if date_match else "unknown"

    safe_desc = brief_description.replace('|', '\\|') if brief_description else "(no description)"
    new_entry = f"| {date_str} | {filename_base} | {safe_desc} | | |"

    try:
        content = tracker_path.read_text(encoding='utf-8')
        lines = content.split('\n')

        # Track sections and indices
        awaiting_section_start = None
        awaiting_section_end = None
        processed_section_start = None
        processed_insert_idx = None
        in_awaiting = False
        in_processed = False
        lines_to_remove = []

        for i, line in enumerate(lines):
            # Track section boundaries
            if '## Awaiting Processing' in line:
                awaiting_section_start = i
                in_awaiting = True
                in_processed = False
            elif '## Processed (Unmined)' in line:
                if awaiting_section_end is None:
                    awaiting_section_end = i
                processed_section_start = i
                in_awaiting = False
                in_processed = True
            elif line.startswith('## ') and in_processed:
                in_processed = False
            elif line.startswith('## ') and in_awaiting:
                awaiting_section_end = i
                in_awaiting = False

            # Find where to insert in Processed section
            if in_processed and line.strip().startswith('|---') and processed_insert_idx is None:
                processed_insert_idx = i + 1

            # Check if this line in Awaiting section references our file
            # Match by filename_base or by original filename pattern
            if in_awaiting and line.strip().startswith('|'):
                # Check if this row contains our filename_base or a matching legacy filename
                if filename_base in line:
                    lines_to_remove.append(i)
                else:
                    # Also match "Legacy - ... - YYYY-MM-DD - slug" pattern
                    # Extract date from filename_base (YYYY-MM-DD-slug -> YYYY-MM-DD)
                    date_part = filename_base[:10] if len(filename_base) >= 10 else ""
                    slug_part = filename_base[11:] if len(filename_base) > 11 else ""
                    # Convert slug back to title-ish form for matching
                    if date_part and slug_part:
                        # Check if the line contains the date and a similar description
                        slug_words = slug_part.replace('-', ' ').lower()
                        line_lower = line.lower()
                        if date_part in line and any(word in line_lower for word in slug_words.split()[:2]):
                            lines_to_remove.append(i)

        # Check if already in Processed section
        already_in_processed = False
        if processed_section_start is not None:
            processed_content = '\n'.join(lines[processed_section_start:])
            if filename_base in processed_content:
                already_in_processed = True

        if already_in_processed and not lines_to_remove:
            logger.info(f"  Tracker already has entry for {filename_base} in Processed")
            return True

        # Remove lines from Awaiting Processing (in reverse order to preserve indices)
        for idx in sorted(lines_to_remove, reverse=True):
            removed_line = lines.pop(idx)
            logger.debug(f"  Removed from Awaiting: {removed_line.strip()[:60]}...")

        # Recalculate processed_insert_idx after removals
        if lines_to_remove:
            # Need to find insert index again
            in_processed = False
            processed_insert_idx = None
            for i, line in enumerate(lines):
                if '## Processed (Unmined)' in line:
                    in_processed = True
                elif in_processed and line.strip().startswith('|---'):
                    processed_insert_idx = i + 1
                    break
                elif in_processed and line.startswith('## '):
                    break

        # Add to Processed section if not already there
        if not already_in_processed:
            if processed_insert_idx is not None:
                if processed_insert_idx < len(lines) and '*(None yet)*' in lines[processed_insert_idx]:
                    lines[processed_insert_idx] = new_entry
                else:
                    lines.insert(processed_insert_idx, new_entry)
            else:
                logger.warning("  Could not find 'Processed (Unmined)' section")
                lines.append(new_entry)

        content = '\n'.join(lines)
        content = update_tracker_frontmatter(content)
        tracker_path.write_text(content, encoding='utf-8')

        if lines_to_remove:
            logger.info(f"  Updated tracker: moved {filename_base} from Awaiting to Processed")
        else:
            logger.info(f"  Updated tracker: {filename_base}")
        return True

    except Exception as e:
        logger.error(f"  Failed to update tracker: {e}")
        return False
