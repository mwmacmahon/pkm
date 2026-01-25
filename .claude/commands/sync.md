# /project:sync - Sync content to Claude Projects

Generate bundles from reference docs for upload to Claude Projects.

## Instructions

### 1. Run the Sync Script

```bash
python scripts/sync.py --verbose
```

The sync script now uses **profile-based redaction**:
- Each bundle is mapped to a profile (work → work, general → general, meta → meta)
- Profiles define which sensitivity categories to redact
- Captured conversations are processed through convo-processor with appropriate `--redact` flags

### 2. Review the Output

The script will show:
- Profile used for each bundle
- Redaction categories applied
- Files matched per bundle (work, general, meta, shared)
- Tag-based filtering applied
- Output written to `bundles/`

### 3. Upload to Claude Projects

After syncing:
- Upload files from `bundles/{bundle-name}/` to corresponding Claude Projects
- Work bundle → Work project (redacted: health, personal, names, financial)
- General bundle → General project (redacted: health, financial)
- Meta bundle → Planning project (no redaction)

## Profile System

Profiles are defined in `config/profiles/`:

| Profile | Bundle | Redacts |
|---------|--------|---------|
| work | work | health, personal, names, financial |
| general | general, shared | health, financial |
| meta | meta | (none) |

Profile settings:
- `redaction.categories`: List of sensitivity categories to redact
- `variants.generate_lite`: Whether to prefer lite transcripts
- `output.prefer_lite`: Whether bundle should use lite variants

## Bundles

Bundles are defined in `config/bundles.yaml`:

| Bundle | Description | Include | Exclude |
|--------|-------------|---------|---------|
| work | Work-related content | scope:work | sensitive |
| general | Home/personal content | scope:home,personal | sensitive |
| meta | PKM system docs | scope:meta | sensitive |
| shared | Cross-scope | scope:shared | sensitive |

## How Redaction Works

1. For each bundle, sync.py loads the corresponding profile
2. For captured conversations with canonical files:
   - Runs `convo-processor variants --redact {categories}`
   - Uses the redacted variants in the bundle
3. For non-captured files (reference docs, prompts):
   - Copies directly (no redaction needed)

Example for work bundle:
```
canonical.md → convo-processor variants --redact health,personal,names,financial → transcript.md (redacted)
```

## Usage

```
/project:sync                    # Sync all bundles
/project:sync --bundle work      # Sync specific bundle
/project:sync --dry-run          # Preview without changes
/project:sync --verbose          # Show detailed output
```

## Options

- `--bundle {name}` or `-b`: Sync specific bundle only
- `--dry-run` or `-n`: Preview without making changes
- `--verbose` or `-v`: Show detailed output

$ARGUMENTS

## After Completion

After syncing completes successfully, offer to run `/obsidian-sync` to propagate changes to the Obsidian vault for mobile access.

Say something like:
> "Sync complete. Would you like me to run `/obsidian-sync` to update the Obsidian vault?"
