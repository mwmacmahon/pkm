# PKM Scripts

Automation scripts for the PKM system.

## Setup

1. Copy `.env.example` to `.env` and add your Anthropic API key (optional, for Haiku features):
   ```bash
   cp .env.example .env
   # Edit .env and add your ANTHROPIC_API_KEY
   ```

2. Install dependencies:
   ```bash
   pip install anthropic python-dotenv
   ```

---

## Scripts

### `sync-projects.py`

Syncs content between projects and shared resources.

**Usage:**
```bash
# See what would happen (dry run)
python scripts/sync-projects.py --dry-run --verbose

# Actually sync
python scripts/sync-projects.py

# Verbose output
python scripts/sync-projects.py -v
```

**What it syncs:**

*TO each project's `claude_sync/`:*
- Shared prompts from `pkm/prompts/`
- PKM System Reference from `pkm/docs/`

*TO `planning/reference/project_content/`:*
- Content from each project's `prompts/`, `reference/`, `history/`
- **Excludes** `Full - *` transcript files (too large for context loading)

**When to run:**
- After editing any shared prompt in `prompts/`
- After editing PKM System Reference
- After processing new history items
- After pulling changes

---

### `process-intake.py`

Processes intake files containing `=== EXPORT CONFIG ===` blocks. Uses anchor-based content removal (regex) with optional Haiku API for enhanced cleanup.

**Usage:**
```bash
# Process with interactive confirmation (default)
python scripts/process-intake.py

# Dry run — see what would happen
python scripts/process-intake.py --dry-run --verbose

# Skip interactive prompts (auto mode)
python scripts/process-intake.py --auto
python scripts/process-intake.py -y

# Include uncommitted files (skip git safety check)
python scripts/process-intake.py --force

# Process only one project
python scripts/process-intake.py --project planning

# Verbose logging
python scripts/process-intake.py -v
```

**What it does:**
1. Scans all `projects/*/intake/` folders for markdown/txt files
2. Skips files without `=== EXPORT CONFIG ===` block (legacy format)
3. Skips uncommitted files unless `--force` is used
4. Parses messages by `=== MESSAGE N | ROLE ===` delimiters (from bookmarklet)
5. Parses the config block for:
   - `sections_to_remove` — anchor-based section removal
   - `outputs_to_remove` — anchor-based code/content removal
   - `transcription_replacements` — find/replace for messy voice text
6. Applies removals and replacements
7. Outputs three files to `projects/[project]/history/` subfolders:
   - `summary/Summary - [filename].md` — The structured summary section
   - `transcript/Transcript - [filename].md` — Raw conversation (before export config) with removals applied
   - `full/Full - [filename].md` — Formatted full transcript with message headers
8. Updates `History Tracker.md` with the new entry
9. Deletes the original intake file

**Interactive Mode (Default):**
After processing each file, shows metrics and waits for confirmation:
- Input/output line counts
- Sections and outputs removed
- Replacements applied

Options:
- **[Enter]** — Continue to next file
- **revert** — Restore original file, delete outputs
- **quit** — Stop processing (keeps current results)

Use `--auto` or `-y` to skip interactive prompts.

**Environment:**
- `ANTHROPIC_API_KEY` — Optional, for future Haiku-enhanced cleanup features

**Git Safety:**
The script checks if files are committed before processing. This prevents accidental data loss — you can always recover from the last commit. Use `--force` to override.

---

### `create-pkm-structure.sh`

Creates the full PKM directory structure. Run once during initial setup.

**Usage:**
```bash
./scripts/create-pkm-structure.sh
```

**What it creates:**
```
pkm/
├── scripts/
├── prompts/
├── docs/
└── projects/{planning,work,home}/
    ├── prompts/
    ├── claude_sync/
    ├── history/
    ├── reference/
    ├── intake/
    └── outputs/
```

---

## Output Files

The intake processor creates three types of output files:

| Subfolder | File Pattern | Contents | Use Case |
|-----------|--------------|----------|----------|
| `summary/` | `Summary - *.md` | Structured summary from export config | Quick reference, `view()` loading |
| `transcript/` | `Transcript - *.md` | Raw conversation (pre-config), cleaned | Primary archive, mining source |
| `full/` | `Full - *.md` | Formatted with `## Message N - Role` headers | Detailed review, debugging |

**Note:** `full/` files are excluded from sync to keep context sizes manageable.

---

## Directory Reference

| Directory | Purpose |
|-----------|---------|
| `prompts/` | Shared prompts (source of truth) |
| `docs/` | System documentation, migration context |
| `projects/*/prompts/` | Project-specific prompts |
| `projects/*/claude_sync/` | Copies of shared prompts + docs (don't edit here) |
| `projects/*/intake/` | Raw conversation exports awaiting processing |
| `projects/*/history/` | Processed conversation archives |
| `projects/*/reference/` | Reference docs, Document Inventory, Tracker |
| `projects/*/outputs/` | Generated artifacts |

---

## Backlog / Future Enhancements

- **Haiku cleanup pass**: Option to have Haiku review automated results and flag areas needing additional cleanup, outputting a second config block for another pass
- **Line-number mode**: Prepend line numbers before Haiku pass to enable line-range based deletions
- **Batch processing**: Process multiple files with single Haiku call for efficiency
