"""
Content manipulation for PKM intake processing.

This module handles the complex content transformations:
1. Anchor-based section removal (removing parts of conversations)
2. Anchor-based replacements (fixing transcription errors)
3. Summary extraction from the appended summary section
4. Full transcript assembly from messages
5. Content truncation at export config

This is the most complex part of the pipeline and most likely to need
debugging when edge cases arise.

Contents:
    - find_anchor_position(): Find text position with optional context
    - remove_by_anchors(): Remove content between start/end anchors
    - apply_replacement(): Find and replace text
    - extract_summary_section(): Pull out the summary section
    - extract_raw_transcript(): Get content before export config
    - extract_full_transcript(): Build formatted transcript from messages
    - truncate_at_export_config(): Remove config block and later content
    - strip_frontmatter(): Remove YAML frontmatter
    - infer_message_roles(): Guess roles for UNKNOWN messages
    - renumber_messages_one_indexed(): Convert 0-based to 1-based numbering
    - add_transcript_references(): Add transcript references to summary content

Usage:
    from helpers.content import (
        remove_by_anchors,
        extract_summary_section,
        extract_full_transcript,
    )
"""

import re
import logging
from typing import List, Optional, Tuple

from .config import CONFIG_START_MARKER, CONFIG_END_MARKER
from .models import AnchorSpec, ReplacementSpec, Message, ExportConfig, MidConversationTranscription


def normalize_for_matching(text: str) -> str:
    """
    Normalize text for fuzzy anchor matching.

    Removes/normalizes punctuation and whitespace so that minor differences
    (like a missing comma) don't prevent matching.

    Args:
        text: Text to normalize

    Returns:
        Normalized text for comparison
    """
    # Remove common punctuation that causes matching issues
    normalized = re.sub(r'[,;:!?\-\—\–\.\'\"]', '', text)
    # Collapse multiple spaces to single space
    normalized = re.sub(r'\s+', ' ', normalized)
    # Lowercase for comparison
    normalized = normalized.lower().strip()
    return normalized


def fuzzy_find_anchor(content: str, anchor: str) -> Optional[int]:
    """
    Find anchor position using fuzzy matching.

    First tries exact match, then falls back to normalized matching
    if exact match fails.

    Args:
        content: Content to search in
        anchor: Anchor text to find

    Returns:
        Character position of anchor start, or None if not found
    """
    # Try exact match first
    pos = content.find(anchor)
    if pos != -1:
        return pos

    # Fall back to normalized matching
    normalized_anchor = normalize_for_matching(anchor)
    if not normalized_anchor:
        return None

    # Slide through content looking for normalized match
    # We need to find where in the original content the match starts
    anchor_words = normalized_anchor.split()
    if not anchor_words:
        return None

    # Search for the first few words to narrow down candidates
    first_words = ' '.join(anchor_words[:3])

    # Find potential starting positions by looking for first word
    search_start = 0
    while search_start < len(content):
        # Find next occurrence of first word (case-insensitive)
        first_word_pattern = re.compile(re.escape(anchor_words[0]), re.IGNORECASE)
        match = first_word_pattern.search(content, search_start)
        if not match:
            break

        candidate_start = match.start()

        # Extract a chunk of similar length to anchor and normalize it
        chunk_end = min(candidate_start + len(anchor) + 50, len(content))
        chunk = content[candidate_start:chunk_end]
        normalized_chunk = normalize_for_matching(chunk)

        # Check if normalized anchor is at the start of normalized chunk
        if normalized_chunk.startswith(normalized_anchor):
            return candidate_start

        search_start = candidate_start + 1

    return None


def find_anchor_position(
    content: str,
    anchor: str,
    context: Optional[str] = None
) -> Optional[int]:
    """
    Find the position of an anchor in content.

    If context is provided, finds anchor that appears near the context
    (within 500 chars before or after).

    Args:
        content: Content to search
        anchor: Text to find
        context: Nearby text for disambiguation

    Returns:
        Character position of anchor, or None if not found
    """
    if not anchor:
        return None

    # Escape regex special characters for literal search
    anchor_escaped = re.escape(anchor)

    # Find all occurrences
    matches = list(re.finditer(anchor_escaped, content))

    if not matches:
        return None

    if len(matches) == 1 or not context:
        return matches[0].start()

    # Multiple matches - use context to disambiguate
    context_escaped = re.escape(context)

    for match in matches:
        # Look for context within 500 chars before or after
        start = max(0, match.start() - 500)
        end = min(len(content), match.end() + 500)
        surrounding = content[start:end]

        if re.search(context_escaped, surrounding):
            return match.start()

    # No match with context found, return first match
    return matches[0].start()


