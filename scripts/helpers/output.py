"""
Output file writing for PKM intake processing (v6 structure).

This module handles writing processed output files to the v6 flat structure:
- reference/captured/YYYY-MM/YYYY-MM-DD-slug/transcript.md
- reference/captured/YYYY-MM/YYYY-MM-DD-slug/summary.md
- reference/captured/YYYY-MM/YYYY-MM-DD-slug/raw.md
- reference/captured/YYYY-MM/YYYY-MM-DD-slug/transcript-lite.md (if applicable)

It also:
- Copies unmined transcripts to knowledge-capture/YYYY-MM/ (mining queue)
- Handles moving processed input files to the processed/ subdirectory

Usage:
    from helpers.output import write_output_file, move_to_processed, copy_to_mining_queue
"""

import logging
import re
from pathlib import Path
from typing import Optional

from .config import (
    PKM_ROOT,
    REFERENCE_DIR,
    CAPTURED_DIR,
    KNOWLEDGE_CAPTURE_DIR,
)


def extract_date_from_slug(filename_base: str) -> tuple[str, str]:
    """
    Extract YYYY-MM and full slug from filename base.

    Args:
        filename_base: The YYYY-MM-DD-slug base name

    Returns:
        Tuple of (month_dir, slug) e.g. ("2026-01", "2026-01-23-topic")
    """
    # Extract YYYY-MM from the start
    match = re.match(r'^(\d{4}-\d{2})-\d{2}', filename_base)
    if match:
        month_dir = match.group(1)
    else:
        # Fallback: use current date structure
        from datetime import datetime
        month_dir = datetime.now().strftime("%Y-%m")

    return month_dir, filename_base


def write_output_file(
    project: str,
    filename_base: str,
    file_type: str,
    content: str,
    pkm_root: Path,
    dry_run: bool,
    logger: logging.Logger
) -> Optional[Path]:
    """
    Write processed content to v6 reference structure.

    Creates files at:
    - reference/captured/YYYY-MM/YYYY-MM-DD-slug/transcript.md
    - reference/captured/YYYY-MM/YYYY-MM-DD-slug/summary.md
    - reference/captured/YYYY-MM/YYYY-MM-DD-slug/raw.md

    Args:
        project: Project name (used for context tag, not path)
        filename_base: The YYYY-MM-DD-slug base name
        file_type: One of "summary", "transcript", or "raw"
        content: Content to write
        pkm_root: Root of the PKM repository
        dry_run: If True, don't actually write
        logger: Logger for reporting

    Returns:
        Path to written file, or None if dry_run or error
    """
    # Map file_type to output filename
    type_to_filename = {
        "summary": "summary.md",
        "transcript": "transcript.md",
        "raw": "raw.md",
        "transcript-lite": "transcript-lite.md",
    }

    if file_type not in type_to_filename:
        logger.error(f"  Unknown file type: {file_type}")
        return None

    # Extract month directory and build path
    month_dir, slug = extract_date_from_slug(filename_base)

    # v6 structure: reference/captured/YYYY-MM/YYYY-MM-DD-slug/
    output_dir = pkm_root / "reference" / "captured" / month_dir / slug
    output_filename = type_to_filename[file_type]
    output_path = output_dir / output_filename

    if dry_run:
        logger.info(f"  WOULD WRITE: {output_path.relative_to(pkm_root)} ({len(content)} bytes)")
        return None

    output_dir.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding='utf-8')
    logger.info(f"  -> {output_path.relative_to(pkm_root)}")
    return output_path


def copy_to_mining_queue(
    project: str,
    filename_base: str,
    content: str,
    pkm_root: Path,
    dry_run: bool,
    logger: logging.Logger
) -> Optional[Path]:
    """
    Copy a transcript to the knowledge-capture/ mining queue.

    The mining queue is at: knowledge-capture/YYYY-MM/YYYY-MM-DD-slug.md

    Args:
        project: Project name (used for context, not path)
        filename_base: The YYYY-MM-DD-slug base name
        content: Transcript content to write
        pkm_root: Root of the PKM repository
        dry_run: If True, don't actually write
        logger: Logger for reporting

    Returns:
        Path to written file, or None if dry_run or error
    """
    # Extract month directory
    month_dir, slug = extract_date_from_slug(filename_base)

    # v6 structure: knowledge-capture/YYYY-MM/YYYY-MM-DD-slug.md
    output_dir = pkm_root / "knowledge-capture" / month_dir
    output_path = output_dir / f"{slug}.md"

    if dry_run:
        logger.info(f"  WOULD COPY to mining queue: {output_path.relative_to(pkm_root)}")
        return None

    output_dir.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding='utf-8')
    logger.info(f"  -> mining queue: {output_path.relative_to(pkm_root)}")
    return output_path


def move_to_processed(
    input_path: Path,
    dry_run: bool,
    logger: logging.Logger
) -> bool:
    """
    Move a processed intake file to the processed/ subdirectory.

    Creates processed/ directory if it doesn't exist, including
    ignore files for Cursor and Claude Code indexing.

    Args:
        input_path: Path to the intake file
        dry_run: If True, don't actually move
        logger: Logger for reporting

    Returns:
        True if moved successfully, False otherwise
    """
    processed_dir = input_path.parent / "processed"
    dest_path = processed_dir / input_path.name

    if dry_run:
        logger.info(f"  WOULD MOVE: {input_path.name} -> processed/")
        return False

    try:
        # Create processed dir with ignore files if it doesn't exist
        if not processed_dir.exists():
            processed_dir.mkdir(parents=True)
            # Create ignore files to prevent Cursor and Claude Code from indexing
            (processed_dir / ".cursorignore").write_text("*\n", encoding='utf-8')
            (processed_dir / ".cursorindexingignore").write_text("*\n", encoding='utf-8')
            (processed_dir / ".claudeignore").write_text("*\n", encoding='utf-8')
            logger.info(f"  Created: processed/ with ignore files")

        input_path.rename(dest_path)
        logger.info(f"  Moved: {input_path.name} -> processed/")
        return True
    except Exception as e:
        logger.error(f"  Failed to move {input_path.name}: {e}")
        return False


def ensure_output_dir(pkm_root: Path, project: str = None) -> Path:
    """
    Ensure the reference output directory exists.

    For v6, this just ensures reference/ exists (no project nesting).

    Args:
        pkm_root: Root of the PKM repository
        project: Project name (ignored in v6, kept for API compatibility)

    Returns:
        Path to the reference directory
    """
    output_dir = pkm_root / "reference"
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir


def ensure_captured_dir(pkm_root: Path, month: str) -> Path:
    """
    Ensure the captured month directory exists.

    Args:
        pkm_root: Root of the PKM repository
        month: Month string in YYYY-MM format

    Returns:
        Path to the captured month directory
    """
    output_dir = pkm_root / "reference" / "captured" / month
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir


def ensure_processed_dir(intake_dir: Path) -> Path:
    """
    Ensure the processed/ subdirectory exists within intake/.

    Args:
        intake_dir: Path to the intake directory

    Returns:
        Path to the processed subdirectory
    """
    processed_dir = intake_dir / "processed"
    if not processed_dir.exists():
        processed_dir.mkdir(parents=True)
        # Create ignore files
        (processed_dir / ".cursorignore").write_text("*\n", encoding='utf-8')
        (processed_dir / ".cursorindexingignore").write_text("*\n", encoding='utf-8')
        (processed_dir / ".claudeignore").write_text("*\n", encoding='utf-8')
    return processed_dir
