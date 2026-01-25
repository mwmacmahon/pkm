#!/usr/bin/env python3
"""
Tests for convo-processor canonicalize module.

These tests verify the canonicalization step (Step 1) of the pipeline:
- Raw input → Canonical file with frontmatter
- UI artifact cleaning
- Transcription corrections
- Config parsing and migration

Run with:
    python tests/run_tests.py test_canonicalize
    python -m pytest tests/test_canonicalize.py -v
"""

import sys
from pathlib import Path

TOOL_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(TOOL_ROOT))

from src.canonicalize import (
    canonicalize,
    canonicalize_from_content,
    load_corrections,
    apply_corrections,
    generate_canonical_frontmatter,
)
from src.models import CanonicalConfig, TranscriptionFix, SectionSpec
from src.parsing import (
    detect_config_version,
    parse_v2_config_block,
    parse_config_block_auto,
    parse_messages,
    clean_message_content,
    extract_config_block,
    extract_backmatter,
)

FIXTURES_DIR = TOOL_ROOT / 'tests' / 'fixtures'


# =============================================================================
# Fixture-based integration tests
# =============================================================================

def test_ui_artifact_cleaning():
    """Test that UI artifacts (timestamps, 'Show more', etc.) are removed."""
    fixture = FIXTURES_DIR / "001-ui-artifacts"
    input_path = fixture / "input.md"

    if not input_path.exists():
        print("  (skipping - fixture not found)")
        return

    content = input_path.read_text()

    # Original should have UI artifacts
    assert "10:15 AM" in content, "Input should have timestamps"
    assert "Show more" in content, "Input should have 'Show more'"
    assert "5 steps" in content, "Input should have step count"
    assert "14s" in content, "Input should have thinking time"
    assert "2 / 2" in content, "Input should have regeneration indicator"
    assert "Evaluated" in content, "Input should have thinking summary"

    # Canonicalize
    corrections = load_corrections(TOOL_ROOT / "config" / "corrections.yaml")
    canonical, config, backmatter = canonicalize(input_path, corrections=corrections)

    # UI artifacts should be removed from content
    assert "10:15 AM" not in canonical, "Timestamps should be removed"
    assert "5 steps" not in canonical, "Step counts should be removed"
    assert "14s" not in canonical, "Thinking time should be removed"
    assert "2 / 2" not in canonical, "Regeneration indicators should be removed"

    # But real content preserved
    assert "JSON" in canonical
    assert "KeyError" in canonical


def test_section_removal_parsing():
    """Test that sections_remove config is correctly parsed."""
    fixture = FIXTURES_DIR / "002-section-removal"
    input_path = fixture / "input.md"

    if not input_path.exists():
        print("  (skipping - fixture not found)")
        return

    canonical, config, backmatter = canonicalize(input_path)

    # sections_remove should be parsed (v1 format uses sections_to_remove -> migrates to sections_remove)
    assert len(config.sections_remove) == 1
    assert "Oh by the way, did you catch the game" in config.sections_remove[0].start
    assert "sorry for the tangent." in config.sections_remove[0].end
    assert "sports" in config.sections_remove[0].description.lower()

    # sections_lite_remove should also be parsed (v1 format)
    assert len(config.sections_lite_remove) == 1
    assert "endpoint" in config.sections_lite_remove[0].description.lower()


def test_transcription_corrections():
    """Test that transcription corrections are applied to content."""
    fixture = FIXTURES_DIR / "003-transcription-corrections"
    input_path = fixture / "input.md"

    if not input_path.exists():
        print("  (skipping - fixture not found)")
        return

    content = input_path.read_text()

    # Original has voice transcription errors
    assert "lamb da" in content, "Input should have 'lamb da'"
    assert "easy to instances" in content, "Input should have 'easy to'"
    assert "salmon authentication" in content, "Input should have 'salmon'"

    # Canonicalize with corrections
    corrections = load_corrections(TOOL_ROOT / "config" / "corrections.yaml")
    canonical, config, backmatter = canonicalize(input_path, corrections=corrections)

    # Corrections should be applied
    assert "Lambda" in canonical, "Should correct 'lamb da' to 'Lambda'"
    assert "EC2 instances" in canonical, "Should correct 'easy to' to 'EC2'"
    assert "SAML authentication" in canonical, "Should correct 'salmon' to 'SAML'"

    # Should record what was fixed
    assert len(config.transcription_fixes_applied) >= 3, "Should record applied fixes"


