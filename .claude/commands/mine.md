# /project:mine - Mine a history item into reference docs

Extract knowledge from the mining queue into reference documents.

**Source of truth:** `prompts/Prompt - Reference Doc Create Update.md` — read for the 4-phase workflow, UI formatting patterns, update principles, and conflict handling.

## v6 Structure

Mining queue location: `knowledge-capture/YYYY-MM/`
Target reference docs: `reference/` (flat, tagged)

## Workflow Overview

Follow the standard 4-phase workflow from the prompt:
1. **Selection** — pick item from mining queue
2. **Proposal** — identify extractions and targets, get approval
3. **Drafting** — show proposed edits, get approval
4. **Execution** — make edits, delete source file when fully mined

**Use the table + details UI format specified in the prompt.** In Claude Code, include clickable vscode links.

## Phase 1: Selection (Claude Code specifics)

List unmined items from `knowledge-capture/` with vscode links:

```
**Mining queue (knowledge-capture/):**

| # | Date       | Topic                    |
|---|------------|--------------------------|
| 1 | 2026-01-16 | cursor-privacy-deep-dive |
| 2 | 2026-01-15 | chat-export-testing      |

**1. cursor-privacy-deep-dive**
[Brief description from reading file]
file: vscode://file/[full-path-to-knowledge-capture/2026-01/2026-01-16-cursor-privacy-deep-dive.md]

**2. chat-export-testing**
[Brief description from reading file]
file: vscode://file/[full-path-to-knowledge-capture/2026-01/2026-01-15-chat-export-testing.md]

Enter a number, or specify a different file path to mine.
```

## Phase 2: Proposal (Claude Code specifics)

Include vscode links for target docs:

```
**Proposed extractions from [source file]:**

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
1. Make edits to reference docs (update `updated` timestamp in frontmatter)
2. Update Document Inventory if new docs created
3. **Delete source file** from `knowledge-capture/` when fully mined

**v6 pattern:** Mining queue uses "delete when done" model. No separate tracker or mined folder.

## Usage

```
/project:mine
/project:mine knowledge-capture/2026-01/2026-01-15-topic.md
```

## After Completion

After mining completes, offer to run `/project:sync` to update bundles.
