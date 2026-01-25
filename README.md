# PKM System (v4)

**Platform-independent AI assistant scaffolding.** This repository contains prompts, reference docs, and conversation exports that make any AI assistant (currently Claude) more useful over time by preserving context.

## Core Philosophy

- **Knowledge accumulates naturally** — Every conversation gets saved, becoming queryable via RAG
- **Reference docs distill what matters most** — Stable insights get refined into searchable documentation
- **Friction kills adoption** — The system flexes to how you actually work
- **Capture fast, mine later** — Get immediate value from conversations; synthesize when ready

## Directory Structure

```
pkm/
├── scripts/           # Automation scripts (sync-prompts.py, etc.)
├── prompts/           # Shared prompts (source of truth)
├── projects/
│   ├── planning/      # Meta-system: prompts, system design, PKM docs
│   ├── work/          # Active work: projects, decisions, daily flow
│   ├── home/          # Home projects, family logistics
│   └── personal/      # Self-reflection, sensitive topics
```

Each project contains:
- `prompts/` — Project-specific prompts (e.g., Project Prompt)
- `claude_sync/` — Copies of shared prompts synced via script
- `history/` — Processed conversation exports
- `reference/` — Reference docs, document inventory, tracker
- `intake/` — Raw conversation exports awaiting processing
- `outputs/` — Generated artifacts, work products

## Key Scripts

### `scripts/sync-prompts.py`
Syncs shared prompts from `pkm/prompts/` to each project's `claude_sync/` directory.

```bash
# See what would happen
python scripts/sync-prompts.py --dry-run --verbose

# Actually sync
python scripts/sync-prompts.py
```

### `scripts/create-pkm-structure.sh`
Creates the full directory structure (run once during setup).

## Workflow Overview

1. **Daily conversations** in Claude Projects (Work, Home, Personal, Planning)
2. **Export conversations** with "done" command → saved to project's intake folder
3. **Sync to repository** → intake gets processed into history/
4. **Mine for insights** → extract valuable content into reference docs
5. **Track progress** → History Tracker queues items for mining

## Projects

| Project | Purpose | Reminders List |
|---------|---------|----------------|
| Planning | Meta-system: prompts, system design | Planning |
| Work | Active work: projects, decisions | Work |
| Home | Home projects, family logistics | Home + Groceries |
| Personal | Self-reflection, sensitive topics | Personal |

## Version History

- **v4** (2026-01): Local-first Git repository, automated sync
- **v3** (2026-01): Unified export system, History Tracker
- **v2** (2025): Claude Projects integration
- **v1** (2025): 4-layer pyramid (deprecated)
