---
version: 2.0.0
updated: 2026-01-25
type: reference
tags: [meta, reference, pkm-system]
---
# PKM System Reference

> **PKM v2.0** — Tag-based architecture with canonical file model
> **Quickstart:** `docs/PKM Quickstart.md` — workflows and how to start them
> **Quick reference:** `docs/PKM System Primer.md` — condensed version auto-loaded via `pkms`
> **Module docs:** `docs/Convo Processor - Design Doc.md`, `docs/Ref Miner - Design Doc.md`

---

## Table of Contents

1. [Philosophy & Vision](#philosophy--vision)
2. [Two Environments Model](#two-environments-model)
3. [Terminology](#terminology)
4. [Directory Structure](#directory-structure)
5. [Architecture Deep Dive](#architecture-deep-dive)
6. [Scope System](#scope-system)
7. [Tag System](#tag-system)
8. [Profile & Bundle System](#profile--bundle-system)
9. [Conversation Export System](#conversation-export-system)
10. [Intake Processing](#intake-processing)
11. [Mining Workflow](#mining-workflow)
12. [Reference Doc System](#reference-doc-system)
13. [Claude Code Skills](#claude-code-skills)
14. [Apple Reminders Integration](#apple-reminders-integration)
15. [Token Economics](#token-economics)
16. [Voice Mode](#voice-mode)
17. [Privacy & Sensitive Content](#privacy--sensitive-content)
18. [Decision Log](#decision-log)
19. [Quick Reference](#quick-reference)
20. [Version History](#version-history)

---

## Philosophy & Vision

### Why This System Exists

**Platform-independent AI assistant scaffolding.** The PKM system makes any AI more useful over time by preserving context. We build up a base of knowledge and prompts that can be transported to any platform — local hosting, different AI providers, different interfaces.

**Secure, local-focused knowledge capture.** Git version controls the growing database of conversations, prompts, and reference documentation. Even if we lose an AI provider, we keep all the knowledge gains.

**Knowledge accumulates naturally.** Every conversation gets saved as summary + transcript, becoming queryable context for future sessions. Over time, you build a searchable history of your thinking — decisions made, problems solved, context established.

**Reference docs distill what matters most.** When insights are stable and worth preserving, they go into reference docs. The `knowledge-capture/` directory queues transcripts worth mining. Mining is a refinement step, not a blocker.

**Multi-platform, context-appropriate tooling.** Different tools serve different purposes:
- Claude Projects for mobile, voice, and RAG-powered questions
- Claude Code for desktop deep work with direct file access
- The system flexes to how you actually work

**Friction kills adoption.** If a workflow requires significant activation energy, it won't happen. Manual steps are acceptable when they're lower friction than automation.

### Core Principles

1. **Tags over directories** — Semantic organization via frontmatter tags, not filesystem hierarchy
2. **Git repo as source of truth** — All content lives there; bundles are derived views
3. **Separable components** — Tools can be used standalone or orchestrated together
4. **Local-first** — Privacy, data sovereignty, no subscription dependencies
5. **Desktop-first processing** — Mobile for capture and reference, desktop for heavy lifting

---

## Two Environments Model

The PKM system spans two complementary environments:

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           PKM SYSTEM                                     │
│                                                                          │
│  ┌────────────────────────────┐      ┌────────────────────────────┐    │
│  │    CHAT ENVIRONMENT        │      │   PROCESSING ENVIRONMENT   │    │
│  │                            │      │                            │    │
│  │  Where you TALK to AI      │      │  Where you PROCESS content │    │
│  │                            │      │                            │    │
│  │  • Claude Projects (web)   │      │  • Claude Code (terminal)  │    │
│  │  • Mobile & desktop        │      │  • IDE (VSCode, Cursor)    │    │
│  │  • Voice & text            │      │  • Python scripts          │    │
│  │  • RAG-powered retrieval   │      │  • Git version control     │    │
│  │                            │      │                            │    │
│  │  Outputs:                  │      │  Operations:               │    │
│  │  • Export packages         │      │  • Intake processing       │    │
│  │  • Decisions & context     │      │  • Mining → ref docs       │    │
│  │  • Voice transcripts       │      │  • Sync to chat env        │    │
│  └──────────────┬─────────────┘      └──────────────┬─────────────┘    │
│                 │                                    │                  │
│                 │         ┌──────────────┐          │                  │
│                 └────────►│   GIT REPO   │◄─────────┘                  │
│                           │              │                              │
│                           │ Source of    │                              │
│                           │ Truth        │                              │
│                           └──────────────┘                              │
└─────────────────────────────────────────────────────────────────────────┘
```

**Key insight:** The git repo is the source of truth. Both environments read from and write to it.

### Environment Comparison

| Environment | Strengths | Weaknesses |
|-------------|-----------|------------|
| **Chat** | Mobile, voice, RAG, natural conversation | No file access, token-heavy, manual export |
| **Processing** | Direct file access, scripts, token-efficient | Desktop-only, no voice, steeper learning curve |

### Decision Matrix

| Situation | Tool | Reasoning |
|-----------|------|-----------|
| Mobile/iPad, any task | Claude Projects | Only option for Claude on mobile |
| Mobile voice capture | Claude Projects | Voice + RAG access |
| Quick "what did we decide" question | Claude Projects | If cache warm, RAG helps |
| Mining transcripts into ref docs | Claude Code | Direct file editing, token efficient |
| Updating prompts or system docs | Claude Code | Direct file editing |
| Multi-file refactoring | Claude Code | File system access essential |
| Pure capture (cleaning dictation) | Plain claude.ai (no project) | 2K tokens vs 80K — 40x more efficient |

---

## Terminology

### Scope and Profile

| Term | Usage | Example |
|------|-------|---------|
| **Scope** | Organizational tag on documents | work, home, personal, meta |
| **Profile** | Sync configuration with redaction rules | work profile redacts health/personal/names |

- **Scope** is a tag on documents (frontmatter `tags: [work]`)
- **Profile** is a config file (`config/profiles/work.yaml`) that defines how content syncs

In practice, these are generally 1:1 - a document tagged and scoped in its filenames to "Work" probably shows up in the "Work" profile and its equivalent output directory.

### Key Terms

| Term | Definition |
|------|------------|
| **Canonical file** | The single source-of-truth file with full frontmatter and clean content |
| **Variant** | A derived output (transcript.md, transcript-lite.md, summary.md) |
| **Bundle** | The output directory for a profile, ready for upload |
| **Mining** | Extracting insights from transcripts into reference docs |
| **Intake** | The process of converting raw exports into canonical files |
| **Redaction** | Replacing sensitive terms/sections with `[REDACTED]` |

---

## Directory Structure

```
pkm/
├── reference/                     # All reference material (tagged, flat)
│   ├── [Category] - [Name].md     # Maintained docs (Core, Technical, etc.)
│   ├── [Scope] - Document Inventory.md    # Per-scope inventories
│   ├── artifacts/                 # Standalone artifacts
│   └── transcripts/               # Canonical transcript files
│       └── YYYY-MM/
│           └── transcript-canonical-YYYY-MM-DD-topic.md
│
├── knowledge-capture/             # Mining queue (delete when mined)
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
│   └── profiles/                  # Profile definitions
│       ├── default.yaml           # Base settings (inherited)
│       ├── work.yaml              # Work profile
│       ├── general.yaml           # General profile
│       └── meta.yaml              # Meta profile
│
├── bundles/                       # Generated output (gitignored)
│   └── {profile-name}/
│
├── tools/
│   ├── convo-processor/           # Conversation processing tool
│   │   ├── cli.py                 # CLI entry point
│   │   ├── src/                   # Core modules
│   │   └── tests/                 # Tests and fixtures
│   └── ref-miner/                 # Reference mining tool (future)
│
├── scripts/
│   ├── process-intake.py          # Intake processing
│   ├── sync.py                    # Bundle generation
│   ├── add-tags.py                # Batch tagging
│   └── validate-tags.py           # Tag validation
│
├── intake/                        # Raw exports awaiting processing
│   └── processed/                 # Originals after processing
│
├── docs/                          # System documentation
│   ├── PKM System Reference.md    # This file
│   ├── PKM System Primer.md       # Condensed reference
│   ├── Convo Processor - Design Doc.md
│   ├── Convo Processor - Todo.md
│   ├── Ref Miner - Design Doc.md
│   └── Ref Miner - Todo.md
│
└── .claude/commands/              # Skill definitions
```

### Key Principles

- **Flat reference/** — All maintained docs at root level, organized by filename prefix
- **Canonical files for transcripts** — Single source file per conversation; variants generated at sync
- **knowledge-capture/ is delete-when-done** — Simpler than status tracking
- **Global intake/** — Single intake location
- **Tags over directories** — Directories for browsing, tags for filtering/querying
- **Bundles are derived** — Variants generated from canonical files based on profile config

---

## Architecture Deep Dive

### The Canonical File Model

The fundamental architecture: **AI runs once, variants derived deterministically**.

```
OLD MODEL (v1.x)                    NEW MODEL (v2.0)
─────────                           ─────────────

raw input                           raw input
    │                                   │
    ▼                                   ▼
┌─────────┐                        ┌─────────────────┐
│ AI + Py │                        │ AI + Py (once)  │  ← Step 1: Canonicalize
└────┬────┘                        └────────┬────────┘
     │                                      │
     ├──► transcript.md                     ▼
     ├──► transcript-lite.md           ┌─────────────────────┐
     └──► summary.md                   │  CANONICAL FILE     │
                                       │  (rich frontmatter  │
     (AI involved in each)             │   + clean content)  │
                                       └──────────┬──────────┘
                                                  │
                                          ┌───────┴───────┐  ← Step 2: Generate Variants
                                          │ Pure Python   │     (deterministic)
                                          └───────┬───────┘
                                    ┌─────────────┼─────────────┐
                                    ▼             ▼             ▼
                              transcript    lite version    summary
                                    │
                                    ▼
                              ┌───────────┐  ← Step 3: Sync Filter
                              │ Profile   │     (apply redaction)
                              │ filtering │
                              └─────┬─────┘
                                    ▼
                              bundles/work/
```

**Key insight:** AI runs once at canonicalization. All instructions encoded in frontmatter. Variant generation is pure Python.

### Three-Step Processing Pipeline

| Step | Name | AI? | What It Does |
|------|------|-----|--------------|
| **1** | Canonicalize | Yes | Raw → canonical file with rich frontmatter |
| **2** | Generate Variants | No | Canonical → transcript, lite, summary (deterministic) |
| **3** | Sync Filter | No | Apply profile-based sensitivity redaction |

- **Step 1** happens at intake (convo-processor)
- **Step 2** happens at intake or sync time (convo-processor)
- **Step 3** happens at sync time (scripts/sync.py invoking convo-processor)

### Module Boundaries

```
┌─────────────────────────────────────────────────────────────────────────┐
│                                                                         │
│        ┌─────────────────────┐        ┌─────────────────────┐          │
│        │   convo-processor   │        │      pkm-core       │          │
│        │   (Public, standalone)       │   (Private, PKM-specific)      │
│        │                     │        │                     │          │
│        │   Step 1: Canonicalize       │   Step 3: Sync filter         │
│        │   Step 2: Generate variants  │   Profile management │          │
│        │                     │        │   ref-miner          │          │
│        │   Includes:         │        │   Claude skills      │          │
│        │   • Sensitivity     │        │                     │          │
│        │     redaction       │        │                     │          │
│        │   • Code block      │        │                     │          │
│        │     processing      │        │                     │          │
│        │                     │        │                     │          │
│        └─────────────────────┘        └─────────────────────┘          │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

### Sensitivity Architecture

Dual approach for sensitivity handling:

| Type | Granularity | Redaction Method | Example |
|------|-------------|------------------|---------|
| **terms** | Word/phrase | Find-replace with `[REDACTED]` | `"John Smith"` → `[REDACTED]` |
| **sections** | Anchor-based range | Replace with frontmatter text | Therapy discussion → `[Redacted: personal discussion]` |

**Frontmatter schema:**

```yaml
sensitivity:
  terms:
    health: John's therapy, anxiety medication
    personal: divorce proceedings
    names: John Smith, Acme Corp
    financial: $150k salary

  sections:
    - start: "So about my therapy session"
      end: "Anyway, back to the project"
      tags: [health, personal]
      description: "therapy discussion"
      replacement: "[Redacted: personal health discussion]"
```

### Anchor-Based Processing

All section handling uses **anchor-based identification**:
- `start` and `end` are exact text matches (with fuzzy fallback)
- Script finds anchors, processes content between (inclusive)
- More robust than line numbers (survives edits, reflows, whitespace changes)

Used for:
- `sections_remove` — Content removed from all variants
- `sections_lite_remove` — Content removed only from lite version
- `sensitivity.sections` — Content redacted based on profile

---

## Scope System

v2 replaces the old "projects" concept with **scope tags** — organizational categories applied via frontmatter.

### What Is a Scope?

A scope is NOT a directory. It's a tag that determines:
- **Filtering** — Which bundle(s) content syncs to (via profile configuration)
- **Prompts** — Scope-specific prompts for Claude Projects
- **Inventories** — What reference docs exist for this scope

### Default Scopes

| Scope | Purpose | Example Content |
|-------|---------|-----------------|
| **work** | Professional tasks, work projects | Meeting notes, technical docs |
| **home** | Home projects, family logistics | Household tasks, family planning |
| **personal** | Private reflection, sensitive topics | Health, finances, relationships |
| **meta** | PKM system work, prompts | This document, skill definitions |
| **shared** | Cross-scope content | General reference material |

### Key Shift from v1.x

| v1.x (Projects) | v2.0 (Scopes) |
|-----------------|---------------|
| `projects/work/reference/` | `reference/` + `work` tag |
| `projects/work/claude_sync/` | `bundles/work/` |
| Files physically in project dirs | Files in flat dirs, organized by tags |
| Sync based on directory | Sync based on tag filters |

---

## Tag System

All documents have frontmatter tags for filtering and organization.

### Tag Categories

```yaml
# config/tags.yaml

type:           # Document type (required)
  - reference   # Maintained reference docs
  - transcript  # Processed conversations
  - summary     # Conversation summaries
  - artifact    # Extracted code, configs, etc.
  - prompt      # System prompts

scope:          # Organizational scope (required)
  - work        # Professional/work
  - home        # Family, household
  - personal    # Private, health, hobbies
  - meta        # PKM system work
  - shared      # Cross-scope content

sensitivity:    # Access control
  - public      # Can be shared publicly
  - internal    # Default, normal content
  - sensitive   # Exclude from most bundles
  - sanitized   # Has been through sanitization

mining:         # Mining status
  - unmined     # In knowledge-capture queue

domain:         # Topic areas (organic growth)
  - pkm-system
  - work-projects
  - family
  - technical
  # ... etc
```

### Frontmatter Example

```yaml
---
version: 1.0.0
updated: 2026-01-24
type: reference
tags: [reference, work, internal, technical]
---
```

### Tag Principles

- **Required tags:** `type` and `scope` on every document
- **Sensitivity defaults to `internal`** if not specified
- **Domain tags grow organically** — add as needed
- **Tags determine bundle inclusion** — see Profile & Bundle System

---

## Profile & Bundle System

Profiles define how content is filtered and processed for different destinations. Each profile produces a bundle for upload to Claude Projects.

### How It Works

1. `scripts/sync.py` loads profiles from `config/profiles/`
2. For each profile:
   - Scans `reference/` and `prompts/` for matching content
   - Applies tag-based include/exclude filters
   - Invokes `convo-processor variants` with profile-derived `--redact` flags
   - Copies filtered content to `bundles/{profile-name}/`
3. Prefers lite versions when available and configured

### Profile Configuration

```yaml
# config/profiles/work.yaml

name: work
description: "Work content for Claude Projects"

include_tags: [work, shared]
exclude_tags: [sensitive, personal]

redaction:
  categories:
    - health
    - personal
    - names
    - financial

output:
  directory: bundles/work/
  prefer_lite: true
```

### Profile Redaction

Each profile defines which sensitivity categories to redact:

| Profile | Redacts | Use Case |
|---------|---------|----------|
| work | health, personal, names, financial | Work Claude Project |
| general | health, financial | Home/personal Project |
| meta | (none) | PKM system docs |

### Running Sync

```bash
# Generate all bundles
python scripts/sync.py

# Generate specific bundle
python scripts/sync.py --bundle work

# Preview without writing
python scripts/sync.py --dry-run --verbose
```

### Upload Workflow

1. Run `/project:sync` or `python scripts/sync.py`
2. Navigate to `bundles/{profile}/`
3. Manually upload to corresponding Claude Project
4. (Automation deferred — manual is lower friction for now)

---

## Conversation Export System

The export system uses a **"save everything, process later"** philosophy.

### Workflow Overview

```
1. CAPTURE
   - Conversation in Claude Projects (mobile/desktop)
   - Voice memos, text, or hybrid

2. EXPORT (in conversation)
   - Say "done" (or "done, defaults" or "done, {options}")
   - Claude produces: config block + summary + brief description
   - Works on any device

3. EXTRACTION (desktop)
   - Run bookmarklet to extract conversation
   - Save to intake/

4. PROCESS
   - Run /intake or process-intake.py
   - Creates canonical file in reference/transcripts/
   - Copies to knowledge-capture/ for mining queue
   - Variants generated at sync time into bundles/

5. MINE (later)
   - /mine extracts insights into reference docs
   - Delete from knowledge-capture/ when complete
```

### Export Package Format (v2)

When you say "done", Claude produces:

```yaml
=== EXPORT CONFIG ===
```yaml
title: "Descriptive Title"
slug: 2026-01-24-topic-slug
date: 2026-01-24
source: claude-projects
tags: [work, internal]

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

### Why Anchor-Based Removal?

The script does deterministic find-and-replace based on exact text strings. This is more reliable than having Claude summarize or re-output. Claude provides searchable quotes; the script operates on those locations.

### Non-Conversation Content

For voice memos, meeting notes, or other documents:
1. Place in `intake/`
2. Run `/project:convert` to add config block
3. Run `/project:intake` to process

---

## Intake Processing

Intake uses `convo-processor` for the two-step pipeline: canonicalize → variants.

### What Intake Does

1. Discovers files in `intake/`
2. Detects format (v1 or v2 config block)
3. **Canonicalize** — Parses config, applies transcription corrections, generates canonical file
4. Writes canonical file to `reference/transcripts/YYYY-MM/transcript-canonical-YYYY-MM-DD-topic.md`
5. Copies to `knowledge-capture/` for mining queue
6. Moves original to `intake/processed/`

**Note:** Variants (transcript.md, transcript-lite.md, summary.md) are NOT written at intake. They are generated at sync time into `bundles/` with profile-based redaction applied.

### Running Intake

```bash
# Via skill
/project:intake

# Via convo-processor directly (canonicalize only at intake)
python tools/convo-processor/cli.py canonicalize intake/file.md -o reference/transcripts/2026-01/

# Variants are generated at sync time, not at intake
# See /project:sync for variant generation with redaction
```

### The Interactive /convert Flow

For files without config blocks:

```
This file doesn't have an EXPORT CONFIG block yet.

Intake Status:
- 1 file found: intake/voice-memo.txt
- Missing EXPORT CONFIG block

Options:
1. Run /project:convert on this file to add the config block, then process it
2. Skip it for now

Would you like me to run /project:convert to prepare this file for intake?
```

### Sensitivity Handling

Sensitivity is handled in two places:

1. **At intake (canonicalize)** — Sensitivity terms/sections are parsed into frontmatter
2. **At sync (variants)** — `--redact` flag applies profile-based redaction

```bash
# At sync time, work profile applies full redaction:
python tools/convo-processor/cli.py variants canonical.md -o output/ --redact health,personal,names,financial

# General profile redacts less:
python tools/convo-processor/cli.py variants canonical.md -o output/ --redact health,financial
```

Sensitive terms become `[REDACTED]`. Sensitive sections use replacement text from config.

---

## Mining Workflow

Mining extracts insights from transcripts into reference docs. v2 uses "delete when done" model.

### How It Works

1. **Transcripts get queued** — Intake copies to `knowledge-capture/YYYY-MM/`
2. **Queue shows unmined items** — Scan `knowledge-capture/` to see what needs attention
3. **Mining in dedicated sessions** — Browse queue, pick items, extract into ref docs
4. **Delete when mined** — Remove from `knowledge-capture/` (canonical stays in `reference/transcripts/`)

### Two Entry Points

**Transcript-focused:** `/project:mine`
- Start with a transcript from the queue
- Extract insights into multiple reference docs
- Good for processing the mining queue

**Doc-focused:** `/project:refdoc`
- Start with a reference doc to update
- Pull in content from multiple transcripts
- Good for building up a specific doc

### Standard 4-Phase Workflow

1. **Selection** — Present options as table + details. User picks by number.
2. **Proposal** — Show proposed changes. **Wait for approval.**
3. **Drafting** — Show proposed edits. Flag conflicts. **Wait for approval.**
4. **Execution** — Only after approval: make edits, update trackers.

---

## Reference Doc System

### Where They Live

- **Source of truth:** `reference/` in git repo
- **Synced to:** `bundles/` for Claude Projects upload
- **Naming:** `[Category] - [Name].md` (e.g., `Technical - AWS.md`)

### Document Categories

Common patterns (define per scope):
- **Core:** Stable background (role, family, profile)
- **Technical:** Domain-specific reference
- **Project:** Time-bounded initiatives
- **Prompts:** Task-specific instructions

### How They Get Updated

**In Claude Code (preferred):**
1. Say "update [Doc X] with this" or "create a new doc for [Topic]"
2. Claude reads current version, proposes changes
3. Claude edits files directly
4. Run sync to update bundles

**In Claude Projects:**
1. Same initiation, but Claude outputs as code block
2. Copy to local file, run sync
3. More friction, but works on mobile

### Conflict Handling

You are the reconciliation point. If multiple conversations touch the same doc, merge manually. Git helps see diffs.

---

## Claude Code Skills

Skills are slash commands for PKM operations. They follow consistent patterns with approval gates.

### Available Skills

| Skill | Purpose |
|-------|---------|
| `/project:inventory` | Show what needs attention |
| `/project:intake` | Process intake files |
| `/project:convert` | Convert any file for intake |
| `/project:mine` | Mine transcripts into ref docs |
| `/project:refdoc` | Create or update a reference doc |
| `/project:sync` | Generate bundles for Claude Projects |

### Workflow Pattern

After `/intake`, `/mine`, or `/refdoc` — offer to run `/sync`.

After `/sync` — offer to run `/obsidian-sync` (if configured).

### UI Principles

- **Table overview first** — Scannable summary of options
- **Details per item** — Context below the table
- **Numbered entries** — Select by number
- **Clickable vscode links** — `vscode://file/[path]` opens in editor
- **Explicit approval gates** — Never proceed without confirmation

---

## Apple Reminders Integration

Claude has tool access to Apple Reminders for task management.

### Three-Tier System (Home & Work)

| Tier | Purpose | Due Dates |
|------|---------|-----------|
| **Immediate** | This week's deadlines | Yes, this week |
| **Scheduled** | Recurring, future tasks | Yes, future |
| **Backlog** | "Eventually" items | No |

**Key insight:** Keep Immediate short and trustworthy so notifications actually mean something.

### Lists Overview

| Scope | Lists |
|-------|-------|
| Home | Reminders (Immediate), Scheduled, Backlog, Groceries |
| Work | Work (Immediate), Work Scheduled, Work Backlog |
| Meta | Planning (single list) |
| Personal | Personal (single list) |

### Device Availability

Reminders tools only work on phone/iPad. If on laptop and creation fails:
1. Claude outputs full reminder details
2. You copy-paste into Reminders manually
3. Claude offers to create later when on mobile

---

## Token Economics

### The Reality of Project Content

Below ~200K tokens, Projects loads ALL documents into context — no RAG chunking. An 80K project loads 80K tokens before you say hello.

**Cache behavior:**
- First use: Full token cost + 25% cache write premium
- Subsequent uses (within 5 min): 10% of normal cost
- Cache TTL: ~3-5 minutes
- Break-even: After 2 requests within TTL

### Cost Comparison

| Task | Projects (80K loaded) | Claude Code (explicit) |
|------|----------------------|------------------------|
| Mining one transcript | ~95K tokens | ~15K tokens |
| Updating one prompt | ~88K tokens | ~8K tokens |
| Pure voice capture | ~82K tokens | ~2K tokens |

**Verdict:** Claude Code is ~5x more token efficient for targeted work.

### Optimization Strategies

**In Projects:**
- Stay in active conversations to maintain cache
- Upload summaries, not full transcripts
- Start fresh for sporadic queries

**In Claude Code:**
- Start with `pkms` (loads primer only)
- Load specific files on demand
- Use `/cost` to track consumption
- Use `/compact` when context heavy

**Context commands:**

| Command | When to use |
|---------|-------------|
| `/cost` | Check token usage |
| `/compact` | When context heavy |
| `/clear` | Starting fresh topic |

---

## Voice Mode

### Capabilities

- Full tool access — view docs, create reminders, handle complex tasks
- Does NOT require text mode for tool invocation
- Auto-cutoff ~10-20 seconds on pauses
- Continuous speech extends recording

### Minimal Response Strategy

When dumping information, Claude stays out of the way:
- **Primary:** Voice note only (zero audio, ~5 second visual delay)
- **Fallback:** Semicolon (;) if voice notes break
- **Avoid:** Period (.) — causes noticeable breath noise

### When to Use Voice

- Direct conversation with Claude
- Thinking out loud
- Rapid information capture

### When NOT to Use Voice

- Passive meeting capture (Claude might interrupt)
- Reviewing long outputs (use text)
- Creating exports (use text)

---

## Privacy & Sensitive Content

### Tool Privacy Comparison

| Tool | Stored | Training | Notes |
|------|--------|----------|-------|
| Claude Projects | Yes (for RAG) | No (opt-out) | Flagged content retained 2 years |
| Claude Code (API) | No | No | Full transparency via logs |
| Plain claude.ai | Per conversation | No (opt-out) | No project context |

### Sensitivity Tags

| Tag | Meaning | Bundle Behavior |
|-----|---------|-----------------|
| `public` | Can be shared | Include everywhere |
| `internal` | Normal content | Default inclusion |
| `sensitive` | Extra privacy | Exclude from most bundles |
| `sanitized` | Names/details scrubbed | Safe for broader sharing |

### Incognito Mode (Claude Projects)

For topics requiring extra privacy:
- Do NOT contribute to project memory
- Do NOT become searchable
- Conversation disappears after closing

Use Incognito Primers to carry context across sessions.

### Sanitization

For extra-sensitive content going to external AI:
1. Use Sanitization prompt (token-based substitution)
2. Process in incognito or external AI
3. Use Desanitization prompt with key to restore

---

## Decision Log

Key architectural decisions made during v2.0 development:

### Directory & Organization

| Decision | Rationale |
|----------|-----------|
| Flat `reference/` with scope prefixes | Simpler than nested projects, tags handle semantics |
| Profiles replace `claude_sync/` | `bundles/{profile}/` output, profile config drives filtering |
| `knowledge-capture/` is delete-when-done | Simpler than status tracking |
| Global `intake/` not per-project | Matches flat structure, simpler scripts |
| Tags for filtering, dirs for browsing | Both have value, use appropriately |

### Architecture

| Decision | Rationale |
|----------|-----------|
| **Canonical file model** | AI runs once; all instructions in frontmatter; variants derived deterministically |
| **Three-step pipeline** | Step 1-2 in convo-processor; Step 3 in pkm-core |
| **"Profile"** replaces context/project/bundle | Clear separation from AI "context", like browser profiles |
| **Sensitivity: terms + sections** | Dual approach: term-level find-replace + anchor-based section exclusion |
| **Anchors for all section handling** | More robust than line numbers (survives edits, reflows) |
| **No Python sanitization library** | AI detection + deterministic redaction; existing prompts for manual workflow |
| **Bracket redaction** | `[REDACTED]` or replacement text; token substitution is backlog |
| **Summary/continuation in backmatter** | Frontmatter for metadata; backmatter for derived content |
| **Profile addenda inline in YAML** | Single file per profile, not separate addendum files |

### Tool Boundaries

| Decision | Rationale |
|----------|-----------|
| convo-processor is public/standalone | Can be used without PKM; pkm-core wraps it |
| Defer ref-miner extraction | Get system working first, refactor later |
| Profile filtering in pkm-core | Per-profile sensitivity rules are PKM-specific |

---

## Quick Reference

| Task | Command |
|------|---------|
| Start Claude Code | `pkms` |
| Process intake | `/project:intake` |
| Convert file for intake | `/project:convert` |
| Mine transcripts | `/project:mine` |
| Update ref doc | `/project:refdoc` |
| Generate bundles | `/project:sync` |
| Check what needs work | `/project:inventory` |
| Check token usage | `/cost` |
| Export conversation | Say "done" → bookmarklet → intake/ |

### Key Files

| File | Purpose |
|------|---------|
| `docs/PKM System Primer.md` | Condensed reference |
| `docs/Convo Processor - Design Doc.md` | Processing tool design |
| `docs/Ref Miner - Design Doc.md` | Mining tool design |
| `config/profiles/*.yaml` | Profile definitions |
| `config/tags.yaml` | Tag taxonomy |
| `prompts/Prompt - Export.md` | Export prompt |
| `knowledge-capture/` | Mining queue |

### Workflow Summary

```
Raw content → /convert → /intake → /mine or /refdoc → /sync
```

---

## Version History

### PKM v2.0 (January 2026)

Major architectural overhaul:
- **Tag-based organization** — Replaced project directories with flat `reference/` + tags
- **Canonical file model** — AI runs once; variants derived deterministically
- **Three-step pipeline** — Canonicalize → Variants → Sync with profile-based redaction
- **Profile system** — Replaced `claude_sync/` with `bundles/` driven by profile config
- **convo-processor** — Standalone tool for conversation processing (133 tests)
- **Mining queue** — `knowledge-capture/` with delete-when-done model

### PKM v1.x (2025)

Original implementation:
- Project-based directory silos (`projects/work/`, `projects/home/`, etc.)
- Manual processing workflows
- Basic sync scripts
- Incremental improvements through v1.5

### Version Scheme Change

The PKM system previously used simple version numbers (v4, v5, v6...). Starting with the tag-based architecture, we adopted semantic versioning (vX.Y.Z).

| Old Label | New Label | Architecture |
|-----------|-----------|--------------|
| v6 | v2.0.0 | Tag-based, canonical file model |
| v5 | v1.5.x | Project-based with improvements |
| v4 and earlier | v1.0-1.4 | Initial implementations |

Documents in `docs/planning/archive/` and `docs/planning/legacy/` use the old labeling scheme.
