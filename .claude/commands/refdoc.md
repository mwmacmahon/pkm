# /project:refdoc - Create or update a reference document

Create a new reference document or update an existing one.

**Source of truth:** `prompts/Prompt - Reference Doc Create Update.md` — read for the 4-phase workflow, UI formatting patterns, update principles, naming conventions, and conflict handling.

## Workflow Overview

Follow the standard 4-phase workflow from the prompt:
1. **Selection** — pick doc to update or specify new doc
2. **Proposal** — identify changes, get approval
3. **Drafting** — show proposed edits, get approval
4. **Execution** — make edits, update inventory

**Use the table + details UI format specified in the prompt.** In Claude Code, include clickable vscode links.

## Phase 1: Selection (Claude Code specifics)

Ask: create new doc or update existing?

If updating, list candidates from Document Inventory with vscode links:

```
**Reference docs in [project]:**

| # | Category  | Name                    |
|---|-----------|-------------------------|
| 1 | Project   | Project - Vibecoding.md |
| 2 | Technical | Technical - AWS.md      |
| 3 | Core      | Job Overview.md         |

**1. Project - Vibecoding.md**
[Description from Document Inventory]
open: vscode://file/[full-path]

**2. Technical - AWS.md**
[Description from Document Inventory]
open: vscode://file/[full-path]

**3. Job Overview.md**
[Description from Document Inventory]
open: vscode://file/[full-path]

Enter a number, or specify a different file path.
```

## Phase 2: Proposal (Claude Code specifics)

Include vscode links when showing proposed changes:

```
**Proposed updates to [doc name]:**

| # | Section          | Change Type | Summary                        |
|---|------------------|-------------|--------------------------------|
| 1 | Privacy section  | append      | Add Ghost Mode tradeoffs       |
| 2 | Context commands | revise      | Update /compact recommendation |

**1. Privacy section** (append)
Add subsection documenting Ghost Mode tradeoffs
current: vscode://file/[full-path]

**2. Context commands** (revise)
Update the /compact threshold recommendation from 80% to 70%
current: vscode://file/[full-path]

Approve, modify, or add?
```

## For New Docs

1. Propose name following Document Inventory conventions (see prompt for category table)
2. Confirm with user before creating
3. Standard categories: Core, Project, Technical, Environment, Artifact

## Usage

```
/project:refdoc
/project:refdoc "Technical - AWS"
/project:refdoc new
```

## After Completion

After the reference doc is created/updated, offer to run `/sync` to update claude_sync/ directories.
