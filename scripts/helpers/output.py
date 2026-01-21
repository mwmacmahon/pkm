"""
Output file writing for PKM intake processing.

This module handles writing the processed output files to subfolders:
- history/summary/Summary - {filename_base}.md
- history/knowledge-capture/Transcript - {filename_base}.md
- history/raw/Raw - {filename_base}.md

It also handles moving processed input files to the processed/ subdirectory.

This module is fairly stable - the output format rarely changes.

Usage:
    from helpers.output import write_output_file, move_to_processed
"""

import logging
from pathlib import Path
from typing import Optional

from .config import HISTORY_SUBDIR, KNOWLEDGE_CAPTURE_SUBDIR, RAW_SUBDIR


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
    Write processed content to history subfolder.

    Creates files at:
    - history/summary/Summary - {filename_base}.md
    - history/knowledge-capture/Transcript - {filename_base}.md
    - history/raw/Raw - {filename_base}.md

    Args:
        project: Project name
        filename_base: The YYYY-MM-DD-slug base name
        file_type: One of "summary", "knowledge-capture", or "raw"
        content: Content to write
        pkm_root: Root of the PKM repository
        dry_run: If True, don't actually write
        logger: Logger for reporting

    Returns:
        Path to written file, or None if dry_run or error
    """
    # Map file_type to subdirectory and filename prefix
    type_mapping = {
        "summary": ("summary", "Summary"),
        "knowledge-capture": (KNOWLEDGE_CAPTURE_SUBDIR, "Transcript"),
        "raw": (RAW_SUBDIR, "Raw"),
    }

    subdir, prefix = type_mapping.get(file_type, (file_type, file_type.title()))
    output_dir = pkm_root / "projects" / project / HISTORY_SUBDIR / subdir
    output_path = output_dir / f"{prefix} - {filename_base}.md"

    if dry_run:
        logger.info(f"  WOULD WRITE: {output_path} ({len(content)} bytes)")
        return None

    output_dir.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding='utf-8')
    logger.info(f"  -> {output_path.relative_to(pkm_root)}")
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


def ensure_output_dir(pkm_root: Path, project: str) -> Path:
    """
    Ensure the history output directory exists.

    Args:
        pkm_root: Root of the PKM repository
        project: Project name

    Returns:
        Path to the history directory
    """
    output_dir = pkm_root / "projects" / project / HISTORY_SUBDIR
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
