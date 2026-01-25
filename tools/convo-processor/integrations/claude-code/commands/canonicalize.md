# /convo:canonicalize - Step 1: Create Canonical File

Convert a raw conversation export into a canonical file with rich frontmatter.

## Usage

```
/convo:canonicalize <input-file> [options]
```

## What This Does

1. **Parse CONFIG block** - Extract processing instructions from export
2. **Apply corrections** - Fix voice transcription mishearings
3. **Clean UI artifacts** - Remove timestamps, "Show more", thinking indicators
4. **Generate frontmatter** - Create v2 YAML with all metadata
5. **Extract backmatter** - Capture summary and continuation sections

## Output

Creates a single canonical file with structure:

```markdown
---
title: "Conversation Title"
slug: 2026-01-24-topic-slug
date: 2026-01-24
source: claude-projects
tags: [work, technical]

sections_remove:
  - start: "tangent anchor"
    end: "end of tangent"
    description: "off-topic discussion"

sensitivity:
  terms:
    health: [therapy, medication]
---

[Main conversation content - cleaned]

---

<!-- === BACKMATTER === -->

## Summary

[AI-generated summary]

## Continuation Context

[Context for follow-up sessions]
```

## Options

- `-o, --output <dir>` - Output directory
- `--corrections <file>` - Custom corrections YAML
- `-n, --dry-run` - Preview without writing
- `-v, --verbose` - Detailed logging

## Examples

```bash
# Basic canonicalization
python cli.py canonicalize export.md -o ./output/

# With custom corrections
python cli.py canonicalize export.md -o ./output/ --corrections my-fixes.yaml

# Preview output
python cli.py canonicalize export.md -o ./output/ -n -v
```

## Notes

- The canonical file is the source of truth
- Variants (transcript, lite, summary) are derived from it
- Config version (v1 vs v2) is auto-detected
- v1 configs are automatically migrated to v2 format
