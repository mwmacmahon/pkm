#!/usr/bin/env python3
"""
add-tags.py

Batch-add tags to PKM reference documents based on file location and naming patterns.

Infers tags from:
- Filename prefix/suffix → type tag (Transcript → transcript)
- Filename scope indicators → scope tag ([Scope] - ... → scope)
- Directory → mining status (knowledge-capture/ → unmined)
- Default sensitivity: internal (manually upgrade sensitive files later)

Usage:
    python add-tags.py                    # Dry run showing what would change
    python add-tags.py --apply            # Actually modify files
    python add-tags.py --scope work       # Only process files with 'work' scope
    python add-tags.py --verbose          # Show detailed info
"""

import argparse
import logging
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Constants
SCRIPT_DIR = Path(__file__).parent.resolve()
PKM_ROOT = SCRIPT_DIR.parent
SCOPES = ["work", "home", "personal", "meta"]


def setup_logging(verbose: bool) -> logging.Logger:
    """Configure logging."""
    logger = logging.getLogger("add-tags")
    logger.setLevel(logging.DEBUG if verbose else logging.INFO)
    logger.handlers = []

    handler = logging.StreamHandler()
    formatter = logging.Formatter('%(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)

    return logger


def extract_frontmatter(content: str) -> Tuple[Optional[Dict], str, int]:
    """
    Extract YAML frontmatter from content.

    Returns:
        Tuple of (frontmatter_dict, body_content, frontmatter_end_pos)
        If no frontmatter, returns (None, content, 0)
    """
    if not content.strip().startswith('---'):
        return None, content, 0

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

    if end_idx == 0:
        return None, content, 0

    # Parse frontmatter lines
    frontmatter = {}
    for line in lines[1:end_idx-1]:
        if ':' in line:
            key, _, value = line.partition(':')
            key = key.strip()
            value = value.strip()
            frontmatter[key] = value

    body = '\n'.join(lines[end_idx:])
    return frontmatter, body, end_idx


def infer_tags_from_path(file_path: Path, pkm_root: Path) -> Dict[str, str]:
    """
    Infer tags based on file path and filename.

    Returns:
        Dict with inferred tag values
    """
    rel_path = file_path.relative_to(pkm_root)
    parts = rel_path.parts
    tags = {}
    filename = file_path.stem

    # Infer scope from filename pattern: "[Scope] - Name.md"
    scope_match = re.match(r'^(Work|Home|Personal|Meta)\s*-\s*', filename, re.IGNORECASE)
    if scope_match:
        tags['scope'] = scope_match.group(1).lower()
    elif parts[0] == 'prompts':
        # Shared prompts are PKM system infrastructure
        tags['scope'] = 'meta'
    elif 'transcripts' in parts:
        # Transcripts need scope from content/tags, can't infer from path alone
        pass

    # Infer type from filename prefix
    if filename.startswith('transcript-canonical') or filename.startswith('Transcript'):
        tags['type'] = 'transcript'
    elif filename.startswith('Summary') or '-summary' in filename.lower():
        tags['type'] = 'summary'
    elif filename.startswith('transcript-lite') or '-lite' in filename.lower():
        tags['type'] = 'transcript'
    elif filename.startswith('Artifact'):
        tags['type'] = 'artifact'
    elif filename.startswith('Prompt'):
        tags['type'] = 'prompt'
    elif 'Inventory' in filename:
        tags['type'] = 'reference'
    else:
        # Default to reference for other docs
        tags['type'] = 'reference'

    # Infer mining status from directory
    if 'knowledge-capture' in parts:
        tags['mining'] = 'unmined'

    # Default sensitivity
    tags['sensitivity'] = 'internal'

    # Infer domain from scope
    domain_map = {
        'meta': 'pkm-system',
        'work': 'work-projects',
        'home': 'family',
        'personal': 'personal',
    }
    if tags.get('scope') in domain_map:
        tags['domain'] = domain_map[tags['scope']]

    return tags


def build_tags_list(inferred: Dict[str, str]) -> List[str]:
    """Build the tags list from inferred values."""
    tags = []

    # Add in priority order
    if 'type' in inferred:
        tags.append(inferred['type'])
    if 'scope' in inferred:
        tags.append(inferred['scope'])
    if 'sensitivity' in inferred:
        tags.append(inferred['sensitivity'])
    if 'mining' in inferred:
        tags.append(inferred['mining'])
    if 'domain' in inferred:
        tags.append(inferred['domain'])

    return tags


def update_frontmatter_tags(content: str, new_tags: List[str]) -> str:
    """
    Update tags in frontmatter, preserving other fields.

    If no frontmatter exists, adds one.
    If tags already exist and are non-empty, preserves them.
    """
    frontmatter, body, end_pos = extract_frontmatter(content)

    if frontmatter is None:
        # No frontmatter - create one
        fm_lines = [
            '---',
            'version: 1.0.0',
            f'tags: [{", ".join(new_tags)}]',
            '---',
            '',
        ]
        return '\n'.join(fm_lines) + body

    # Check existing tags
    existing_tags = frontmatter.get('tags', '[]')
    if existing_tags and existing_tags != '[]':
        # Tags already exist and are non-empty - don't overwrite
        return content

    # Update tags in frontmatter
    lines = content.split('\n')
    new_lines = []
    tags_updated = False

    for i, line in enumerate(lines):
        if i < end_pos and line.strip().startswith('tags:'):
            new_lines.append(f'tags: [{", ".join(new_tags)}]')
            tags_updated = True
        else:
            new_lines.append(line)

    # If no tags line existed, add it before closing ---
    if not tags_updated:
        for i in range(len(new_lines) - 1, -1, -1):
            if new_lines[i].strip() == '---' and i > 0:
                new_lines.insert(i, f'tags: [{", ".join(new_tags)}]')
                break

    return '\n'.join(new_lines)


def find_markdown_files(pkm_root: Path, scope: Optional[str] = None) -> List[Path]:
    """Find all markdown files to process."""
    files = []

    # Scan reference/ directory (flat with subdirs for transcripts/artifacts)
    ref_dir = pkm_root / "reference"
    if ref_dir.exists():
        files.extend(ref_dir.glob("**/*.md"))

    # Scan knowledge-capture/ directory
    kc_dir = pkm_root / "knowledge-capture"
    if kc_dir.exists():
        files.extend(kc_dir.glob("**/*.md"))

    # Scan prompts/ directory
    prompts_dir = pkm_root / "prompts"
    if prompts_dir.exists():
        files.extend(prompts_dir.glob("*.md"))

    # Filter out processed/ directories and bundles/
    files = [f for f in files if 'processed' not in f.parts and 'bundles' not in f.parts]

    # Filter by scope if specified
    if scope:
        scope_pattern = re.compile(rf'^{scope}\s*-\s*', re.IGNORECASE)
        files = [f for f in files if scope_pattern.match(f.stem)]

    return sorted(files)


def process_file(
    file_path: Path,
    pkm_root: Path,
    apply: bool,
    logger: logging.Logger
) -> Tuple[bool, str]:
    """
    Process a single file.

    Returns:
        Tuple of (was_changed, reason)
    """
    try:
        content = file_path.read_text(encoding='utf-8')
    except Exception as e:
        return False, f"Error reading: {e}"

    # Extract existing frontmatter
    frontmatter, _, _ = extract_frontmatter(content)

    # Check if tags already set
    if frontmatter:
        existing_tags = frontmatter.get('tags', '[]')
        if existing_tags and existing_tags != '[]':
            return False, "Tags already set"

    # Infer tags
    inferred = infer_tags_from_path(file_path, pkm_root)
    tags = build_tags_list(inferred)

    if not tags:
        return False, "No tags inferred"

    # Update content
    new_content = update_frontmatter_tags(content, tags)

    if new_content == content:
        return False, "No change needed"

    if apply:
        file_path.write_text(new_content, encoding='utf-8')
        return True, f"Added tags: {tags}"
    else:
        return True, f"Would add tags: {tags}"


def main():
    parser = argparse.ArgumentParser(
        description="Batch-add tags to PKM reference documents",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument("--apply", action="store_true",
                        help="Actually modify files (default is dry run)")
    parser.add_argument("--scope", "-s", choices=SCOPES,
                        help="Only process files with specified scope prefix")
    parser.add_argument("--verbose", "-v", action="store_true",
                        help="Show detailed info")

    args = parser.parse_args()

    logger = setup_logging(args.verbose)

    if not args.apply:
        logger.info("DRY RUN - use --apply to modify files\n")

    # Find files
    files = find_markdown_files(PKM_ROOT, args.scope)
    logger.info(f"Found {len(files)} markdown files\n")

    # Process files
    changed = 0
    skipped = 0
    errors = 0

    for file_path in files:
        rel_path = file_path.relative_to(PKM_ROOT)
        was_changed, reason = process_file(file_path, PKM_ROOT, args.apply, logger)

        if was_changed:
            changed += 1
            logger.info(f"  {rel_path}: {reason}")
        elif "Error" in reason:
            errors += 1
            logger.warning(f"  {rel_path}: {reason}")
        elif args.verbose:
            skipped += 1
            logger.debug(f"  {rel_path}: {reason}")
        else:
            skipped += 1

    # Summary
    logger.info(f"\n{'=' * 60}")
    logger.info(f"Summary: {changed} {'changed' if args.apply else 'would change'}, "
                f"{skipped} skipped, {errors} errors")

    if not args.apply and changed > 0:
        logger.info("\nRun with --apply to make changes")

    return 0 if errors == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
