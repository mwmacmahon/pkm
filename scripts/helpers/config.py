"""
Configuration constants for PKM intake processing.

This module contains all the magic strings, paths, and configuration values
used throughout the intake processing pipeline. Centralizing these makes
it easy to adjust behavior without hunting through the main script.

Contents:
    - Directory and file naming constants
    - Version strings
    - Regex patterns for parsing
    - UI artifact patterns for cleanup
    - Default values

These values are stable and rarely need debugging - they're factored out
to reduce noise in the main processing logic.

Usage:
    from helpers.config import (
        INTAKE_SUBDIR,
        TRANSCRIPTS_SUBDIR,
        MESSAGE_DELIMITER_PATTERN,
        ...
    )
"""

import re
from pathlib import Path

# =============================================================================
# Directory Structure
# =============================================================================

SCRIPT_DIR = Path(__file__).parent.parent.resolve()  # scripts/
PKM_ROOT = SCRIPT_DIR.parent  # pkm/

INTAKE_SUBDIR = "intake"
HISTORY_SUBDIR = "history"
KNOWLEDGE_CAPTURE_SUBDIR = "knowledge-capture"
RAW_SUBDIR = "raw"
PROCESSED_SUBDIR = "processed"
REFERENCE_SUBDIR = "reference"

# Valid project names
PROJECTS = ["planning", "work", "home"]

# =============================================================================
# File Naming
# =============================================================================

TRACKER_FILENAME = "History Tracker.md"
TRACKER_VERSION = "1.0.0"

# =============================================================================
# Parsing Patterns
# =============================================================================

# Pattern to identify message boundaries in raw exports (compiled)
MESSAGE_DELIMITER_PATTERN = re.compile(
    r'^=== MESSAGE (\d+) \| (USER|ASSISTANT|UNKNOWN) ===$',
    re.MULTILINE
)

# Pattern to extract EXPORT CONFIG block
CONFIG_START_MARKER = "=== EXPORT CONFIG ==="
CONFIG_END_MARKER = "=== END CONFIG ==="

# =============================================================================
# UI Artifacts to Clean from Messages
# =============================================================================

# These patterns match Claude web UI artifacts that shouldn't be in transcripts
UI_ARTIFACTS = [
    re.compile(r'^\d{1,2}:\d{2}\s*(?:AM|PM)\s*$', re.MULTILINE),  # "4:02 PM"
    re.compile(r'^Show more\d{1,2}:\d{2}\s*(?:AM|PM)\s*$', re.MULTILINE),  # "Show more11:34 AM"
    re.compile(r'^\d+\s*steps?\s*$', re.MULTILINE | re.IGNORECASE),  # "5 steps"
    re.compile(r'^\d+s\s*$', re.MULTILINE),  # "14s" (thinking time)
    re.compile(r'^Show more\s*$', re.MULTILINE),
    re.compile(r'^Show less\s*$', re.MULTILINE),
    re.compile(r'^PASTED\s*$', re.MULTILINE),
    re.compile(r'^pasted\s*$', re.MULTILINE),  # lowercase variant
    re.compile(r'^\d+\s*/\s*\d+\s*$', re.MULTILINE),  # "2 / 2" regeneration indicator
    re.compile(r'^Thought process\s*$', re.MULTILINE),
    re.compile(r'^Failed to view\s*$', re.MULTILINE),
    re.compile(r'^R\s*$', re.MULTILINE),  # Single letter UI artifacts
    re.compile(r'^\* \s*$', re.MULTILINE),  # Empty bullet points
    re.compile(r'^1\. \s*$', re.MULTILINE),  # Empty numbered list
    re.compile(r'^Claude\s*$', re.MULTILINE),  # Floating "Claude" text
    re.compile(r'^---\s*$', re.MULTILINE),  # Standalone separators
]

# Pattern for Claude's thinking summaries (italic-style short sentences at start)
THINKING_SUMMARY_PATTERN = re.compile(
    r'^[A-Z][a-z].*?(?:ing|ed|ion)\s+.*?\.\s*$',
    re.MULTILINE
)

# =============================================================================
# Default Values
# =============================================================================

DEFAULT_OUTPUT_MODE = "finished_only"
VALID_OUTPUT_MODES = {"finished_only", "keep_all", "omit_all"}

# Haiku model for any future API calls
HAIKU_MODEL = "claude-haiku-4-5-20251001"