def test_code_blocks_parsing():
    """Test that code_blocks config is correctly parsed."""
    fixture = FIXTURES_DIR / "004-code-blocks"
    input_path = fixture / "input.md"

    if not input_path.exists():
        print("  (skipping - fixture not found)")
        return

    canonical, config, backmatter = canonicalize(input_path)

    # code_blocks should be parsed
    assert len(config.code_blocks) == 3

    # Check individual block specs
    block1 = config.code_blocks[0]
    assert block1.id == 1
    assert block1.action == "remove"
    assert "superseded" in block1.description

    block2 = config.code_blocks[1]
    assert block2.id == 2
    assert block2.action == "keep"

    block3 = config.code_blocks[2]
    assert block3.id == 3
    assert block3.action == "summarize"


def test_v1_to_v2_migration():
    """Test that v1 config format is correctly migrated to v2."""
    fixture = FIXTURES_DIR / "006-v1-migration"
    input_path = fixture / "input.md"

    if not input_path.exists():
        print("  (skipping - fixture not found)")
        return

    content = input_path.read_text()
    config_block = extract_config_block(content)

    # Should detect as v1
    assert detect_config_version(config_block) == 1

    # Canonicalize should migrate to v2
    canonical, config, backmatter = canonicalize(input_path)

    # v2 fields should be present
    assert config.slug == "2026-01-24-git-rebase"
    assert "planning" in config.tags
    assert len(config.sections_remove) == 1

    # Output should use v2 field names
    assert "sections_remove:" in canonical
    assert "sections_to_remove:" not in canonical


def test_full_pipeline():
    """Test the full canonicalize pipeline with complex input."""
    fixture = FIXTURES_DIR / "005-full-export"
    input_path = fixture / "input.md"

    if not input_path.exists():
        print("  (skipping - fixture not found)")
        return

    corrections = load_corrections(TOOL_ROOT / "config" / "corrections.yaml")
    canonical, config, backmatter = canonicalize(input_path, corrections=corrections)

    # Metadata correct
    assert config.title == "JWT Authentication Setup for Express"
    assert config.slug == "2026-01-24-jwt-auth"
    assert "nodejs" in config.tags
    assert "authentication" in config.tags

    # All sections parsed
    assert len(config.sections_remove) == 1
    assert len(config.sections_lite_remove) == 1
    assert len(config.code_blocks) == 4

    # UI artifacts removed
    assert "10:15 AM" not in canonical
    assert "2 / 2" not in canonical

    # Backmatter present
    assert backmatter.summary
    assert "JWT" in backmatter.summary


# =============================================================================
# Unit tests
# =============================================================================

def test_detect_config_version_v1():
    """Test v1 config detection."""
    v1_block = """filename_base: 2026-01-24-test
project: planning
sections_to_remove:
  - start_anchor: "foo"
    end_anchor: "bar"
"""
    assert detect_config_version(v1_block) == 1


def test_detect_config_version_v2():
    """Test v2 config detection."""
    v2_block = """title: Test
slug: 2026-01-24-test
sections_remove:
  - start: "foo"
    end: "bar"
"""
    assert detect_config_version(v2_block) == 2


def test_parse_v2_config():
    """Test v2 config parsing with all fields."""
    block = """title: Test Conversation
slug: 2026-01-24-test
date: 2026-01-24
source: claude-projects
tags: [pkm, testing]

sections_remove:
  - start: "anchor start"
    end: "anchor end"
    description: "test removal"

sensitivity:
  terms:
    health: therapy, medication
"""
    config = parse_v2_config_block(block)

    assert config.title == "Test Conversation"
    assert config.slug == "2026-01-24-test"
    assert "pkm" in config.tags
    assert len(config.sections_remove) == 1
    assert "therapy" in config.sensitivity.terms.health