def remove_by_anchors(
    content: str,
    spec: AnchorSpec,
    logger: logging.Logger
) -> Tuple[str, bool]:
    """
    Remove content between start and end anchors.

    Leaves a placeholder comment: [Removed: {reason}]

    Args:
        content: Content to process
        spec: AnchorSpec with start/end anchors and context
        logger: Logger for warnings

    Returns:
        Tuple of (modified_content, was_removed)
    """
    start_pos = find_anchor_position(content, spec.start_anchor, spec.start_context)
    if start_pos is None:
        logger.warning(f"    Start anchor not found: {spec.start_anchor[:50]}...")
        return content, False

    end_pos = find_anchor_position(content, spec.end_anchor, spec.end_context)
    if end_pos is None:
        logger.warning(f"    End anchor not found: {spec.end_anchor[:50]}...")
        return content, False

    # Find the end of the end anchor
    end_anchor_match = re.search(re.escape(spec.end_anchor), content[end_pos:])
    if end_anchor_match:
        end_pos = end_pos + end_anchor_match.end()

    if end_pos <= start_pos:
        logger.warning(f"    End anchor appears before start anchor")
        return content, False

    # Create placeholder
    placeholder = f"\n\n[Removed: {spec.reason}]\n\n" if spec.reason else "\n\n[Content removed]\n\n"

    # Remove the content
    result = content[:start_pos] + placeholder + content[end_pos:]

    return result, True


def apply_replacement(
    content: str,
    spec: ReplacementSpec,
    logger: logging.Logger
) -> Tuple[str, bool]:
    """
    Find original_text and replace with cleaned_text.

    Only searches in conversation content BEFORE the config block to avoid
    accidentally replacing text within the config section itself.

    Supports prefix matching: if original_text ends with '...', treat it as
    a prefix and match until the next message delimiter or section break.

    Args:
        content: Content to process
        spec: ReplacementSpec with original and replacement text
        logger: Logger for warnings

    Returns:
        Tuple of (modified_content, was_replaced)
    """
    search_text = spec.original_text or spec.find_anchor
    replace_text = spec.cleaned_text or spec.replace_with

    if not search_text:
        logger.warning("    Replacement has no original_text to search for")
        return content, False

    # Find config block start to limit search area
    config_start = content.find(CONFIG_START_MARKER)
    search_area = content[:config_start] if config_start != -1 else content

    # Check if this is a prefix match (ends with ...)
    is_prefix_match = search_text.rstrip().endswith('...')
    if is_prefix_match:
        # Remove the ... for searching
        prefix_text = search_text.rstrip()[:-3].rstrip()
        logger.info(f"    Using prefix match for: {prefix_text[:40]}...")

        pos = find_anchor_position(search_area, prefix_text, None)
        if pos is None:
            logger.warning(f"    Prefix text not found: {prefix_text[:50]}...")
            return content, False

        # Find the end of this content block
        # Look for next message delimiter, section break, or significant marker
        rest_of_content = search_area[pos:]
        end_patterns = [
            r'\n\n---\n',                    # Section break
            r'\n=== MESSAGE \d+',            # Message delimiter
            r'\n## Message \d+',             # Formatted message header
            r'\n\*\*Error fixes:\*\*',       # Error fixes section
            r'\n\*\*Language fixes:\*\*',    # Language fixes section
        ]

        end_pos = len(search_area)  # Default to end of search area
        for pattern in end_patterns:
            match = re.search(pattern, rest_of_content)
            if match:
                candidate_end = pos + match.start()
                if candidate_end < end_pos:
                    end_pos = candidate_end

        # Replace the entire block from prefix start to block end
        result = content[:pos] + replace_text + content[end_pos:]
        return result, True

    # Standard exact match
    pos = find_anchor_position(search_area, search_text, None)
    if pos is None:
        logger.warning(f"    Replacement text not found: {search_text[:50]}...")
        return content, False

    # Find the full extent of the text to replace
    anchor_match = re.search(re.escape(search_text), search_area[pos:])
    if not anchor_match:
        return content, False

    end_pos = pos + anchor_match.end()

    # Replace only in the conversation area, preserving config block
    result = content[:pos] + replace_text + content[end_pos:]

    return result, True


