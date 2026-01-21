# PKM System Primer

Condensed reference for Claude Code sessions. Full docs: `docs/PKM System Reference.md`

> This primer is auto-loaded when starting Claude Code via `pkms`. Use `/project:[name]` skills to load project-specific context.

## What This Is

User's personal knowledge management system — AI assistant scaffolding that accumulates knowledge across conversations.

**Core loop:**
1. Conversations in Claude Projects (mobile/desktop)
2. Exports → `intake/` via bookmarklet
3. Skills process: intake → mine → sync back to Projects

## Directory Structure

```
pkm/
├── docs/                      # System docs (this primer, full reference)
├── prompts/                   # Shared prompts (source of truth)
├── scripts/                   # process-intake.py, sync-projects.py
├── .claude/commands/          # Skill definitions
└── projects/
    ├── planning/              # PKM meta-system
    ├── work/                  # Job tasks
    └── home/                  # Home & family
        ├── prompts/           # Project prompt
        ├── reference/         # Doc Inventory, History Tracker, ref docs
        ├── history/           # Processed exports
        │   ├── summary/       # Summary files
        │   ├── knowledge-capture/  # Transcripts and artifacts
        │   ├── raw/           # Full transcripts (claudeignored)
        │   └── mined/         # Fully mined (claudeignored)
        ├── intake/            # Raw exports
        │   └── processed/     # After processing
        └── claude_sync/       # Synced to Claude Projects (gitignored)
```

## Skills

**Content work:**
| Skill | Purpose |
|-------|---------|
| `/project:inventory` | See what needs attention (intake files, unmined history, target ref docs) |
| `/project:mine` | Mine history → ref docs |
| `/project:refdoc` | Build/update a ref doc |
| `/project:convert` | Add config block to any file |

**Quick ops:**
| Skill | Purpose |
|-------|---------|
| `/project:intake` | Process intake → history |
| `/project:sync` | Sync to claude_sync/ |

**Project context** (Claude Projects-style conversation):
| Skill | Purpose |
|-------|---------|
| `/project:planning` | PKM meta-system work |
| `/project:work` | Job tasks, work projects |
| `/project:home` | Home projects, family logistics |

**Workflow:** `Raw content → /convert → /intake → /mine or /refdoc → /sync`

After `/intake`, `/mine`, or `/refdoc` — offer to run `/sync`.

## Sync to Claude Projects

`/project:sync` copies files into flat `claude_sync/` directories (one per project). These get manually uploaded to Claude Projects for mobile/web RAG access. The sync script:
- Copies shared prompts to all projects
- Copies project-specific prompts, reference docs, summaries, and knowledge-capture files
- Gives Planning cross-project visibility

## Key Files Per Project

| File | Purpose |
|------|---------|
| `prompts/Prompt - [Project].md` | Project prompt with conventions |
| `reference/Document Inventory.md` | What docs exist |
| `reference/History Tracker.md` | Mining queue |

## Conventions

- **Never edit `claude_sync/`** — overwritten by sync
- **Shared prompts** in `prompts/`, not project folders
- **Ref docs** use `[Category] - [Name].md` naming
- Check History Tracker before mining

## Token Efficiency

Claude Code is ~5x more efficient than Projects for targeted work. Load only what you need:
- Start minimal (CLAUDE.md auto-loads)
- Use `/cost` to check usage
- Use `/compact` when context gets heavy

## Project Notes

- **Planning**: Meta-system, has cross-project visibility
- **Work**: Contains sanitized docs (company info redacted)
- **Home**: Integrates with Apple Reminders (Groceries + Home lists)
