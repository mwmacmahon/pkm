# convo-processor Claude Code Integration

This directory contains Claude Code skills for the convo-processor tool.

## Overview

convo-processor is a standalone tool for processing Claude conversation exports. It converts raw bookmarklet exports into structured, canonical files with optional variant generation.

## Skills

| Skill | Description |
|-------|-------------|
| `/convo:process` | Full pipeline: raw → canonical → variants |
| `/convo:canonicalize` | Step 1 only: raw → canonical file |
| `/convo:variants` | Step 2 only: canonical → transcript/lite/summary |

## Typical Workflow

```
1. Export conversation from Claude Projects (via bookmarklet)
2. /convo:process input.md -o output/
3. Review output files
```

## CLI Reference

```bash
# Step 1: Canonicalize (creates rich frontmatter)
python cli.py canonicalize raw.md -o output/

# Step 2: Generate variants
python cli.py variants canonical.md -o output/

# Full pipeline (legacy v1)
python cli.py process raw.md -o output/

# With redaction (for profile-based sync)
python cli.py variants canonical.md -o output/ --redact health,personal
```

## Key Features

- **UI artifact cleaning**: Removes timestamps, "Show more", thinking indicators
- **Transcription corrections**: Fixes voice mishearings (lamb da → Lambda)
- **Section removal**: Anchor-based removal of tangents
- **Code block processing**: Summarize, keep, remove, or extract
- **Sensitivity redaction**: Category-based term/section redaction
- **v1/v2 auto-detection**: Handles both legacy and new config formats
