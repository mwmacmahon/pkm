# /project:mine - Mine a history item into reference docs

Extract knowledge from a processed history item into reference documents.

**Source of truth:** `prompts/Prompt - Reference Doc Create Update.md` — read for the 4-phase workflow, UI formatting patterns, update principles, and conflict handling.

## Workflow Overview

Follow the standard 4-phase workflow from the prompt:
1. **Selection** — pick history item to mine
2. **Proposal** — identify extractions and targets, get approval
3. **Drafting** — show proposed edits, get approval
4. **Execution** — make edits, update tracker, move files

**Use the table + details UI format specified in the prompt.** In Claude Code, include clickable vscode links.

## Phase 1: Selection (Claude Code specifics)

List unmined items from History Tracker with vscode links:

```
**Unmined history items in [project]:**

| # | Date       | Topic                    |
|---|------------|--------------------------|
| 1 | 2026-01-16 | cursor-privacy-deep-dive |
| 2 | 2026-01-15 | chat-export-testing      |

**1. cursor-privacy-deep-dive**
[Description from History Tracker]
knowledge-capture: vscode://file/[full-path]
summary: vscode://file/[full-path] (or "not available")

**2. chat-export-testing**
[Description from History Tracker]
knowledge-capture: vscode://file/[full-path]
summary: vscode://file/[full-path]

Enter a number, or specify a different file path to mine.
```

## Phase 2: Proposal (Claude Code specifics)

Include vscode links for target docs:

```
**Proposed extractions from [history item]:**

| # | Topic                | Target                           | Action      |
|---|----------------------|----------------------------------|-------------|
| 1 | Bookmarklet workflow | Artifact - Claude Code vs Cursor | update      |
| 2 | Anchor-based exports | PKM System Reference             | new section |

**1. Bookmarklet workflow** → Artifact - Claude Code vs Cursor (update)
Add section on bookmarklet-based conversation export
open: vscode://file/[full-path]

**2. Anchor-based exports** → PKM System Reference (new section)
Document the anchor-based message identification strategy
open: vscode://file/[full-path] or (new doc)

Approve, modify, or add?
```

## Phase 4: Execution (mine-specific)

After approval:
1. Make edits to reference docs (update `updated` timestamp)
2. Move summary files to `history/mined/` subfolder
3. Update History Tracker (move to "Mined", fill "Mined Into")
4. Update Document Inventory if new docs created

## Usage

```
/project:mine
/project:mine projects/planning/history/knowledge-capture/Transcript - 2026-01-15-topic.md
```

## After Completion

After mining completes, offer to run `/sync` to update claude_sync/ directories.
