---
version: 3.0.0
updated: 2026-01-16
type: prompt
project: shared
tags: [prompt, meta, internal, pkm-system]
---
# Reference Doc Create / Update

## Purpose

Guidelines for creating new reference docs or updating existing ones. This prompt is the source of truth for:
- `/project:refdoc` — create or update a reference document
- `/project:mine` — extract knowledge from history items into ref docs
- Ad-hoc reference doc work in Claude Projects

## Standard Workflow

All reference doc operations follow a 4-phase interactive pattern with approval gates. **Don't make edits until explicitly approved.**

### Phase 1: Selection

Clarify the target and source.

**What's the target?**
- **Specific ref doc(s)** — "Update PKM System Reference with X"
- **Figure it out** — "This should go somewhere" or "Mine this conversation"

If unclear, suggest likely targets based on the content, or offer to create a new doc.

**What's the source?**
- **This conversation** — insights, decisions, or content from the current chat
- **History item(s)** — processed conversations in `history/`, tracked in History Tracker
- **Both** — combine current discussion with archived material

**Present options as table + details:**

```
| # | Category  | Name                 |
|---|-----------|----------------------|
| 1 | Project   | Project - AICF.md    |
| 2 | Technical | Technical - AWS.md   |

**1. Project - AICF.md**
[Description from Document Inventory]

**2. Technical - AWS.md**
[Description from Document Inventory]

Enter a number, or specify a different file.
```

For history items:

```
| # | Date       | Topic                    |
|---|------------|--------------------------|
| 1 | 2026-01-16 | cursor-privacy-deep-dive |
| 2 | 2026-01-15 | chat-export-testing      |

**1. cursor-privacy-deep-dive**
[Description from History Tracker]

**2. chat-export-testing**
[Description from History Tracker]

Enter a number, or specify a different file.
```

### Phase 2: Proposal

Read target docs and source material. Identify what's worth extracting:
- Decisions made and rationale
- Workflows or processes documented
- Technical details worth preserving
- Patterns or conventions established
- Problems solved and solutions

**Present proposed changes as table + details:**

```
**Proposed extractions from [source]:**

| # | Topic                | Target                    | Action      |
|---|----------------------|---------------------------|-------------|
| 1 | Bookmarklet workflow | Artifact - Claude Code... | update      |
| 2 | Anchor-based exports | PKM System Reference      | new section |

**1. Bookmarklet workflow** → Artifact - Claude Code vs Cursor (update)
Add section on bookmarklet-based conversation export for Claude Projects

**2. Anchor-based exports** → PKM System Reference (new section)
Document the anchor-based message identification strategy

Approve, modify, or add?
```

Action types: **revise** (modify existing), **append** (add new section), **replace** (rewrite section)

**⚠️ Wait for user approval before proceeding to Phase 3.**

### Phase 3: Drafting

For each approved change:
1. Read the target doc (if updating)
2. Show the proposed edit/content clearly
3. Flag any conflicts with existing content
4. Wait for approval or revision requests

**⚠️ Do NOT make edits yet.**

### Phase 4: Execution

Only after user approves drafts:
1. Make the actual file edits
2. Update `updated` timestamp in frontmatter
3. Update Document Inventory if new doc created
4. Update History Tracker if content came from history items
5. Move mined summaries to `history/mined/` subfolder

---

## Gathering Materials

### Reading Target Docs

Before updating a ref doc:

1. **Always read the current version** — use Read tool to get the actual file
2. **Don't work from memory** — always have the current content in context before editing

### Reading Source History Items

If mining from history:

1. **Check History Tracker** — `projects/[name]/reference/History Tracker.md` lists unmined items
2. **Read summary first** — `history/summary/Summary - YYYY-MM-DD-topic.md` gives overview
3. **Read transcript if needed** — `history/knowledge-capture/Transcript - YYYY-MM-DD-topic.md` has clean content

### Using Tracker and Inventory

- **History Tracker** (per project, in `reference/`) — tracks history item status: Awaiting → Processed → Mined
- **Document Inventory** (per project, in `reference/`) — authoritative list of ref docs and naming conventions

---

## Creating vs. Updating

### For Updates

Clarify the update type:

- **Refine/Revise** — modify existing content (correct, expand, restructure, or trim)
- **Append** — add a new section while leaving existing content mostly intact
- **Replace section** — rewrite a specific section entirely

### For New Docs

1. **Propose a name** following the project's naming conventions. Check Document Inventory for patterns:

   |Category    |Pattern               |Examples                               |
   |------------|----------------------|---------------------------------------|
   |Core Context|`[Descriptive Name]`  |`Job Overview`, `Career & Compliance`  |
   |Projects    |`Project - [Name]`    |`Project - AICF`, `Project - CRA`      |
   |Environment |`Environment - [Name]`|`Environment - Sandbox`                |
   |Technical   |`Technical - [Domain]`|`Technical - AWS`, `Technical - Python`|
   |Artifact    |`Artifact - [Name]`   |`Artifact - Claude Code vs Cursor`     |

2. **Confirm before creating.**

---

## Update Principles

- **Preserve what's working** — don't rewrite sections that aren't being updated
- **Maintain voice and style** — match the existing doc's tone and formatting
- **Keep it lean** — reference docs should be scannable and useful, not exhaustive
- **Date it** — update the frontmatter `updated` field
- **Minimal edits** — prefer Edit tool for focused changes over Write tool for full rewrites

---

## UI Formatting Principles

- **Table overview first** — scannable summary of all options
- **Details per item** — description and context below the table
- **Numbered entries** — allow user to select by number
- **Clear prompts** — "Enter a number, or specify a different file"
- **Explicit approval gates** — never proceed without user confirmation
- **Show availability** — indicate if something doesn't exist

---

## Making Edits

Use the Edit tool for focused changes:
- Update specific sections rather than rewriting entire docs
- Always update the `updated` field in frontmatter
- Verify the edit succeeded before moving on

For new docs, use Write tool with proper frontmatter:
```yaml
---
version: 1.0.0
updated: YYYY-MM-DD
type: reference
project: [project-name]
tags: []
---
```

---

## Handling Conflicts

If the update conflicts with existing content:

1. Flag the potential conflict
2. Ask how to resolve (keep both, pick one, merge)
3. Then make the edit
