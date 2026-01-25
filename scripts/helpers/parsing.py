"""
Parsing utilities for PKM intake processing.

This module handles parsing the two main structured elements in intake files:
1. Message delimiters (=== MESSAGE N | ROLE ===) that separate conversation turns
2. EXPORT CONFIG blocks that control processing behavior

Contents:
    - parse_messages(): Split raw export into individual messages
    - clean_message_content(): Remove UI artifacts from message text
    - extract_config_block(): Extract the YAML-ish config block
    - parse_yaml_like_block(): Parse YAML-ish config into dict
    - parse_config_block(): Convert config dict to ExportConfig
    - validate_config(): Check config for required fields
    - extract_brief_description(): Get brief_description from content

The parsing logic is moderately complex and may need debugging when
export formats change or edge cases are discovered.

Usage:
    from helpers.parsing import parse_config_block, parse_messages

    config = parse_config_block(config_text)
    messages = parse_messages(file_content)
"""

import re
import logging
from typing import List, Optional

from .config import (
    MESSAGE_DELIMITER_PATTERN,
    CONFIG_START_MARKER,
    CONFIG_END_MARKER,
    UI_ARTIFACTS,
    THINKING_SUMMARY_PATTERN,
    PROJECTS,
)
from .models import Message, ExportConfig, AnchorSpec, ReplacementSpec, MidConversationTranscription


def parse_messages(content: str) -> List[Message]:
    """
    Parse content into list of messages using === MESSAGE N | ROLE === delimiters.

    Args:
        content: Raw file content with message delimiters

    Returns:
        List of Message objects in order
    """
    messages = []

    # Find all message delimiters
    matches = list(MESSAGE_DELIMITER_PATTERN.finditer(content))

    if not matches:
        # No message delimiters found - treat whole content as single message
        return [Message(index=0, role="UNKNOWN", content=content, raw_content=content)]

    for i, match in enumerate(matches):
        msg_index = int(match.group(1))
        msg_role = match.group(2)

        # Content starts after this delimiter
        start = match.end()

        # Content ends at next delimiter or end of file
        if i + 1 < len(matches):
            end = matches[i + 1].start()
        else:
            end = len(content)

        raw_content = content[start:end].strip()
        messages.append(Message(
            index=msg_index,
            role=msg_role,
            content=raw_content,
            raw_content=raw_content
        ))

    return messages


def clean_message_content(content: str) -> str:
    """Remove UI artifacts from message content."""
    result = content

    # Remove UI artifact patterns
    for pattern in UI_ARTIFACTS:
        result = pattern.sub('', result)

    # Remove thinking summaries at the very start of assistant messages
    # These are typically short italicized sentences like "Thinking about X."
    lines = result.split('\n')
    if lines and THINKING_SUMMARY_PATTERN.match(lines[0].strip()):
        # Check if it looks like a thinking summary (short, at start)
        first_line = lines[0].strip()
        if len(first_line) < 100 and first_line.endswith('.'):
            lines = lines[1:]

    result = '\n'.join(lines)

    # Collapse multiple blank lines into max 2
    result = re.sub(r'\n{4,}', '\n\n\n', result)

    # Strip leading/trailing whitespace
    result = result.strip()

    return result


def clean_all_messages(messages: List[Message]) -> List[Message]:
    """Apply cleanup to all messages."""
    for msg in messages:
        msg.content = clean_message_content(msg.content)
    return messages


class TruncatedExportError(Exception):
    """Raised when an export appears to be truncated (has EXPORT CONFIG but no END CONFIG)."""
    pass


def check_for_truncated_export(content: str) -> Optional[str]:
    """
    Check if content appears to be a truncated export.

    Returns an error message if truncated, None if OK.
    """
    has_export_config = "=== EXPORT CONFIG" in content
    has_end_config = "=== END CONFIG ===" in content

    if has_export_config and not has_end_config:
        return "Export appears truncated: found '=== EXPORT CONFIG ===' but no '=== END CONFIG ===' marker"

    return None


def extract_config_block(content: str) -> Optional[str]:
    """Extract the first EXPORT CONFIG block from file content."""
    # Check for truncation first
    truncation_error = check_for_truncated_export(content)
    if truncation_error:
        raise TruncatedExportError(truncation_error)

    blocks = extract_all_config_blocks(content)
    return blocks[0] if blocks else None