def apply_mid_conversation_markers(
    content: str,
    specs: List[MidConversationTranscription],
    logger: logging.Logger
) -> Tuple[str, int]:
    """
    Mark mid-conversation raw transcripts for removal from transcript file.

    Finds messages starting with the raw_anchor and replaces their content
    with a placeholder note. Used on the transcript output only (full output
    keeps both raw and cleaned).

    Args:
        content: Transcript content to process
        specs: List of MidConversationTranscription specs
        logger: Logger for warnings

    Returns:
        Tuple of (modified_content, count_of_replacements)
    """
    count = 0
    result = content

    for spec in specs:
        if not spec.raw_anchor:
            continue

        # Message format: ## Message N - Role\n\nContent
        # We want to find the message containing the anchor and replace its content
        # Pattern: find the anchor, then work backwards to find the message header

        # Use fuzzy matching to handle minor punctuation differences
        anchor_pos = fuzzy_find_anchor(result, spec.raw_anchor)
        if anchor_pos is None:
            logger.warning(f"    Mid-conversation anchor not found: {spec.raw_anchor[:50]}...")
            continue

        # Find the message header before this anchor
        # Look for "## Message N - " pattern going backwards
        # Handle first message (no leading newline) and subsequent messages
        search_area = result[:anchor_pos]
        header_match = None
        for match in re.finditer(r'(?:^|\n)(## Message \d+ - \w+)\n', search_area, re.MULTILINE):
            header_match = match  # Keep the last match (closest to anchor)

        if not header_match:
            logger.warning(f"    Could not find message header for anchor: {spec.raw_anchor[:50]}...")
            continue

        # Find where this message ends (next message header or config block or end)
        message_start = header_match.end()
        rest_of_content = result[message_start:]

        # Look for next message header or config block
        end_patterns = [
            r'\n---\n\n## Message \d+',
            r'\n=== EXPORT CONFIG ===',
            r'\n---\n\n## End of Transcript',
        ]

        message_end = len(result)
        for pattern in end_patterns:
            end_match = re.search(pattern, rest_of_content)
            if end_match:
                potential_end = message_start + end_match.start()
                if potential_end < message_end:
                    message_end = potential_end

        # Replace the message content with placeholder
        placeholder = "\n[Raw transcription removed - cleaned version follows]\n"
        result = result[:message_start] + placeholder + result[message_end:]
        count += 1
        logger.info(f"    Marked raw transcript for removal: {spec.raw_anchor[:40]}...")

    return result, count


def extract_summary_section(content: str) -> str:
    """
    Extract the summary section from the export.

    The summary section appears after the EXPORT CONFIG block and
    starts with frontmatter (---) followed by ## Summary.

    Args:
        content: Full file content

    Returns:
        Summary section text, or empty string if not found
    """
    # Only look for Summary AFTER the config block ends
    # to avoid matching "Summary" in conversation content
    config_end_match = re.search(re.escape(CONFIG_END_MARKER), content)
    if not config_end_match:
        return ""

    search_start = config_end_match.end()
    search_content = content[search_start:]

    # Look for Summary heading (with or without ## prefix, with or without "Long")
    patterns = [
        r'^## Long Summary\s*\n',
        r'\n## Long Summary\s*\n',
        r'^## Summary\s*\n',
        r'\n## Summary\s*\n',
        r'^Long Summary\s*\n',  # Without ## prefix
        r'\nLong Summary\s*\n', # Without ## prefix, after newline
        r'^Summary\s*\n',      # Without ## prefix
        r'\nSummary\s*\n',     # Without ## prefix, after newline
    ]

    start = None
    for pattern in patterns:
        match = re.search(pattern, search_content, re.MULTILINE)
        if match:
            start = search_start + match.start()
            if content[start] == '\n':
                start += 1
            break

    if start is None:
        return ""

    # Find the end
    end_patterns = [
        r'\nbrief_description:',
        r'\n---\s*\ntype: continuation-packet',
        r'\n```\s*\nbrief_description:',
    ]

    end = len(content)
    for pattern in end_patterns:
        end_match = re.search(pattern, content[start:])
        if end_match:
            end = min(end, start + end_match.start())

    return content[start:end].strip()


