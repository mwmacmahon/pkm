# PKM System (v2.0)

**Platform-independent AI assistant scaffolding.** This repository contains prompts, reference docs, and conversation processing tools that make any AI assistant more useful over time by preserving context.

## Core Philosophy

- **Knowledge accumulates naturally** — Every conversation gets saved, becoming queryable via RAG
- **Reference docs distill what matters most** — Stable insights get refined into searchable documentation
- **Friction kills adoption** — The system flexes to how you actually work
- **Capture fast, mine later** — Get immediate value from conversations; synthesize when ready

## Architecture

PKM v2.0 uses a **tag-based architecture** with flat directories:

- **Tags** determine what syncs where (scope, sensitivity, domain)
- **Profiles** determine redaction (work profile redacts health/personal/names)
- **Bundles** are generated outputs for Claude Projects upload

## Directory Structure

```
pkm/
├── reference/                     # All reference material (tagged, flat)
│   ├── [Category] - [Name].md     # Reference docs by category
│   ├── [Scope] - Document Inventory.md  # Per-scope inventories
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
│   └── Prompt - [Scope].md        # Scope-specific prompts
│
├── config/
│   ├── tags.yaml                  # Tag taxonomy
│   └── profiles/                  # Profile definitions
│       ├── work.yaml              # Redacts health/personal/names/financial
│       ├── general.yaml           # Redacts health/financial
│       └── meta.yaml              # No redaction
│
├── bundles/                       # Generated output (gitignored)
│
├── tools/
│   └── convo-processor/           # Two-step pipeline: canonicalize → variants
│       ├── cli.py                 # CLI: canonicalize, variants, process
│       └── src/                   # Core modules
│
├── scripts/
│   ├── process-intake.py          # Intake processing
│   ├── sync.py                    # Bundle-based sync
│   ├── add-tags.py                # Batch tagging
│   └── validate-tags.py           # Tag validation
│
├── intake/                        # Raw exports awaiting processing
│   └── processed/                 # Originals after processing
│
└── docs/                          # System documentation
```

## Key Components

### convo-processor

The primary value prop — a two-step pipeline for conversation exports:

1. **Canonicalize** — Parse CONFIG block, apply corrections, generate frontmatter
2. **Variants** — Generate transcript/summary variants with optional redaction

```bash
# Full pipeline
python tools/convo-processor/cli.py process input.md -o output/

# With redaction
python tools/convo-processor/cli.py variants canonical.md --redact health,personal,names
```

### Tag System

All documents have frontmatter tags for filtering:

```yaml
tags: [type, scope, sensitivity, domain...]
```

- **type:** reference, transcript, summary, artifact, prompt
- **scope:** work, home, personal, meta
- **sensitivity:** internal (default), sensitive, public
- **mining:** unmined (in knowledge-capture)
- **domain:** pkm-system, work-projects, family, personal

### Workflow

```
Export from Claude Projects
    → intake/
    → /intake (process)
    → reference/transcripts/ + knowledge-capture/
    → /mine or /refdoc (extract insights)
    → /sync (generate bundles)
    → Upload to Claude Projects
```

## Version History

- **v2.0** (2026-01): Tag-based architecture, flat structure, convo-processor
- **v1.x** (2026-01): Per-project directories with claude_sync/
- **v0.x** (2025): Initial Claude Projects integration
