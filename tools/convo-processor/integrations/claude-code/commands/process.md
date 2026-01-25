# /convo:process - Full Pipeline

Process a raw conversation export through the complete pipeline.

## Usage

```
/convo:process <input-file> [options]
```

## What This Does

1. **Canonicalize** (Step 1)
   - Parse CONFIG block from export
   - Apply transcription corrections
   - Clean UI artifacts (timestamps, "Show more", etc.)
   - Generate rich v2 frontmatter
   - Extract backmatter (summary, continuation)

2. **Generate Variants** (Step 2)
   - Create transcript.md (full content, sections_remove applied)
   - Create transcript-lite.md (lite sections + code blocks processed)
   - Create summary.md (from backmatter)

## Options

- `-o, --output <dir>` - Output directory (required for file output)
- `-n, --dry-run` - Show what would be done without writing files
- `-v, --verbose` - Detailed logging
- `--redact <categories>` - Redact sensitive content (e.g., `health,personal`)

## Examples

```bash
# Basic usage
python cli.py canonicalize export.md -o ./output/
python cli.py variants ./output/canonical-*.md -o ./output/

# Dry run first
python cli.py canonicalize export.md -o ./output/ -n

# With redaction for work profile
python cli.py variants canonical.md -o ./output/ --redact health,personal
```

## Workflow

When Claude Code runs this skill:

1. Locate the input file
2. Run canonicalize to create canonical file
3. Run variants to generate outputs
4. Report what was created

The canonical file is the source of truth - variants can be regenerated from it at any time.