def truncate_at_export_config(content: str) -> str:
    """
    Truncate content at the export config block.

    Returns content up to (but not including) the config block,
    backing up to the start of the message containing the config.

    Args:
        content: Formatted transcript content

    Returns:
        Content before the config block
    """
    # Find where the config block starts in the formatted content
    config_patterns = [
        r'=== EXPORT CONFIG ===',
        r'```yaml\s*\n\s*=== EXPORT CONFIG ===',
    ]

    config_start = len(content)
    for pattern in config_patterns:
        match = re.search(pattern, content)
        if match:
            config_start = min(config_start, match.start())

    if config_start == len(content):
        # No config found, return everything
        return content.strip()

    # Back up to find the start of the message containing the config
    # Look for the preceding "## Message N" header
    before_config = content[:config_start]
    last_header = before_config.rfind('## Message ')
    if last_header != -1:
        # Cut at the header that contains the export config
        return content[:last_header].strip()

    return before_config.strip()


def strip_frontmatter(content: str) -> str:
    """
    Remove YAML frontmatter from content if present.

    Frontmatter is defined as content between --- markers at the start.

    Args:
        content: Content that may have frontmatter

    Returns:
        Content without frontmatter
    """
    stripped = content.strip()
    if not stripped.startswith('---'):
        return content

    # Find the closing ---
    # Skip the first --- and look for the next one
    end_match = re.search(r'\n---\s*\n', stripped[3:])
    if end_match:
        # Return content after the closing ---
        return stripped[3 + end_match.end():].strip()

    return content


def extract_raw_transcript(content: str) -> str:
    """
    Extract everything BEFORE the export config block from raw content.

    This is the raw conversation without config/summary/continuation.
    Also strips any existing frontmatter so we can add our own.

    Args:
        content: Raw file content

    Returns:
        Content before config block, without frontmatter
    """
    # Find where the config block starts
    config_patterns = [
        r'```yaml\s*\n\s*=== EXPORT CONFIG ===',
        r'=== EXPORT CONFIG ===',
    ]

    config_start = len(content)
    for pattern in config_patterns:
        match = re.search(pattern, content)
        if match:
            config_start = min(config_start, match.start())

    if config_start == len(content):
        # No config found, return everything (minus frontmatter)
        return strip_frontmatter(content).strip()

    # Return content before config, minus any frontmatter
    return strip_frontmatter(content[:config_start]).strip()


def infer_message_roles(messages: List[Message]) -> List[Message]:
    """
    Infer roles for UNKNOWN messages based on conversation patterns.

    Conversations alternate user/assistant, so if we know one, we can infer others.

    Args:
        messages: List of messages with some UNKNOWN roles

    Returns:
        Same list with roles inferred where possible
    """
    # First pass: mark obvious ones
    for msg in messages:
        if msg.role == "UNKNOWN":
            first_line = msg.content.split('\n')[0].strip() if msg.content else ""
            # User messages often start lowercase, end with ?, or are short commands
            if first_line and (first_line[0].islower() or first_line.endswith('?')):
                msg.role = "USER"
            # Assistant messages often have thinking summaries
            elif first_line and re.match(r'^[A-Z][a-z]+(?:ing|ed|ion)\s', first_line):
                msg.role = "ASSISTANT"

    # Second pass: alternate based on known roles
    # If message N is User, message N+1 is likely Assistant
    for i in range(len(messages) - 1):
        if messages[i].role in ("USER", "ASSISTANT") and messages[i+1].role == "UNKNOWN":
            messages[i+1].role = "ASSISTANT" if messages[i].role == "USER" else "USER"

    # Third pass: go backwards for any remaining
    for i in range(len(messages) - 1, 0, -1):
        if messages[i].role in ("USER", "ASSISTANT") and messages[i-1].role == "UNKNOWN":
            messages[i-1].role = "USER" if messages[i].role == "ASSISTANT" else "ASSISTANT"

    return messages