def test_load_corrections_from_file():
    """Test loading corrections from YAML file."""
    corrections_path = TOOL_ROOT / "config" / "corrections.yaml"
    if not corrections_path.exists():
        print("  (skipping - corrections.yaml not found)")
        return

    corrections = load_corrections(corrections_path)

    assert len(corrections) > 50, "Should have many corrections"
    assert any(c.original == "lamb da" for c in corrections)
    assert any(c.original == "salmon" for c in corrections)


def test_apply_corrections_basic():
    """Test basic correction application."""
    corrections = [
        TranscriptionFix(original="foo", corrected="bar"),
        TranscriptionFix(original="baz", corrected="qux"),
    ]

    content = "I have foo and baz here."
    result, applied = apply_corrections(content, corrections)

    assert result == "I have bar and qux here."
    assert len(applied) == 2


def test_apply_corrections_preserves_context():
    """Test corrections preserve surrounding context."""
    corrections = [
        TranscriptionFix(original="lamb da", corrected="Lambda"),
    ]

    content = "Using lamb da functions in AWS."
    result, applied = apply_corrections(content, corrections)

    assert result == "Using Lambda functions in AWS."
    assert len(applied) == 1


def test_generate_frontmatter():
    """Test frontmatter generation from config."""
    config = CanonicalConfig(
        title="Test Title",
        slug="2026-01-24-test",
        date="2026-01-24",
        source="claude-projects",
        tags=["pkm", "testing"],
        sections_remove=[
            SectionSpec(start="start", end="end", description="removal")
        ]
    )

    fm = generate_canonical_frontmatter(config)

    assert '---' in fm
    assert 'title: "Test Title"' in fm
    assert 'slug: 2026-01-24-test' in fm
    assert 'tags: [pkm, testing]' in fm
    assert 'sections_remove:' in fm


def test_clean_message_content():
    """Test UI artifact removal from message content."""
    content = """Real content here.
4:02 PM
Show more
14s
More content.
2 / 2
Final content."""

    cleaned = clean_message_content(content)

    assert "Real content" in cleaned
    assert "More content" in cleaned
    assert "Final content" in cleaned
    assert "4:02 PM" not in cleaned
    assert "Show more" not in cleaned
    assert "14s" not in cleaned
    assert "2 / 2" not in cleaned


def test_backmatter_extraction():
    """Test backmatter extraction from content."""
    content = """=== MESSAGE 0 | USER ===
Test

=== EXPORT CONFIG ===
title: Test
slug: test
=== END CONFIG ===

## Summary

This is the summary.

## Continuation Context

Continue from here.
"""

    backmatter = extract_backmatter(content)

    assert "summary" in backmatter.summary.lower()
    assert "continue" in backmatter.continuation.lower()


def test_backmatter_with_explicit_marker():
    """Test backmatter with explicit BACKMATTER marker."""
    content = """---
title: Test
slug: test
---
Content here.
---

<!-- === BACKMATTER === -->

## Summary

Summary with marker.
"""

    backmatter = extract_backmatter(content)
    assert "marker" in backmatter.summary.lower()


def run_all_tests():
    """Run all tests and report results."""
    tests = [
        # Integration tests
        test_ui_artifact_cleaning,
        test_section_removal_parsing,
        test_transcription_corrections,
        test_code_blocks_parsing,
        test_v1_to_v2_migration,
        test_full_pipeline,
        # Unit tests
        test_detect_config_version_v1,
        test_detect_config_version_v2,
        test_parse_v2_config,
        test_load_corrections_from_file,
        test_apply_corrections_basic,
        test_apply_corrections_preserves_context,
        test_generate_frontmatter,
        test_clean_message_content,
        test_backmatter_extraction,
        test_backmatter_with_explicit_marker,
    ]

    print("\nRunning canonicalize tests...\n")

    passed = 0
    failed = 0

    for test in tests:
        try:
            test()
            print(f"  ✓ {test.__name__}")
            passed += 1
        except AssertionError as e:
            print(f"  ✗ {test.__name__}: {e}")
            failed += 1
        except Exception as e:
            print(f"  ✗ {test.__name__}: {type(e).__name__}: {e}")
            failed += 1

    print(f"\n{passed} passed, {failed} failed")
    return failed == 0


if __name__ == '__main__':
    success = run_all_tests()
    sys.exit(0 if success else 1)
