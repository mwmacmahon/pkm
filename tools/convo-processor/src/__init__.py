"""
convo-processor: Standalone CLI for processing Claude conversation exports.

Two-step pipeline:
1. canonicalize: Raw input → Canonical file with rich frontmatter
2. variants: Canonical file → transcript, transcript-lite, summary

Quick usage:
    from src import canonicalize, generate_variants
    canonical_content, config, backmatter = canonicalize(Path("input.md"))
    result = generate_variants(Path("canonical.md"))

Legacy v1 pipeline still supported via process command.
"""

# === V2 Pipeline (recommended) ===
from .canonicalize import canonicalize, canonicalize_from_content, load_corrections
from .variants import generate_variants, generate_variants_from_content, VariantOptions, VariantResult

# V2 Data structures
from .models import (
    CanonicalConfig,
    SectionSpec,
    CodeBlockSpec,
    TranscriptionFix,
    Backmatter,
    Sensitivity,
    SensitivityTerms,
    SensitivitySection,
)

# Parsing utilities (v1/v2)
from .parsing import (
    extract_config_block,
    extract_all_config_blocks,
    parse_config_block_auto,
    extract_backmatter,
    detect_config_version,
    parse_messages,
)

# === V1 Pipeline (legacy compatibility) ===
from .models import (
    AnchorSpec,
    ReplacementSpec,
    MidConversationTranscription,
    ExportConfig,
    Message,
    ProcessingResult,
)
from .parsing import parse_config_block
from .content import (
    remove_by_anchors,
    apply_replacement,
    extract_summary_section,
    extract_full_transcript,
    truncate_at_export_config,
)

__version__ = "2.0.0"
__all__ = [
    # V2 Functions
    "canonicalize",
    "canonicalize_from_content",
    "generate_variants",
    "generate_variants_from_content",
    "load_corrections",
    # V2 Data structures
    "CanonicalConfig",
    "SectionSpec",
    "CodeBlockSpec",
    "TranscriptionFix",
    "Backmatter",
    "Sensitivity",
    "SensitivityTerms",
    "SensitivitySection",
    "VariantOptions",
    "VariantResult",
    # Parsing utilities
    "extract_config_block",
    "extract_all_config_blocks",
    "parse_config_block_auto",
    "extract_backmatter",
    "detect_config_version",
    "parse_messages",
    # V1 Legacy
    "AnchorSpec",
    "ReplacementSpec",
    "MidConversationTranscription",
    "ExportConfig",
    "Message",
    "ProcessingResult",
    "parse_config_block",
    "remove_by_anchors",
    "apply_replacement",
    "extract_summary_section",
    "extract_full_transcript",
    "truncate_at_export_config",
]
