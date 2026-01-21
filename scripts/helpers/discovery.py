"""
File discovery and git status checking for PKM intake processing.

This module handles finding intake files across projects and checking
their git status to ensure we only process committed files (by default).

Contents:
    - discover_intake_files(): Find all .md files in intake/ folders
    - is_new_format_file(): Check if file has EXPORT CONFIG block
    - check_git_status(): Determine if files are committed/modified/untracked

The git safety check prevents processing uncommitted files, which could
lead to data loss if something goes wrong. Use --force to override.

Usage:
    from helpers.discovery import discover_intake_files, check_git_status

    files = discover_intake_files(pkm_root)
"""

import subprocess
import logging
from pathlib import Path
from typing import List, Optional, Tuple

from .config import INTAKE_SUBDIR, PROJECTS, CONFIG_START_MARKER


def discover_intake_files(
    pkm_root: Path,
    projects: List[str] = None,
    target_project: Optional[str] = None
) -> List[Path]:
    """
    Scan project intake folders for markdown/text files.

    Args:
        pkm_root: Root of the PKM repository
        projects: List of project names to scan (defaults to PROJECTS)
        target_project: If provided, only scan this project

    Returns:
        List of file paths sorted by modification time (oldest first)
    """
    if projects is None:
        projects = PROJECTS

    files = []
    search_projects = [target_project] if target_project else projects

    for project in search_projects:
        intake_dir = pkm_root / "projects" / project / INTAKE_SUBDIR
        if not intake_dir.exists():
            continue

        for file in intake_dir.glob("*"):
            if file.suffix.lower() in ['.md', '.txt'] and not file.name.startswith('.'):
                files.append(file)

    return sorted(files, key=lambda f: f.stat().st_mtime)


def is_new_format_file(content: str) -> bool:
    """Check if file contains an EXPORT CONFIG block (labeled or plain)."""
    # Check for both plain and labeled markers
    # Plain: === EXPORT CONFIG ===
    # Labeled: === EXPORT CONFIG (Work) ===
    return "=== EXPORT CONFIG" in content


def check_git_status(
    file_path: Path,
    pkm_root: Path,
    logger: logging.Logger
) -> Tuple[bool, str]:
    """
    Check if a file is committed to git.

    Args:
        file_path: Path to the file to check
        pkm_root: Root of the PKM repository (for git commands)
        logger: Logger for warnings

    Returns:
        Tuple of (is_committed, status_string)
        - is_committed: True if safe to process (committed or not in git repo)
        - status_string: Human-readable status description
    """
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--git-dir"],
            cwd=pkm_root,
            capture_output=True,
            text=True
        )
        if result.returncode != 0:
            return True, "not a git repository"

        rel_path = file_path.relative_to(pkm_root)
        result = subprocess.run(
            ["git", "status", "--porcelain", str(rel_path)],
            cwd=pkm_root,
            capture_output=True,
            text=True
        )

        if result.returncode != 0:
            logger.warning(f"Git status check failed for {file_path.name}")
            return True, "git status failed"

        if result.stdout.strip():
            status_code = result.stdout[:2]
            if status_code == "??":
                return False, "untracked"
            elif status_code[0] in "MADRC":
                return False, "staged"
            elif status_code[1] in "MADRC":
                return False, "modified"
            else:
                return False, f"uncommitted ({status_code})"

        return True, "committed"

    except FileNotFoundError:
        return True, "git not found"
    except Exception as e:
        logger.warning(f"Git check error: {e}")
        return True, f"error: {e}"
