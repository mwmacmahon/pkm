# /project:sync - Sync content to Claude Projects

Sync prompts, reference docs, and history summaries to `claude_sync/` directories for upload to Claude Projects.

## Instructions

1. Run the sync script with the desired summary mode:
   ```bash
   python scripts/sync-projects.py --verbose
   ```

2. Review the output:
   - Phase 1: Shared prompts synced to all projects
   - Phase 2: Project-specific content + summaries synced
   - Phase 3: Cross-project content aggregated to planning

3. After syncing:
   - Upload updated files from `claude_sync/` to Claude Projects
   - Or use the files as context in Claude Code

## Summary Modes

Control which history summaries are synced with `--summaries`:

| Mode | Flag | Behavior |
|------|------|----------|
| All (default) | `--summaries all` | Sync all summaries including mined |
| Unmined only | `--summaries unmined` | Only sync summaries not yet mined |
| None | `--summaries none` | Don't sync any history summaries |

## Usage

```
/project:sync                    # Default: all summaries
/project:sync --summaries all    # Explicit: all summaries
/project:sync --summaries unmined # Only unmined summaries
/project:sync --summaries none   # No summaries
/project:sync --dry-run          # Preview without changes
```

## Arguments

Pass arguments after the skill name:
- `--summaries {all,unmined,none}` or `-s`: Summary sync mode
- `--dry-run` or `-n`: Preview without making changes
- `--verbose` or `-v`: Show detailed output

$ARGUMENTS

## After Completion

After syncing completes successfully, offer to run `/obsidian-sync` to propagate changes to the Obsidian vault for mobile access.

Say something like:
> "Sync complete. Would you like me to run `/obsidian-sync` to update the Obsidian vault?"
