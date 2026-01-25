# /project:intake - Process intake files

Process raw conversation exports from intake folders into v6 reference structure.

## Instructions

### 1. Discover Intake Files

First, find files in the intake folder:
```bash
ls -la intake/*.md 2>/dev/null || echo "No files in intake/"
```

### 2. Determine Format and Process

For each file, check the format and use the appropriate processor:

**Check format:**
```bash
# Look for v2 indicators (title:, slug:, sections_remove:)
grep -l "^title:\|^slug:\|sections_remove:" intake/*.md 2>/dev/null && echo "v2 format files found"

# Look for v1 indicators (filename_base:, sections_to_remove:)
grep -l "^filename_base:\|sections_to_remove:" intake/*.md 2>/dev/null && echo "v1 format files found"
```

**For v2 format exports (recommended):**
Use convo-processor for the two-step pipeline:

```bash
# Step 1: Canonicalize (creates canonical file with rich frontmatter)
python tools/convo-processor/cli.py canonicalize intake/export.md -o reference/captured/$(date +%Y-%m)/

# Step 2: Generate variants (transcript, transcript-lite, summary)
python tools/convo-processor/cli.py variants reference/captured/YYYY-MM/canonical-slug.md -o reference/captured/YYYY-MM/slug/
```

**For v1 format exports (legacy):**
Use the legacy processor:
```bash
python scripts/process-intake.py --verbose
```

### 3. Handle Output Routing

After processing, files go to:
- `reference/captured/YYYY-MM/YYYY-MM-DD-slug/` - canonical.md, transcript.md, summary.md
- `knowledge-capture/YYYY-MM/` - mining queue copy (for unmined transcripts)

### 4. Move Processed Files

After successful processing:
```bash
mv intake/processed-file.md intake/processed/
```

## v2 vs v1 Format

| Feature | v2 (convo-processor) | v1 (process-intake.py) |
|---------|---------------------|------------------------|
| Config fields | title, slug, sections_remove | filename_base, sections_to_remove |
| Output | canonical → variants | transcript, summary, raw |
| Sensitivity | Full redaction support | None |
| Profile integration | Yes (--redact flag) | No |

## Options

**convo-processor (v2):**
- `--dry-run` or `-n`: Preview without making changes
- `--corrections PATH`: Use custom corrections file
- `--redact CATEGORIES`: Apply sensitivity redaction

**process-intake.py (v1):**
- `--dry-run`: Preview without making changes
- `--force`: Process uncommitted files
- `--project [name]`: Only process specific project
- `-y`: Skip interactive confirmation

## Quick Workflow

For a typical v2 export:
```bash
# 1. Check what's in intake
ls intake/*.md

# 2. Process each file
for f in intake/*.md; do
  python tools/convo-processor/cli.py canonicalize "$f" -o reference/captured/$(date +%Y-%m)/ && \
  mv "$f" intake/processed/
done

# 3. Generate variants for new canonical files
for f in reference/captured/*/canonical-*.md; do
  dir=$(dirname "$f")
  python tools/convo-processor/cli.py variants "$f" -o "$dir/"
done
```

## After Completion

After processing completes, offer to run `/project:sync` to generate bundles for Claude Projects.
