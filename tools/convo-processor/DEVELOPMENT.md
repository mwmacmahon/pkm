# convo-processor Development Guide

Quick reference for understanding and extending the codebase.

## Architecture Overview

```
┌─────────────┐     ┌──────────────┐     ┌────────────┐
│  Raw Input  │────▶│  Canonical   │────▶│  Variants  │
│   (.md)     │     │    File      │     │ (3 files)  │
└─────────────┘     └──────────────┘     └────────────┘
       │                   │                   │
   cli.py              cli.py              cli.py
   canonicalize        (storage)           variants
       │                   │                   │
       ▼                   │                   ▼
 src/canonicalize.py       │           src/variants.py
       │                   │                   │
       ▼                   ▼                   ▼
 src/parsing.py ◀──────────┴──────────────────┘
       │
       ▼
 src/models.py
```

## Pipeline Steps

### Step 1: Canonicalize (`cli.py canonicalize`)
- Input: Raw export from Claude Projects
- Output: Canonical file with v2 frontmatter, clean content, backmatter

**Key files:**
- `src/canonicalize.py` - Main logic
- `src/parsing.py` - Config block extraction and parsing
- `config/corrections.yaml` - Transcription fixes

### Step 2: Variants (`cli.py variants`)
- Input: Canonical file
- Output: transcript.md, transcript-lite.md, summary.md

**Key files:**
- `src/variants.py` - All variant generation logic

## Module Responsibilities

| Module | Purpose | Key Functions |
|--------|---------|---------------|
| `cli.py` | CLI entry point | `cmd_canonicalize()`, `cmd_variants()` |
| `src/models.py` | Data structures | `CanonicalConfig`, `SectionSpec`, `Backmatter` |
| `src/parsing.py` | Parse inputs | `extract_config_block()`, `parse_config_block_auto()` |
| `src/canonicalize.py` | Step 1 logic | `canonicalize()`, `apply_corrections()` |
| `src/variants.py` | Step 2 logic | `generate_variants()`, `apply_section_removals()` |
| `src/content.py` | Content transforms | `remove_by_anchors()` (legacy v1) |

## Data Structures

### CanonicalConfig (v2 frontmatter)
```python
@dataclass
class CanonicalConfig:
    title: str
    slug: str              # e.g., "2026-01-24-topic-slug"
    date: str              # YYYY-MM-DD
    source: str            # claude-projects | voice-memo | etc
    tags: List[str]
    sections_remove: List[SectionSpec]       # For transcript
    sections_lite_remove: List[SectionSpec]  # Additional for lite
    code_blocks: List[CodeBlockSpec]         # Code handling
    transcription_fixes_applied: List[TranscriptionFix]
    sensitivity: Sensitivity                 # Redaction rules
```

### Backmatter
```python
@dataclass
class Backmatter:
    summary: str           # From ## Summary section
    continuation: str      # From ## Continuation Context section
```

## Adding Features

### New transcription correction
Just add to `config/corrections.yaml`:
```yaml
- pattern: "misheard text"
  replacement: "Correct Text"
```

### New variant type
1. Add generation logic in `src/variants.py`
2. Add CLI flag in `cli.py` (variants_parser)
3. Update `VariantOptions` and `VariantResult` dataclasses

### New config field
1. Add to `CanonicalConfig` in `src/models.py`
2. Add parsing in `parse_v2_config_block()` in `src/parsing.py`
3. Add frontmatter generation in `generate_canonical_frontmatter()` in `src/canonicalize.py`

### New section removal type
1. Add to `SectionSpec` if new fields needed
2. Update `apply_section_removals()` in `src/variants.py`

## File Formats

### Raw Input (v1 or v2 CONFIG block)
```markdown
=== MESSAGE 0 | USER ===
Content...

=== MESSAGE 1 | ASSISTANT ===
Content...

```yaml
=== EXPORT CONFIG ===
title: "..."
slug: ...
...
=== END CONFIG ===
```

## Summary
...
```

### Canonical File Output
```markdown
---
title: "..."
slug: ...
sections_remove:
  - start: "anchor"
    end: "anchor"
---
[conversation content]
---
<!-- === BACKMATTER === -->
## Summary
...
## Continuation Context
...
```

## Testing

```bash
# Run all tests
python -m pytest tests/ -v

# Test canonicalize with dry run
python cli.py canonicalize tests/fixtures/001-simple-v2/input.md -n -v

# Test variants
python cli.py variants tests/fixtures/001-simple-v2/expected-canonical.md -o /tmp/test -v

# Full pipeline test
python cli.py canonicalize tests/fixtures/001-simple-v2/input.md -o /tmp/test
python cli.py variants /tmp/test/canonical-*.md -o /tmp/test
```

## Common Patterns

### Anchor-based operations
Most content manipulation uses anchor-based start/end patterns:
```python
spec = SectionSpec(start="text to find", end="end marker", description="why")
apply_section_removals(content, [spec], logger)
```

### Fuzzy matching
Anchors use fuzzy matching (case-insensitive, whitespace-normalized) to handle minor variations.

### Logger usage
All functions accept optional logger for consistent output:
```python
def my_function(content, logger=None):
    if logger is None:
        logger = logging.getLogger(__name__)
    logger.info("Processing...")
```