def extract_all_config_blocks(content: str) -> List[str]:
    """
    Extract all EXPORT CONFIG blocks from file content.

    Handles split exports where multiple configs exist (e.g., Personal and Planning).
    Supports both labeled configs like "=== EXPORT CONFIG (Personal) ===" and
    plain "=== EXPORT CONFIG ===" markers.

    Returns:
        List of config block contents (without markers)
    """
    # Handle both labeled and plain markers, with or without yaml fence
    # Labeled: === EXPORT CONFIG (Personal) ===
    # Plain: === EXPORT CONFIG ===
    patterns = [
        # With yaml code fence, labeled
        re.compile(
            r'```yaml\s*\n\s*=== EXPORT CONFIG(?:\s*\([^)]+\))?\s*===\s*\n(.*?)\n\s*=== END CONFIG ===\s*\n```',
            re.DOTALL
        ),
        # Plain block, labeled
        re.compile(
            r'=== EXPORT CONFIG(?:\s*\([^)]+\))?\s*===\s*\n(.*?)\n\s*=== END CONFIG ===',
            re.DOTALL
        ),
    ]

    blocks = []
    for pattern in patterns:
        for match in pattern.finditer(content):
            blocks.append(match.group(1))

    # Deduplicate in case both patterns matched same block
    seen = set()
    unique_blocks = []
    for block in blocks:
        block_hash = hash(block.strip())
        if block_hash not in seen:
            seen.add(block_hash)
            unique_blocks.append(block)

    return unique_blocks


def parse_yaml_like_block(block: str) -> dict:
    """Parse YAML-like config block into a dict structure."""
    result = {}
    lines = block.strip().split('\n')

    current_key = None
    current_list = None
    current_dict = None
    indent_stack = [(0, result)]  # (indent_level, container)

    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped or stripped.startswith('#'):
            i += 1
            continue

        # Calculate indent
        indent = len(line) - len(line.lstrip())

        # Check if this is a list item with nested dict
        if stripped.startswith('- ') and ':' in stripped[2:]:
            # List item that starts a dict, e.g., "- start_anchor: value"
            item_content = stripped[2:]

            if current_list is not None:
                # Parse this as a dict item in the list
                item_dict = {}

                # Parse first key:value
                key, _, value = item_content.partition(':')
                key = key.strip()
                value = value.strip().strip('"\'')
                item_dict[key] = value

                # Look ahead for more keys at same or greater indent
                base_indent = indent
                i += 1
                while i < len(lines):
                    next_line = lines[i]
                    next_stripped = next_line.strip()
                    next_indent = len(next_line) - len(next_line.lstrip())

                    if not next_stripped:
                        i += 1
                        continue

                    # Check if still in this dict item
                    if next_indent <= base_indent and not next_stripped.startswith('- '):
                        break
                    if next_stripped.startswith('- ') and next_indent <= base_indent:
                        break

                    # Parse key: value or multiline value
                    if ':' in next_stripped and not next_stripped.startswith('- '):
                        k, _, v = next_stripped.partition(':')
                        k = k.strip()
                        v = v.strip()

                        # Check for multiline value (| or >)
                        if v == '|' or v == '>':
                            multiline_parts = []
                            i += 1
                            ml_base_indent = None
                            while i < len(lines):
                                ml_line = lines[i]
                                ml_stripped = ml_line.strip()
                                ml_indent = len(ml_line) - len(ml_line.lstrip())

                                if ml_base_indent is None and ml_stripped:
                                    ml_base_indent = ml_indent

                                if ml_stripped and ml_indent < (ml_base_indent or next_indent + 2):
                                    break

                                if ml_stripped:
                                    multiline_parts.append(ml_stripped)
                                elif multiline_parts:  # Preserve blank lines in middle
                                    multiline_parts.append('')
                                i += 1

                            item_dict[k] = '\n'.join(multiline_parts).strip()
                            continue
                        else:
                            v = v.strip('"\'')
                            item_dict[k] = v
                    i += 1

                current_list.append(item_dict)
                continue

        # Simple list item
        elif stripped.startswith('- '):
            item = stripped[2:].strip().strip('"\'')
            if current_list is not None:
                current_list.append(item)
            i += 1
            continue

        # Key: value pair
        if ':' in stripped:
            key, _, value = stripped.partition(':')
            key = key.strip()
            value = value.strip()

            # Check for list or dict start
            if value == '' or value == '[]':
                # Could be start of a list
                result[key] = []
                current_list = result[key]
                current_key = key
            elif value.lower() == 'none':
                result[key] = None
                current_list = None
            elif value.lower() in ['yes', 'true']:
                result[key] = True
                current_list = None
            elif value.lower() in ['no', 'false']:
                result[key] = False
                current_list = None
            elif value == '|' or value == '>':
                # Multiline string
                multiline_parts = []
                i += 1
                ml_base_indent = None
                while i < len(lines):
                    ml_line = lines[i]
                    ml_stripped = ml_line.strip()
                    ml_indent = len(ml_line) - len(ml_line.lstrip())

                    if ml_base_indent is None and ml_stripped:
                        ml_base_indent = ml_indent

                    # End multiline if we hit a line at same or less indent with a key
                    if ml_stripped and ml_indent <= indent and ':' in ml_stripped:
                        break

                    if ml_stripped:
                        multiline_parts.append(ml_stripped)
                    elif multiline_parts:
                        multiline_parts.append('')
                    i += 1

                result[key] = '\n'.join(multiline_parts).strip()
                current_list = None
                continue
            else:
                # Simple value
                result[key] = value.strip('"\'')
                current_list = None

        i += 1

    return result