def extract_full_transcript(messages: List[Message], config: ExportConfig) -> str:
    """
    Build the full transcript from cleaned messages.

    Note: Message numbers in output use 0-based indexing during processing
    to match internal references. Call renumber_messages_one_indexed() on
    the final output to convert to 1-based indexing for human readability.

    Args:
        messages: List of Message objects
        config: ExportConfig for reference

    Returns:
        Formatted transcript with ## Message N - Role headers
    """
    # Infer roles for UNKNOWN messages
    messages = infer_message_roles(messages)

    parts = []

    for msg in messages:
        # Skip empty messages
        if not msg.content.strip():
            continue

        # Format header: "## Message N - Role"
        if msg.role == "USER":
            role_display = "User"
        elif msg.role == "ASSISTANT":
            role_display = "Assistant"
        else:
            role_display = "Unknown"

        header = f"## Message {msg.index} - {role_display}"

        parts.append(header)
        parts.append("")
        parts.append(msg.content)
        parts.append("")
        parts.append("---")
        parts.append("")

    return '\n'.join(parts)


def renumber_messages_one_indexed(content: str) -> str:
    """
    Convert 0-indexed message numbers to 1-indexed for human readability.

    This is applied as a final step after all processing (anchor removal,
    replacements, etc.) so that internal references remain consistent during
    processing.

    Converts patterns like:
      "## Message 0 - User" -> "## Message 1 - User"
      "## Message 5 - Assistant" -> "## Message 6 - Assistant"

    Args:
        content: Transcript content with 0-indexed message numbers

    Returns:
        Content with 1-indexed message numbers
    """
    def increment_match(match):
        num = int(match.group(1))
        role = match.group(2)
        return f"## Message {num + 1} - {role}"

    return re.sub(
        r'## Message (\d+) - (User|Assistant|Unknown)',
        increment_match,
        content
    )


def add_transcript_references(
    summary_content: str,
    transcript_filenames: List[str]
) -> str:
    """
    Add a "Related Transcripts:" section to summary content after frontmatter.

    Args:
        summary_content: Summary content (with or without frontmatter)
        transcript_filenames: List of transcript filenames to reference

    Returns:
        Summary content with transcript references inserted
    """
    if not transcript_filenames:
        return summary_content

    # Format the transcript reference(s)
    if len(transcript_filenames) == 1:
        ref_line = f"**Related Transcripts:** {transcript_filenames[0]}"
    else:
        ref_line = "**Related Transcripts:**\n" + "\n".join(f"- {f}" for f in transcript_filenames)

    # Find where to insert (after frontmatter if present)
    if summary_content.strip().startswith('---'):
        # Find the closing ---
        lines = summary_content.split('\n')
        in_frontmatter = False
        end_idx = 0

        for i, line in enumerate(lines):
            if line.strip() == '---':
                if not in_frontmatter:
                    in_frontmatter = True
                else:
                    end_idx = i + 1
                    break

        if end_idx > 0:
            # Insert after frontmatter
            before = '\n'.join(lines[:end_idx])
            after = '\n'.join(lines[end_idx:]).lstrip('\n')
            return f"{before}\n\n{ref_line}\n\n{after}"

    # No frontmatter, insert at beginning
    return f"{ref_line}\n\n{summary_content}"


