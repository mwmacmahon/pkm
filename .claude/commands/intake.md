# /project:intake - Process intake files

Process raw conversation exports from intake folders.

## Instructions

1. Run the intake processor:
   ```bash
   python scripts/process-intake.py --verbose
   ```

2. Review the output:
   - Files processed successfully
   - Files skipped (legacy format or uncommitted)
   - Any errors

3. For legacy files (no EXPORT CONFIG block):
   - These need the config block added before they can be processed
   - Use `/project:convert` to analyze the file and generate the config

4. After processing:
   - Check `projects/*/history/` for new files
   - Check `projects/*/reference/History Tracker.md` for updated entries

## Options

- `--dry-run`: Preview without making changes
- `--force`: Process uncommitted files
- `--project [name]`: Only process specific project
- `-y`: Skip interactive confirmation

## Usage

```
/project:intake           # Process all
/project:intake --dry-run # Preview only
/project:intake -p work   # Work project only
```

## After Completion

After processing completes, offer to run `/sync` to update claude_sync/ directories.
