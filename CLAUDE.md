# CLAUDE.md

Instructions for Claude Code when working in this PKM repository.

> **System primer:** `docs/PKM System Primer.md` — condensed reference (auto-loaded via `pkms`)
> **Full documentation:** `docs/PKM System Reference.md` — detailed workflows, token economics, system design

## Quick Orientation

This is a **Personal Knowledge Management system** — platform-independent AI assistant scaffolding. Knowledge accumulates through conversations (Claude Projects) and gets processed here (Claude Code) into reference docs.

**The core loop:**
1. Conversations happen in Claude Projects (mobile/desktop)
2. Exports come here via bookmarklet → `intake/` folders
3. Skills process intake → mine into reference docs → sync back to Projects

## Directory Structure

```
pkm/
├── docs/                      # PKM System Reference (authoritative docs)
├── prompts/                   # Shared prompts — SOURCE OF TRUTH
├── scripts/
│   ├── process-intake.py      # Intake → history/
│   ├── sync-projects.py       # Content → claude_sync/
│   └── helpers/               # Script modules
├── .claude/
│   └── commands/              # Skill definitions (intake, convert, mine, refdoc, sync)
└── projects/
    ├── planning/              # Meta-system work
    ├── work/                  # Work projects
    └── home/                  # Home & family
        ├── prompts/           # Project-specific prompt
        ├── reference/         # Document Inventory, History Tracker, ref docs
        ├── history/           # Processed exports
        │   ├── summary/       # Summary files (synced)
        │   ├── knowledge-capture/ # Transcript/Artifact files (synced)
        │   ├── raw/           # Raw full transcripts (not synced)
        │   └── mined/         # Fully mined files (not synced)
        ├── intake/            # Raw exports awaiting processing
        │   └── processed/     # Originals after processing
        └── claude_sync/       # Synced to Claude Projects (gitignored)
```

## Skills

**On session start, show user:**

```
PKM Skills:
  Content work:    /inventory, /mine, /refdoc, /convert
  Quick ops:       /intake, /sync
  Project context: /planning, /work, /home

Would you like me to run intake+sync?
```

> **Internal note:** If user says yes to intake+sync, after completing those operations, offer to show inventory.

### Skill Groups

**Content work** — for processing and organizing knowledge:
| Skill | Purpose |
|-------|---------|
| `/project:inventory` | See what needs attention (intake files, unmined history, target ref docs) |
| `/project:mine` | Clear the mining queue — one history item → multiple ref docs |
| `/project:refdoc` | Build up a specific doc — multiple history items → one ref doc |
| `/project:convert` | Add config block to files for intake (voice memos, notes, legacy exports) |

**Quick ops** — routine maintenance:
| Skill | Purpose |
|-------|---------|
| `/project:intake` | Process intake files into history/ |
| `/project:sync` | Sync to claude_sync/ for Claude Projects upload |

**Project context** — load a project for Claude Projects-style conversation:
| Skill | Purpose |
|-------|---------|
| `/project:planning` | PKM meta-system work, prompt design |
| `/project:work` | Job tasks, work projects |
| `/project:home` | Home projects, family logistics |

### Post-Skill Behavior

After completing `/intake`, `/mine`, or `/refdoc`, offer to run `/sync`.

### Workflow

```
Raw content → /convert → /intake → /mine or /refdoc → /sync
```

### Sync Options

```bash
/project:sync                     # Default: all summaries
/project:sync --summaries unmined # Only unmined (smaller context)
/project:sync --summaries none    # No summaries
```

## Key Files

| File | Purpose |
|------|---------|
| `docs/PKM System Reference.md` | Full system documentation |
| `prompts/Prompt - Export.md` | How Claude Projects creates export packages |
| `projects/*/reference/Document Inventory.md` | What exists in each project |
| `projects/*/reference/History Tracker.md` | Mining queue for each project |

## Conventions

- **Never edit `claude_sync/`** — Gets overwritten by sync
- **Shared prompts** live in `prompts/`, not project folders
- **Reference docs** use `[Category] - [Name].md` naming
- Check History Tracker before mining to see what's queued

## Project Notes

- **Work**: Contains sanitized docs (company info redacted)
- **Home**: Integrates with Apple Reminders (Groceries + Home lists)
- **Planning**: Meta-system work, has cross-project visibility
