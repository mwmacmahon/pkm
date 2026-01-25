# CLAUDE.md

Instructions for Claude Code when working in this PKM repository.

> **System primer:** `docs/PKM System Primer.md` — condensed reference (auto-loaded via `pkms`)
> **Quickstart:** `docs/PKM Quickstart.md` — workflows and how to start them
> **Full documentation:** `docs/PKM System Reference.md` — detailed system design
> **Module docs:** `docs/Convo Processor - Design Doc.md`, `docs/Ref Miner - Design Doc.md`

## Quick Orientation

This is User's **Personal Knowledge Management system** — platform-independent AI assistant scaffolding. Knowledge accumulates through conversations (Claude Projects) and gets processed here (Claude Code) into reference docs.

**The core loop:**
1. Conversations happen in Claude Projects (mobile/desktop)
2. Exports come here via bookmarklet → `intake/` folders
3. Skills process intake → mine into reference docs → sync back to Projects

## Directory Structure

```
pkm/
├── reference/                     # All reference material (tagged, flat)
│   ├── [Category] - [Name].md     # Maintained docs (Core, Project, Technical, etc.)
│   ├── [Scope] - Document Inventory.md    # Per-scope inventories
│   ├── artifacts/                 # Standalone artifacts
│   └── transcripts/               # Canonical transcript files
│       └── YYYY-MM/
│           └── transcript-canonical-YYYY-MM-DD-topic.md
│
├── knowledge-capture/             # Mining queue (unmined transcripts)
│   └── YYYY-MM/
│       └── YYYY-MM-DD-topic.md
│
├── prompts/                       # All prompts — SOURCE OF TRUTH
│   ├── Prompt - Export.md         # Export prompt for Claude Projects
│   ├── Prompt - [Scope].md        # Scope-specific prompts
│   └── ...
│
├── config/
│   ├── tags.yaml                  # Tag taxonomy
│   └── profiles/                  # Profile definitions (work, general, meta)
│       ├── default.yaml           # Base settings
│       ├── work.yaml              # Work profile (redacts health/personal/names/financial)
│       ├── general.yaml           # General profile (redacts health/financial)
│       └── meta.yaml              # Meta profile (no redaction)
│
├── bundles/                       # Generated output (gitignored)
│
├── tools/
│   └── convo-processor/           # Two-step pipeline: canonicalize → variants
│       ├── cli.py                 # CLI: canonicalize, variants, process
│       ├── src/                   # Core modules
│       └── tests/                 # 133 tests, 7 fixtures
│
├── scripts/
│   ├── process-intake.py          # Intake processing
│   ├── sync.py                    # Bundle-based sync
│   ├── add-tags.py                # Batch tagging
│   ├── validate-tags.py           # Tag validation
│   └── helpers/                   # Script modules
│
├── intake/                        # Raw exports awaiting processing
│   └── processed/                 # Originals after processing (claudeignored)
│
├── docs/                          # System documentation
└── .claude/commands/              # Skill definitions
```

## Tag System

All documents have frontmatter tags for filtering:

```yaml
tags: [type, scope, sensitivity, domain...]
```

**Tag categories:**
- **type:** reference, transcript, summary, artifact, prompt, tracker
- **scope:** work, home, personal, meta (PKM system)
- **sensitivity:** internal (default), sensitive, public, sanitized
- **mining:** unmined (in knowledge-capture)
- **domain:** pkm-system, work-projects, family, personal, etc.

## Skills

**On session start, show User:**

```
PKM Skills:
  Content work:    /inventory, /mine, /refdoc, /convert
  Quick ops:       /intake, /sync, /obsidian-sync

Would you like me to run intake+sync?
```

> **Internal note:** If User says yes to intake+sync, after completing those operations, offer to show inventory.

### Skill Groups

**Content work** — for processing and organizing knowledge:
| Skill | Purpose |
|-------|---------|
| `/project:inventory` | See what needs attention (intake files, mining queue, target ref docs) |
| `/project:mine` | Clear the mining queue — one transcript → multiple ref docs |
| `/project:refdoc` | Build up a specific doc — multiple transcripts → one ref doc |
| `/project:convert` | Add config block to files for intake (voice memos, notes, legacy exports) |

