# convo-processor

A tool for cleaning and structuring AI conversation exports, voice transcripts, and other long-form content.

## Overview

`convo-processor` implements a two-step pipeline:

1. **Canonicalize** — Transform raw exports into a canonical file with rich frontmatter
2. **Variants** — Generate transcript, transcript-lite, and summary from the canonical file

Processing is driven by a YAML config block that specifies what to keep, remove, or transform.

## Installation

```bash
git clone https://github.com/[org]/convo-processor
cd convo-processor
pip install pyyaml  # only dependency
```

## Quick Start

```bash
# Full pipeline: raw → canonical → variants
python cli.py process input.md -o output/

# Step 1 only: create canonical file
python cli.py canonicalize input.md -o output/

# Step 2 only: generate variants from canonical
python cli.py variants canonical.md -o output/

# Dry run (show what would happen)
python cli.py process input.md -o output/ --dry-run
```

## The Config Block

A config block is YAML embedded in your export that tells the processor what to do:

```yaml
=== EXPORT CONFIG ===
```yaml
title: "Session about PKM design"
slug: 2026-01-24-pkm-design
date: 2026-01-24
source: claude-projects
tags: [meta, internal]

sections_remove:
  - start: "exact text where removal begins"
    end: "exact text where removal ends"
    description: "why this is removed"
    replacement: "[Removed: reason]"

sections_lite_remove:
  - start: "verbose section start"
    end: "verbose section end"
    description: "removed from lite variant only"

code_blocks:
  - id: 1
    language: python
    lines: 45
    description: "main implementation"
    action: keep
  - id: 2
    language: python
    lines: 20
    description: "draft attempt"
    action: summarize

sensitivity:
  terms:
    health:
      - "therapy session"
    names:
      - "John Smith"
```
=== END CONFIG ===
```

**Config blocks can be created:**
1. **During conversation** — AI generates it when you say "done" (with export prompt loaded)
2. **Post-hoc via AI** — Future: `--analyze` flag for raw files without config
3. **Manually** — For full control

## Two-Step Pipeline

### Step 1: Canonicalize

Transforms raw input into a canonical file:

- Parses CONFIG block (v1 or v2 format, auto-detected)
- Applies transcription corrections from `config/corrections.yaml`
- Generates rich YAML frontmatter
- Extracts summary/continuation to backmatter

```bash
python cli.py canonicalize raw-export.md -o output/
# Creates: output/canonical-2026-01-24-pkm-design.md
```

### Step 2: Generate Variants

Derives output files from the canonical:

- `transcript.md` — Full content with sections_remove applied
- `transcript-lite.md` — Condensed: sections_lite_remove + code block summarization
- `summary.md` — Extracted from backmatter

```bash
python cli.py variants canonical.md -o output/
# Creates: output/transcript.md, output/transcript-lite.md, output/summary.md
```

### Sensitivity Redaction

Apply profile-based redaction at variant generation:

```bash
# Redact health and personal terms
python cli.py variants canonical.md -o output/ --redact health,personal

# All categories
python cli.py variants canonical.md -o output/ --redact health,personal,names,financial
```

Redacted content becomes `[REDACTED]` in the output.

## Code Block Actions

| Action | Effect in transcript | Effect in transcript-lite |
|--------|---------------------|---------------------------|
| `keep` | Included as-is | Included as-is |
| `summarize` | Included as-is | Replaced with `[Code: N lines lang - description]` |
| `remove` | Removed entirely | Removed entirely |
| `extract` | Replaced with reference | Replaced with reference, code written to artifact file |

## Transcription Corrections

Common voice transcription errors are fixed automatically:

```yaml
# config/corrections.yaml
corrections:
  - pattern: "lamb da"
    replacement: "Lambda"
  - pattern: "salmon"
    replacement: "SAML"
  - pattern: "easy to"
    replacement: "EC2"
```

Add your own patterns as you discover them.

## v1 vs v2 Format

The processor auto-detects and converts v1 format:

| v1 (legacy) | v2 (current) |
|-------------|--------------|
| `filename_base` | `title` + `slug` |
| `project` | `tags: [context]` |
| `sections_to_remove` | `sections_remove` |
| `start_anchor`/`end_anchor` | `start`/`end` |
| `outputs_to_remove` | `code_blocks` with actions |
| (none) | `sensitivity` for redaction |

## CLI Reference

```bash
# Commands
python cli.py canonicalize <file> [options]   # Step 1
python cli.py variants <canonical> [options]  # Step 2
python cli.py process <file> [options]        # Both steps

# Common options
-o, --output DIR       Output directory
-n, --dry-run          Show what would happen
--corrections PATH     Custom corrections file
--redact CATEGORIES    Apply redaction (health,personal,names,financial)
-v, --verbose          Detailed output
```

## Directory Structure

```
convo-processor/
├── cli.py                 # CLI entry point
├── src/
│   ├── models.py          # Data structures (v1/v2 schemas)
│   ├── parsing.py         # Config block parsing
│   ├── canonicalize.py    # Step 1 logic
│   ├── variants.py        # Step 2 logic
│   ├── content.py         # Content operations
│   └── output.py          # File writing
├── config/
│   └── corrections.yaml   # Transcription corrections
├── tests/
│   ├── fixtures/          # Test inputs and expected outputs
│   └── *.py               # Test modules
└── integrations/
    └── claude-code/       # Claude Code skills
        └── commands/
            ├── process.md
            ├── canonicalize.md
            └── variants.md
```

## Testing

```bash
# Run all tests
python -m pytest tests/ -v

# Run specific test module
python -m pytest tests/test_variants.py -v

# Quick check
python -m pytest tests/ -q
```

47 tests with 7 realistic fixtures covering common patterns.

## Integration

### With Claude Code

Skills are provided in `integrations/claude-code/`:

```bash
# Use directly
/convo:process path/to/export.md
/convo:canonicalize path/to/export.md
/convo:variants path/to/canonical.md
```

### With PKM System

When used as part of a PKM system, the wrapper scripts invoke convo-processor with profile-derived settings:

```bash
# PKM's sync.py calls:
python cli.py variants canonical.md -o output/ --redact health,personal,names,financial
```

### Standalone

Drop files in an input folder, process, get structured output:

```bash
python cli.py process inbox/*.md -o processed/
```

## Design Principles

**Deterministic processing.** AI suggests what to do (in the CONFIG block); the processor executes via string operations. Same config always produces same output.

**Auditable.** Config blocks are human-readable YAML. Frontmatter preserves all instructions.

**Local-first.** All processing runs locally. No API calls required.

**Two-step separation.** Canonicalization (may involve AI) is separate from variant generation (pure Python, deterministic).

## License

MIT
