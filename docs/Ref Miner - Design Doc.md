---
version: 1.0.0
updated: 2026-01-25
type: design-doc
tags: [meta, ref-miner, architecture]
---
# ref-miner Design Document

> **Location:** `tools/ref-miner/` (future)
> **Current Status:** Prompt-driven via `/project:mine` and `/project:refdoc` skills
> **Future Status:** CLI tooling for discovery automation

## Purpose

ref-miner handles the "mining" phase of the PKM workflow — extracting insights from processed transcripts into maintained reference documents. It operates on the `knowledge-capture/` queue after intake processing.

Unlike convo-processor (which is fully automated), mining benefits from human judgment. The design prioritizes **assisted discovery** over full automation.

---

## Core Concept: Knowledge Extraction

Mining transforms ephemeral conversation content into persistent knowledge:

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         MINING WORKFLOW                                  │
│                                                                         │
│   knowledge-capture/               reference/                           │
│   (mining queue)                   (maintained docs)                    │
│                                                                         │
│   ┌──────────────┐                 ┌──────────────────┐                │
│   │ transcript   │                 │ Technical - AWS  │                │
│   │ 2026-01-24   │ ──extract──►    │ Core - Family    │                │
│   │ topic.md     │   insights      │ Work - Project X │                │
│   └──────────────┘                 └──────────────────┘                │
│         │                                                               │
│         ▼                                                               │
│   [DELETE when fully mined]                                             │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

**Key insight:** The transcript is disposable after mining. The reference doc is permanent.

---

## Architecture: Three Phases

### Phase 1: Discovery

Find what needs mining and where it might go.

**Input:** `knowledge-capture/` directory
**Output:** List of unmined transcripts with metadata

```bash
ref-miner list              # Show mining queue
ref-miner stats             # Queue stats by scope/age
ref-miner suggest <file>    # Suggest target ref docs
```

**Automation value:** High — pure file scanning, no AI needed

### Phase 2: Proposal

Analyze transcript content and propose where insights should go.

**Input:** A specific transcript
**Output:** Proposed extractions with target docs

```
Transcript: 2026-01-24-aws-architecture.md

Proposed extractions:
1. Lambda cold start discussion → Technical - AWS.md (line 45-67)
2. Cost optimization findings → Technical - AWS.md (new section)
3. Team decision on caching → Work - Project X.md (decisions section)

Approve? [y/n/edit]
```

**Automation value:** Medium — AI helps identify, human approves

### Phase 3: Execution

Apply approved extractions to reference docs.

**Input:** Approved proposal
**Output:** Updated reference docs, deleted transcript from queue

**Automation value:** Low — human judgment on phrasing, placement

---

## Current Implementation: Skill-Based

Mining currently works through Claude Code skills with no separate tooling.

### /project:mine (Transcript-focused)

Start from a transcript, extract to multiple docs:

1. **Selection:** Present mining queue as table
2. **Analysis:** Claude reads transcript, identifies extractable insights
3. **Proposal:** Show proposed changes to target docs
4. **Approval:** User confirms each extraction
5. **Execution:** Claude edits files, marks complete
6. **Cleanup:** User deletes from `knowledge-capture/`

### /project:refdoc (Doc-focused)

Start from a reference doc, pull in from multiple transcripts:

1. **Selection:** Choose target reference doc
2. **Discovery:** Scan `knowledge-capture/` for relevant content
3. **Proposal:** Show what could be extracted from which transcripts
4. **Approval:** User picks what to include
5. **Execution:** Claude updates the doc
6. **Cleanup:** Note which transcripts can be deleted

### Why This Works

- Human judgment on what matters
- Context-aware extraction (Claude understands nuance)
- Interactive approval prevents mistakes
- No complex tooling to maintain

---

## Data Flow

```
                    INTAKE                          MINING
                    ──────                          ──────

    raw export                                    transcript
        │                                             │
        ▼                                             ▼
  ┌───────────┐                                 ┌───────────┐
  │ convo-    │                                 │ /mine or  │
  │ processor │                                 │ /refdoc   │
  └─────┬─────┘                                 └─────┬─────┘
        │                                             │
        ├──► reference/captured/                      │
        │    (permanent archive)                      ▼
        │                                     ┌──────────────┐
        └──► knowledge-capture/              │ reference/   │
             (mining queue)                  │ docs updated │
                  │                          └──────────────┘
                  │                                 │
                  └──── delete when mined ◄─────────┘
```

---

## Integration with Skills

### Session Start Banner

```
PKM Skills:
  Content work:    /inventory, /mine, /refdoc, /convert
  Quick ops:       /intake, /sync, /obsidian-sync
  ...

Mining queue: 26 items in knowledge-capture/
```

### /project:inventory Shows Queue

```
## Mining Queue (26 items)

| # | Date | Title | Scope |
|---|------|-------|---------|
| 1 | 2026-01-24 | AWS Architecture Discussion | work |
| 2 | 2026-01-23 | Family Trip Planning | home |
| 3 | 2026-01-22 | PKM Design Session | meta |
...

Would you like to mine some of these?
```

---

## Future Tooling

If/when automation adds value, the tool would live at `tools/ref-miner/`:

```
tools/ref-miner/
├── cli.py                # CLI entry point
├── src/
│   ├── discovery.py      # Scan knowledge-capture/
│   ├── analyzer.py       # Content analysis (future)
│   └── proposer.py       # Suggest extractions (future)
└── tests/
```

### Phase 1 CLI (Planned)

```bash
# List mining queue
ref-miner list
ref-miner list --scope work
ref-miner list --since 2026-01-01

# Show stats
ref-miner stats
# Output:
#   Total: 26 items
#   By scope: work (12), home (8), meta (6)
#   Oldest: 2026-01-15 (10 days)

# Suggest targets for a transcript
ref-miner suggest knowledge-capture/2026-01/2026-01-24-topic.md
# Output:
#   Likely targets:
#   - reference/Technical - AWS.md (80% confidence)
#   - reference/Work - Project X.md (60% confidence)
```

---

## Design Decisions

### Why Not Full Automation?

1. **Quality over speed** — Bad extractions pollute reference docs
2. **Context matters** — Same content may belong in different places
3. **Judgment calls** — What's worth keeping is subjective
4. **Prompt-driven works** — Current flow is low friction

### Why Discovery Automation?

1. **Pure file scanning** — No AI needed
2. **Reduces friction** — Easy to see what's pending
3. **Stats help prioritization** — Know what's getting stale
4. **Low maintenance** — Simple Python, no API calls

### Delete-When-Done Model

The transcript copy in `knowledge-capture/` is disposable:
- Original stays in `reference/captured/` (permanent archive)
- Queue is for tracking mining status
- Deleting = "I got everything useful from this"
- Simpler than status fields or completion markers

---

## Related Documents

| Document | Purpose |
|----------|---------|
| `docs/PKM System Reference.md` | Mining workflow in context |
| `docs/Ref Miner - Todo.md` | Implementation backlog |
| `.claude/commands/project:mine.md` | Mining skill definition |
| `.claude/commands/project:refdoc.md` | Refdoc skill definition |
