"""
Data classes for PKM intake processing.

This module defines the structured data types used to pass information
between processing stages. Using dataclasses provides clear contracts
and makes debugging easier by having well-defined shapes.

Contents:
    - AnchorSpec: Generic anchor-based removal specification
    - ReplacementSpec: Text replacement specification
    - ExportConfig: Parsed EXPORT CONFIG block
    - Message: A single conversation message
    - ProcessingMetrics: Statistics from processing
    - ProcessingResult: Output of processing a single file

These are stable data structures - changes here usually mean the
config format itself is changing.

Usage:
    from helpers.models import ExportConfig, Message, ProcessingResult
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Dict, Any


@dataclass
class AnchorSpec:
    """Specification for finding and removing content by anchors.

    Used for both sections_to_remove and outputs_to_remove in config.
    """
    start_anchor: str
    end_anchor: str
    start_context: Optional[str] = None
    end_context: Optional[str] = None
    reason: str = ""


@dataclass
class ReplacementSpec:
    """Specification for transcription replacement.

    Supports both new field names (original_text/cleaned_text) and
    legacy field names (find_anchor/replace_with) for backwards compatibility.
    """
    original_text: str  # The exact raw text to find
    cleaned_text: str = ""  # What to replace it with
    # Legacy field names for backwards compatibility
    find_anchor: str = ""
    replace_with: str = ""


@dataclass
class MidConversationTranscription:
    """Specification for mid-conversation voice transcript cleanup.

    When a raw voice transcript was pasted and cleaned inline during
    the conversation, this marks the raw message for special handling:
    - Transcript file: raw replaced with placeholder
    - Full file: both raw and cleaned kept
    """
    raw_anchor: str  # First 15-25 words of the raw transcript message
    cleaned_follows: bool = True  # Whether cleaned version is in next assistant message


@dataclass
class ExportConfig:
    """Parsed EXPORT CONFIG block from an intake file."""
    filename_base: str
    project: str
    outputs: str = "keep_all"  # finished_only | keep_all | omit_all
    sections_to_remove: List[AnchorSpec] = field(default_factory=list)
    outputs_to_remove: List[AnchorSpec] = field(default_factory=list)
    transcription_replacements: List[ReplacementSpec] = field(default_factory=list)
    mid_conversation_transcriptions: List['MidConversationTranscription'] = field(default_factory=list)
    transcription_errors: List[Dict[str, Any]] = field(default_factory=list)
    continuation_packet: bool = False
    brief_description: str = ""
    raw_block: str = ""  # Original config block text for reference


@dataclass
class Message:
    """A single message from a conversation transcript."""
    index: int
    role: str  # USER, ASSISTANT, UNKNOWN
    content: str
    raw_content: str  # Content before cleanup


@dataclass
class ProcessingMetrics:
    """Metrics collected during file processing."""
    input_lines: int = 0
    input_messages: int = 0
    summary_lines: int = 0
    full_lines: int = 0
    sections_removed: int = 0
    outputs_removed: int = 0
    replacements_applied: int = 0
    haiku_input_tokens: int = 0
    haiku_output_tokens: int = 0


@dataclass
class ProcessingResult:
    """Result of processing a single intake file."""
    success: bool
    input_file: Path
    summary_file: Optional[Path] = None
    full_file: Optional[Path] = None
    error: Optional[str] = None
    skipped_reason: Optional[str] = None
    metrics: Optional[ProcessingMetrics] = None
