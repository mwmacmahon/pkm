#!/usr/bin/env python3
"""
Tests for convo-processor parsing module.

Run from convo-processor directory:
    cd tools/convo-processor && python -m pytest tests/
    # or
    cd tools/convo-processor && python tests/test_parsing.py
"""

import sys
from pathlib import Path

# Ensure src is on path
TOOL_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(TOOL_ROOT))

from src.parsing import (
    parse_messages,
    clean_message_content,
    extract_config_block,
    extract_all_config_blocks,
    parse_yaml_like_block,
    parse_config_block,
)
from src.models import Message, ExportConfig


def test_parse_messages_basic():
    """Test basic message parsing."""
    content = """=== MESSAGE 0 | USER ===
Hello, how are you?

=== MESSAGE 1 | ASSISTANT ===
I'm doing well, thank you!

=== MESSAGE 2 | USER ===
Great to hear."""

    messages = parse_messages(content)

    assert len(messages) == 3
    assert messages[0].role == "USER"
    assert messages[0].index == 0
    assert "Hello" in messages[0].content
    assert messages[1].role == "ASSISTANT"
    assert messages[2].role == "USER"
    print("  test_parse_messages_basic: PASSED")


def test_parse_messages_no_delimiters():
    """Test parsing content without message delimiters."""
    content = "Just some plain text without any structure."

    messages = parse_messages(content)

    assert len(messages) == 1
    assert messages[0].role == "UNKNOWN"
    assert "plain text" in messages[0].content
    print("  test_parse_messages_no_delimiters: PASSED")


def test_clean_message_content():
    """Test UI artifact removal."""
    content = """Some real content here.
4:02 PM
Show more
5 steps
More real content."""

    cleaned = clean_message_content(content)

    assert "4:02 PM" not in cleaned
    assert "Show more" not in cleaned
    assert "5 steps" not in cleaned
    assert "Some real content" in cleaned
    assert "More real content" in cleaned
    print("  test_clean_message_content: PASSED")


def test_extract_config_block():
    """Test config block extraction."""
    content = """Some conversation content...

=== EXPORT CONFIG ===
filename_base: 2026-01-15-test
project: planning
outputs: finished_only
=== END CONFIG ===

## Summary

Summary content here."""

    block = extract_config_block(content)

    assert block is not None
    assert "filename_base: 2026-01-15-test" in block
    assert "project: planning" in block
    print("  test_extract_config_block: PASSED")


def test_extract_all_config_blocks():
    """Test extracting multiple config blocks."""
    content = """
=== EXPORT CONFIG (Personal) ===
filename_base: 2026-01-15-test-personal
project: personal
=== END CONFIG ===

=== EXPORT CONFIG (Planning) ===
filename_base: 2026-01-15-test-planning
project: planning
=== END CONFIG ===
"""

    blocks = extract_all_config_blocks(content)

    assert len(blocks) == 2
    assert "personal" in blocks[0]
    assert "planning" in blocks[1]
    print("  test_extract_all_config_blocks: PASSED")


def test_parse_yaml_like_block():
    """Test YAML-like block parsing."""
    block = """filename_base: 2026-01-15-test
project: planning
outputs: finished_only

sections_to_remove:
  - start_anchor: "begin here"
    end_anchor: "end here"
    reason: "test removal"

transcription_errors_noted: none"""

    parsed = parse_yaml_like_block(block)

    assert parsed['filename_base'] == '2026-01-15-test'
    assert parsed['project'] == 'planning'
    assert parsed['outputs'] == 'finished_only'
    assert len(parsed['sections_to_remove']) == 1
    assert parsed['sections_to_remove'][0]['start_anchor'] == 'begin here'
    assert parsed['transcription_errors_noted'] is None
    print("  test_parse_yaml_like_block: PASSED")


def test_parse_config_block():
    """Test full config block parsing to ExportConfig."""
    block = """filename_base: 2026-01-15-test
project: planning
outputs: keep_all

sections_to_remove:
  - start_anchor: "remove this"
    end_anchor: "to here"
    reason: "tangent"

transcription_replacements:
  - original_text: "messy text"
    cleaned_text: "clean text"

continuation_packet: yes"""

    config = parse_config_block(block)

    assert config.filename_base == '2026-01-15-test'
    assert config.project == 'planning'
    assert config.outputs == 'keep_all'
    assert len(config.sections_to_remove) == 1
    assert config.sections_to_remove[0].start_anchor == 'remove this'
    assert config.sections_to_remove[0].reason == 'tangent'
    assert len(config.transcription_replacements) == 1
    assert config.transcription_replacements[0].original_text == 'messy text'
    assert config.continuation_packet is True
    print("  test_parse_config_block: PASSED")


if __name__ == '__main__':
    print("\nRunning convo-processor tests...\n")

    test_parse_messages_basic()
    test_parse_messages_no_delimiters()
    test_clean_message_content()
    test_extract_config_block()
    test_extract_all_config_blocks()
    test_parse_yaml_like_block()
    test_parse_config_block()

    print("\nAll tests passed!")