def parse_config_block(block: str) -> ExportConfig:
    """Parse the YAML-like config block into structured data."""
    parsed = parse_yaml_like_block(block)

    config = ExportConfig(
        filename_base=parsed.get('filename_base', ''),
        project=parsed.get('project', ''),
        outputs=parsed.get('outputs', 'keep_all'),
        raw_block=block
    )

    # Parse sections_to_remove
    sections = parsed.get('sections_to_remove', [])
    if isinstance(sections, list):
        for item in sections:
            if isinstance(item, dict):
                config.sections_to_remove.append(AnchorSpec(
                    start_anchor=item.get('start_anchor', ''),
                    end_anchor=item.get('end_anchor', ''),
                    start_context=item.get('start_context'),
                    end_context=item.get('end_context'),
                    reason=item.get('reason', '')
                ))

    # Parse outputs_to_remove
    outputs = parsed.get('outputs_to_remove', [])
    if isinstance(outputs, list):
        for item in outputs:
            if isinstance(item, dict):
                config.outputs_to_remove.append(AnchorSpec(
                    start_anchor=item.get('start_anchor', ''),
                    end_anchor=item.get('end_anchor', ''),
                    start_context=item.get('start_context'),
                    end_context=item.get('end_context'),
                    reason=item.get('reason', '')
                ))

    # Parse transcription_replacements (supports both old and new field names)
    replacements = parsed.get('transcription_replacements', [])
    if isinstance(replacements, list):
        for item in replacements:
            if isinstance(item, dict):
                # New field names take precedence, fall back to old
                original = item.get('original_text', '') or item.get('find_anchor', '')
                cleaned = item.get('cleaned_text', '') or item.get('replace_with', '')
                # Convert escaped newlines to actual newlines
                original = original.replace('\\n', '\n')
                cleaned = cleaned.replace('\\n', '\n')
                config.transcription_replacements.append(ReplacementSpec(
                    original_text=original,
                    cleaned_text=cleaned,
                    find_anchor=original,  # For backwards compat
                    replace_with=cleaned
                ))

    # Parse mid_conversation_transcriptions
    mid_transcriptions = parsed.get('mid_conversation_transcriptions', [])
    if isinstance(mid_transcriptions, list):
        for item in mid_transcriptions:
            if isinstance(item, dict):
                raw_anchor = item.get('raw_anchor', '')
                cleaned_follows = item.get('cleaned_follows', True)
                if raw_anchor:
                    config.mid_conversation_transcriptions.append(MidConversationTranscription(
                        raw_anchor=raw_anchor,
                        cleaned_follows=cleaned_follows
                    ))

    # Parse transcription_errors_noted
    errors = parsed.get('transcription_errors_noted', [])
    if isinstance(errors, list):
        config.transcription_errors = [{'raw': e} if isinstance(e, str) else e for e in errors]

    config.continuation_packet = parsed.get('continuation_packet', False)

    return config


def validate_config(config: ExportConfig) -> List[str]:
    """Validate parsed config. Returns list of error messages."""
    errors = []

    if not config.filename_base:
        errors.append("Missing required field: filename_base")
    elif not re.match(r'^[\w\-]+$', config.filename_base):
        errors.append(f"Invalid filename_base: {config.filename_base}")

    if not config.project:
        errors.append("Missing required field: project")
    elif config.project not in PROJECTS:
        errors.append(f"Invalid project: {config.project} (must be one of {PROJECTS})")

    valid_outputs = ["finished_only", "keep_all", "omit_all"]
    if config.outputs not in valid_outputs:
        errors.append(f"Invalid outputs: {config.outputs}")

    return errors


def extract_brief_description(content: str) -> str:
    """Extract brief_description from file content."""
    match = re.search(r'^brief_description:\s*(.+)$', content, re.MULTILINE)
    if match:
        desc = match.group(1).strip().strip('"\'')
        return desc
    return ""