**Quick ops** — routine maintenance:
| Skill | Purpose |
|-------|---------|
| `/project:intake` | Process intake files into reference/ |
| `/project:sync` | Generate bundles for Claude Projects upload |

**External projects** — 3-phase workflows (pull → work → push):
| Skill | Purpose |
|-------|---------|

### Post-Skill Behavior

After completing `/intake`, `/mine`, or `/refdoc`, offer to run `/sync`.

After completing `/sync`, offer to run `/obsidian-sync` to propagate changes to mobile.

### Workflow

```
Raw content → /convert → /intake → /mine or /refdoc → /sync
```

## Key Files

| File | Purpose |
|------|---------|
| `docs/PKM System Reference.md` | Full system documentation |
| `docs/Convo Processor - Design Doc.md` | Processing tool architecture |
| `docs/Ref Miner - Design Doc.md` | Mining tool architecture |
| `docs/PKM Core Todo.md` | Ongoing PKM system todo |
| `prompts/Prompt - Export.md` | How Claude Projects creates export packages (v2 format) |
| `reference/[Scope] - Document Inventory.md` | What exists per scope |
| `knowledge-capture/` | Mining queue (delete when done) |
| `config/tags.yaml` | Tag taxonomy definition |
| `config/profiles/*.yaml` | Profile definitions (redaction settings per bundle) |
| `tools/convo-processor/` | Conversation processing tool (canonicalize → variants) |

## Conventions

- **Never edit `bundles/`** — Gets overwritten by sync
- **All prompts** live in `prompts/` (flat)
- **Reference docs** use `[Category] - [Name].md` naming
- **Scope-specific docs** use `[Scope] - [Name].md` (e.g., `Work - Document Inventory.md`)
- **Transcripts** go in `reference/transcripts/YYYY-MM/transcript-canonical-YYYY-MM-DD-topic.md`
- **Variants** generated at sync time into `bundles/`
- Check `knowledge-capture/` to see what needs mining (delete when done)
- Tags determine what syncs where; profiles determine redaction

## Scope Notes

- **Work**: Contains sanitized docs (company info redacted), tagged `work`
- **Home**: Family logistics, tagged `home`
- **Personal**: Sensitive content — tagged `personal` + `sensitive` where appropriate
- **Meta**: PKM system work, tagged `meta`

## Git Policy

**Do not commit without asking.** User wants to review diffs before committing.

- Stage files and show diffs: fine
- Run `git status`, `git log`, `git diff`: fine
- **Commit**: ask first, every time
- Consent is per-conversation, not persistent

## convo-processor

The `tools/convo-processor/` tool handles conversation exports in two steps:

1. **Canonicalize** — Parse CONFIG block, apply transcription corrections, generate frontmatter
2. **Variants** — Generate transcript.md, transcript-lite.md, summary.md with optional redaction

### v2 Config Format

Export prompt generates v2 format (processor auto-converts v1):

```yaml
=== EXPORT CONFIG ===
```yaml
title: "Descriptive Title"
slug: 2026-01-24-topic-slug
date: 2026-01-24
source: claude-projects
tags: [context, internal]

sections_remove:
  - start: "anchor text"
    end: "end anchor"
    description: "why removed"

code_blocks:
  - id: 1
    language: python
    lines: 45
    action: keep | summarize | remove | extract

sensitivity:
  terms:
    health: [term1, term2]
    names: [Person Name]
```
=== END CONFIG ===
```

### CLI Usage

```bash
# Full pipeline
python tools/convo-processor/cli.py process input.md -o output/

# With redaction (for sync)
python tools/convo-processor/cli.py variants canonical.md --redact health,personal,names
```

## Versioning

Documents use semantic versioning in frontmatter:

```yaml
---
version: 1.2.3
updated: 2026-01-24
---
```

- **Major (X.0.0):** Breaking changes, major restructures
- **Minor (x.Y.0):** New features, significant additions
- **Patch (x.y.Z):** Bug fixes, small tweaks

For planning docs, version tracks planning progress. For reference docs, version tracks content maturity.
