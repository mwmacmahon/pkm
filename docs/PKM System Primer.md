---
version: 2.0.0
updated: 2026-01-25
type: reference
tags: [meta, reference, pkm-system]
---
# PKM System Primer

Condensed reference for Claude Code sessions.

> **Quickstart:** `docs/PKM Quickstart.md` — workflows and how to start them
> **Full docs:** `docs/PKM System Reference.md` — detailed system design

This primer is auto-loaded when starting Claude Code via `pkms`.

## Philosophy

Platform-independent AI assistant scaffolding that accumulates knowledge across conversations. Git is the source of truth. Every conversation becomes searchable context for future sessions. AI runs once at intake; variants are derived deterministically. Manual steps are fine when they're lower friction than automation.

## Architecture Overview

```
                RAW INPUT
                    │
                    ▼
        ┌───────────────────────┐
        │  Step 1: Canonicalize │  ← AI + Python (once)
        │  • Parse CONFIG       │
        │  • Fix transcription  │
        │  • Generate frontmatter│
        └───────────┬───────────┘
                    │
                    ▼
            CANONICAL FILE
          (rich frontmatter +
           clean content)
                    │
                    ▼
        ┌───────────────────────┐
        │  Step 2: Variants     │  ← Pure Python (deterministic)
        │  • Section removal    │
        │  • Code block handling│
        │  • Lite generation    │
        └───────────┬───────────┘
                    │
        ┌───────────┼───────────┐
        ▼           ▼           ▼
   transcript    lite       summary
        │
        ▼
        ┌───────────────────────┐
        │  Step 3: Sync Filter  │  ← Profile-based redaction
        └───────────┬───────────┘
                    ▼
            bundles/work/
```

## Terminology

| Term | Meaning |
|------|---------|
| **Scope** | Organizational tag: work, home, personal, meta |
| **Profile** | Sync configuration with redaction rules (config/profiles/*.yaml) |
| **Canonical file** | Source-of-truth file with full frontmatter |
| **Variant** | Derived output: transcript.md, transcript-lite.md, summary.md |
| **Bundle** | Output directory for a profile, ready for upload |
| **Intake** | Converting raw exports into canonical files |
| **Mining** | Extracting insights from transcripts into reference docs |

## Directory Structure

```
pkm/
├── reference/                     # All reference material
│   ├── [Category] - [Name].md     # Maintained docs
│   ├── artifacts/                 # Standalone artifacts
│   └── transcripts/               # Canonical transcript files
│       └── YYYY-MM/
│           └── transcript-canonical-YYYY-MM-DD-topic.md
│
├── knowledge-capture/             # Mining queue (delete when mined)
│   └── YYYY-MM/
│       └── YYYY-MM-DD-topic.md
│
├── prompts/                       # All prompts (source of truth)
│
├── config/
│   ├── tags.yaml                  # Tag taxonomy
│   └── profiles/                  # Profile definitions (work, general, meta)
│
├── bundles/                       # Generated sync output (gitignored)
│
├── tools/
│   └── convo-processor/           # Conversation processing tool
│
├── scripts/
│   ├── process-intake.py          # Intake processing
│   └── sync.py                    # Bundle generation
│
├── intake/                        # Raw exports awaiting processing
│   └── processed/                 # Originals after processing
│
└── .claude/commands/              # Skill definitions
```

## Tag System

All documents have frontmatter tags for filtering:

```yaml
---
tags: [type, scope, sensitivity, domain...]
---
```

**Categories:**
- **type:** reference, transcript, summary, artifact, prompt
- **scope:** work, home, personal, meta
- **sensitivity:** internal (default), sensitive, public
- **mining:** unmined (in knowledge-capture)

## Skills

**Content work:**
| Skill | Purpose |
|-------|---------|
| `/project:inventory` | See what needs attention |
| `/project:mine` | Mine knowledge-capture → ref docs |
| `/project:refdoc` | Build/update a ref doc |
| `/project:convert` | Add config block to any file |

**Quick ops:**
| Skill | Purpose |
|-------|---------|
| `/project:intake` | Process intake → reference/transcripts/ |
| `/project:sync` | Generate bundles for Claude Projects |

**Workflow:** `Raw content → /convert → /intake → /mine or /refdoc → /sync`

After `/intake`, `/mine`, or `/refdoc` — offer to run `/sync`.

## Profile System

`/project:sync` generates bundles based on profile configurations. Each profile defines tag filters and sensitivity redaction rules. Bundles go to `bundles/{profile-name}/` for manual upload to Claude Projects.

**Profiles (defined in `config/profiles/`):**
- **work** — work-tagged content, redacts health/personal/names/financial
- **general** — home/personal content, redacts health/financial
- **meta** — PKM system content, no redaction

## Key Files

| File | Purpose |
|------|---------|
| `docs/PKM System Reference.md` | Full documentation |
| `docs/Convo Processor - Design Doc.md` | Processing tool design |
| `docs/Ref Miner - Design Doc.md` | Mining tool design |
| `prompts/Prompt - Export.md` | Export prompt for Claude Projects |
| `reference/[Scope] - Document Inventory.md` | What exists per scope |
| `knowledge-capture/` | Mining queue (delete when done) |
| `config/profiles/*.yaml` | Profile definitions |

## Conventions

- **Never edit `bundles/`** — regenerated by sync
- **All prompts** in `prompts/` (flat)
- **Ref docs** use `[Category] - [Name].md` naming
- **Transcripts** in `reference/transcripts/YYYY-MM/transcript-canonical-YYYY-MM-DD-topic.md`
- **Variants** generated at sync time into `bundles/`
- Check `knowledge-capture/` to see what needs mining
- Tags determine what syncs where

## Token Efficiency

Claude Code is ~5x more efficient than Projects for targeted work. Load only what you need:
- Start minimal (CLAUDE.md auto-loads)
- Use `/cost` to check usage
- Use `/compact` when context gets heavy

## Scope Notes

- **Meta**: PKM system work, has cross-scope visibility
- **Work**: Contains sanitized docs (company info redacted)
- **Home**: Family logistics
- **Personal**: May contain sensitive content (tagged `sensitive`)
