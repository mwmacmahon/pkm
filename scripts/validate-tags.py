#!/usr/bin/env python3
"""
validate-tags.py

Validate that all PKM reference documents have required tags.

Checks:
- All files have type tag
- All files have scope tag
- Reports tag distribution

Usage:
    python validate-tags.py                    # Validate all files
    python validate-tags.py --project personal # Only validate personal project
    python validate-tags.py --fix              # Show what add-tags.py would fix
"""

import argparse
import logging
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
from collections import defaultdict

import yaml

# Constants
SCRIPT_DIR = Path(__file__).parent.resolve()
PKM_ROOT = SCRIPT_DIR.parent
PROJECTS = ["planning", "work", "home", "personal"]

# Load tag taxonomy
TAGS_FILE = PKM_ROOT / "config" / "tags.yaml"


def setup_logging(verbose: bool) -> logging.Logger:
    """Configure logging."""
    logger = logging.getLogger("validate-tags")
    logger.setLevel(logging.DEBUG if verbose else logging.INFO)
    logger.handlers = []

    handler = logging.StreamHandler()
    formatter = logging.Formatter('%(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)

    return logger


def load_tag_taxonomy() -> Dict[str, List[str]]:
    """Load the tag taxonomy from config/tags.yaml."""
    if not TAGS_FILE.exists():
        return {}

    try:
        with open(TAGS_FILE) as f:
            return yaml.safe_load(f) or {}
    except Exception:
        return {}


def extract_frontmatter(content: str) -> Optional[Dict]:
    """Extract YAML frontmatter from content."""
    if not content.strip().startswith('---'):
        return None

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
        return None

    frontmatter = {}
    for line in lines[1:end_idx-1]:
        if ':' in line:
            key, _, value = line.partition(':')
            key = key.strip()
            value = value.strip()
            frontmatter[key] = value

    return frontmatter


def parse_tags(tags_value: str) -> List[str]:
    """Parse tags from frontmatter value."""
    if not tags_value or tags_value == '[]':
        return []

    # Handle [tag1, tag2] format
    if tags_value.startswith('[') and tags_value.endswith(']'):
        inner = tags_value[1:-1]
        return [t.strip().strip('"\'') for t in inner.split(',') if t.strip()]

    return [tags_value.strip()]


def find_markdown_files(pkm_root: Path, project: Optional[str] = None) -> List[Path]:
    """Find all markdown files to validate."""
    files = []

    projects_to_scan = [project] if project else PROJECTS

    for proj in projects_to_scan:
        proj_dir = pkm_root / "projects" / proj

        # Reference docs
        ref_dir = proj_dir / "reference"
        if ref_dir.exists():
            files.extend(ref_dir.glob("**/*.md"))

        # Knowledge capture
        kc_dir = proj_dir / "knowledge-capture"
        if kc_dir.exists():
            files.extend(kc_dir.glob("*.md"))

        # Prompts
        prompts_dir = proj_dir / "prompts"
        if prompts_dir.exists():
            files.extend(prompts_dir.glob("*.md"))

    # Shared prompts
    prompts_dir = pkm_root / "prompts"
    if prompts_dir.exists():
        files.extend(prompts_dir.glob("*.md"))

    # Filter out processed/ directories
    files = [f for f in files if 'processed' not in f.parts]

    return sorted(files)


def validate_file(
    file_path: Path,
    pkm_root: Path,
    taxonomy: Dict[str, List[str]],
    logger: logging.Logger
) -> Tuple[List[str], List[str]]:
    """
    Validate a single file.

    Returns:
        Tuple of (errors, warnings)
    """
    errors = []
    warnings = []

    try:
        content = file_path.read_text(encoding='utf-8')
    except Exception as e:
        errors.append(f"Error reading file: {e}")
        return errors, warnings

    frontmatter = extract_frontmatter(content)

    if frontmatter is None:
        errors.append("No frontmatter")
        return errors, warnings

    # Parse tags
    tags_value = frontmatter.get('tags', '[]')
    tags = parse_tags(tags_value)

    if not tags:
        errors.append("No tags")
        return errors, warnings

    # Check for required tags
    type_tags = taxonomy.get('type', [])
    scope_tags = taxonomy.get('scope', [])

    has_type = any(t in type_tags for t in tags)
    has_scope = any(t in scope_tags for t in tags)

    if not has_type:
        errors.append("Missing type tag")

    if not has_scope:
        errors.append("Missing scope tag")

    # Check for unknown tags
    all_known_tags = set()
    for category, category_tags in taxonomy.items():
        if isinstance(category_tags, list):
            all_known_tags.update(category_tags)

    for tag in tags:
        if tag not in all_known_tags:
            warnings.append(f"Unknown tag: {tag}")

    return errors, warnings


def main():
    parser = argparse.ArgumentParser(
        description="Validate PKM reference document tags",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument("--project", "-p", choices=PROJECTS,
                        help="Only validate specified project")
    parser.add_argument("--verbose", "-v", action="store_true",
                        help="Show all files, not just issues")
    parser.add_argument("--fix", action="store_true",
                        help="Show what add-tags.py would fix")

    args = parser.parse_args()

    logger = setup_logging(args.verbose)

    # Load taxonomy
    taxonomy = load_tag_taxonomy()
    if not taxonomy:
        logger.warning("Could not load tag taxonomy from config/tags.yaml\n")

    # Find files
    files = find_markdown_files(PKM_ROOT, args.project)
    logger.info(f"Validating {len(files)} markdown files\n")

    # Track issues
    files_with_errors = []
    files_with_warnings = []
    tag_distribution = defaultdict(int)

    for file_path in files:
        rel_path = file_path.relative_to(PKM_ROOT)
        errors, warnings = validate_file(file_path, PKM_ROOT, taxonomy, logger)

        if errors:
            files_with_errors.append((rel_path, errors))
            if args.verbose:
                logger.info(f"  ERROR: {rel_path}")
                for e in errors:
                    logger.info(f"    - {e}")

        if warnings:
            files_with_warnings.append((rel_path, warnings))
            if args.verbose:
                for w in warnings:
                    logger.info(f"    WARNING: {w}")

        # Count tags for distribution
        try:
            content = file_path.read_text(encoding='utf-8')
            frontmatter = extract_frontmatter(content)
            if frontmatter:
                tags = parse_tags(frontmatter.get('tags', '[]'))
                for tag in tags:
                    tag_distribution[tag] += 1
        except Exception:
            pass

    # Report results
    logger.info("=" * 60)
    logger.info("VALIDATION RESULTS")
    logger.info("=" * 60)

    logger.info(f"\nFiles with errors: {len(files_with_errors)}")
    if files_with_errors and not args.verbose:
        for rel_path, errors in files_with_errors[:10]:
            logger.info(f"  {rel_path}: {', '.join(errors)}")
        if len(files_with_errors) > 10:
            logger.info(f"  ... and {len(files_with_errors) - 10} more")

    logger.info(f"\nFiles with warnings: {len(files_with_warnings)}")
    if files_with_warnings and not args.verbose:
        for rel_path, warnings in files_with_warnings[:5]:
            logger.info(f"  {rel_path}: {', '.join(warnings)}")
        if len(files_with_warnings) > 5:
            logger.info(f"  ... and {len(files_with_warnings) - 5} more")

    # Tag distribution
    logger.info("\n" + "-" * 60)
    logger.info("TAG DISTRIBUTION")
    logger.info("-" * 60)

    if tag_distribution:
        # Group by category
        for category in ['type', 'scope', 'sensitivity', 'mining', 'domain']:
            category_tags = taxonomy.get(category, [])
            if category_tags:
                logger.info(f"\n{category}:")
                for tag in category_tags:
                    count = tag_distribution.get(tag, 0)
                    if count > 0:
                        logger.info(f"  {tag}: {count}")
    else:
        logger.info("No tags found")

    # Summary
    logger.info("\n" + "=" * 60)
    valid_count = len(files) - len(files_with_errors)
    logger.info(f"Valid: {valid_count}/{len(files)} files")

    if files_with_errors and args.fix:
        logger.info("\nRun: python scripts/add-tags.py --apply")

    return 0 if not files_with_errors else 1


if __name__ == "__main__":
    sys.exit(main())
