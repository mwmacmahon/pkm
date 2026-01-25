# /convo:variants - Step 2: Generate Variants

Generate transcript, transcript-lite, and summary from a canonical file.

## Usage

```
/convo:variants <canonical-file> [options]
```

## What This Does

1. **Parse canonical file** - Read frontmatter, content, backmatter
2. **Apply section removals** - Process sections_remove anchors
3. **Apply lite removals** - Additional sections_lite_remove for lite version
4. **Process code blocks** - Summarize, keep, remove, or extract per config
5. **Apply redaction** - Replace sensitive terms with [REDACTED] if requested
6. **Generate outputs** - Write transcript, lite, and summary files

## Outputs

| File | Description |
|------|-------------|
| `transcript-{slug}.md` | Full content with sections_remove applied |
| `transcript-lite-{slug}.md` | Compressed version with code blocks processed |
| `summary-{slug}.md` | Summary from backmatter |

## Options

- `-o, --output <dir>` - Output directory
- `-n, --dry-run` - Preview without writing
- `-v, --verbose` - Detailed logging
- `--no-transcript` - Skip transcript generation
- `--no-lite` - Skip transcript-lite generation
- `--no-summary` - Skip summary generation
- `--redact <categories>` - Redact sensitive terms (comma-separated)

## Redaction Categories

When using `--redact`, specify which sensitivity categories to redact:

| Category | Typical Content |
|----------|-----------------|
| `health` | Medical, therapy, medication references |
| `personal` | Private matters, relationships |
| `names` | Real names of people |
| `financial` | Salary, account numbers, financial details |

Example: `--redact health,personal,names`

## Examples

```bash
# Generate all variants
python cli.py variants canonical.md -o ./output/

# Only transcript
python cli.py variants canonical.md -o ./output/ --no-lite --no-summary

# With redaction for work profile
python cli.py variants canonical.md -o ./output/ --redact health,personal

# Dry run
python cli.py variants canonical.md -o ./output/ -n -v
```

## Notes

- Variants are deterministic - same canonical always produces same output
- Redaction is applied after section removal
- Code blocks are matched by 1-indexed ID from config
- Fuzzy anchor matching handles minor text variations