def consolidate_transcription_fixes(
    content: str,
    logger: logging.Logger
) -> str:
    """
    Scan for **Error fixes:** and **Language fixes:** sections and consolidate
    them into a Transcription Patterns section at the end of the transcript.

    The inline sections are preserved (for local context), and a consolidated
    summary is appended at the end for reference.

    Args:
        content: Transcript content with inline fix sections
        logger: Logger for info/warnings

    Returns:
        Content with consolidated Transcription Patterns section appended
    """
    error_fixes = []
    language_fixes = []

    # Pattern to find message headers and extract message number
    message_pattern = re.compile(r'## Message (\d+) - (User|Assistant|Unknown)')

    # Find all **Error fixes:** sections
    # These appear after cleaned transcripts, typically in assistant messages
    error_section_pattern = re.compile(
        r'\*\*Error fixes:\*\*\s*\n((?:(?:\d+\.|-).*\n?)+)',
        re.MULTILINE
    )

    for match in error_section_pattern.finditer(content):
        section_text = match.group(1).strip()
        # Find which message this belongs to by looking backwards
        before_match = content[:match.start()]
        msg_matches = list(message_pattern.finditer(before_match))
        msg_num = msg_matches[-1].group(1) if msg_matches else "?"

        # Parse individual fixes
        for line in section_text.split('\n'):
            line = line.strip()
            if line and (line[0].isdigit() or line.startswith('-')):
                # Clean the line - remove leading number/bullet
                fix = re.sub(r'^[\d]+\.\s*|^-\s*', '', line).strip()
                if fix and '→' in fix:
                    error_fixes.append((fix, f"Message {msg_num}"))

    # Find all **Language fixes:** sections
    language_section_pattern = re.compile(
        r'\*\*Language fixes:\*\*\s*\n((?:(?:\d+\.|-).*\n?)+)',
        re.MULTILINE
    )

    for match in language_section_pattern.finditer(content):
        section_text = match.group(1).strip()
        # Find which message this belongs to
        before_match = content[:match.start()]
        msg_matches = list(message_pattern.finditer(before_match))
        msg_num = msg_matches[-1].group(1) if msg_matches else "?"

        # Parse individual fixes
        for line in section_text.split('\n'):
            line = line.strip()
            if line and (line[0].isdigit() or line.startswith('-')):
                fix = re.sub(r'^[\d]+\.\s*|^-\s*', '', line).strip()
                if fix:
                    language_fixes.append((fix, f"Message {msg_num}"))

    if not error_fixes and not language_fixes:
        logger.info("  No transcription fixes found to consolidate")
        return content

    logger.info(f"  Consolidating {len(error_fixes)} error fixes and {len(language_fixes)} language fixes")

    # Build the consolidated section
    consolidated = [
        "",
        "---",
        "",
        "## Transcription Patterns (Consolidated)",
        "",
    ]

    if error_fixes:
        consolidated.append("### Error Fixes")
        consolidated.append("")
        consolidated.append("| Original | Corrected | Context |")
        consolidated.append("|----------|-----------|---------|")
        for fix, context in error_fixes:
            # Parse "original" → "corrected" format
            if '→' in fix:
                parts = fix.split('→', 1)
                original = parts[0].strip().strip('"')
                corrected = parts[1].strip().strip('"')
                # Handle trailing context in parens
                extra_context = ""
                if '(' in corrected:
                    idx = corrected.rfind('(')
                    extra_context = corrected[idx:].strip('()')
                    corrected = corrected[:idx].strip().strip('"')
                context_str = f"{context}" + (f" - {extra_context}" if extra_context else "")
                consolidated.append(f'| "{original}" | "{corrected}" | {context_str} |')
        consolidated.append("")

    if language_fixes:
        consolidated.append("### Language Fixes")
        consolidated.append("")
        consolidated.append("| Fix Type | Description | Context |")
        consolidated.append("|----------|-------------|---------|")
        for fix, context in language_fixes:
            # Categorize the fix
            fix_lower = fix.lower()
            if 'removed' in fix_lower and ('filler' in fix_lower or 'um' in fix_lower or 'uh' in fix_lower):
                fix_type = "Filler removal"
            elif 'removed' in fix_lower:
                fix_type = "Removal"
            elif 'false start' in fix_lower or 'repetition' in fix_lower:
                fix_type = "False start"
            elif 'cleaned' in fix_lower:
                fix_type = "Cleanup"
            else:
                fix_type = "Language fix"
            consolidated.append(f"| {fix_type} | {fix} | {context} |")
        consolidated.append("")

    return content + '\n'.join(consolidated)
