---
version: 2.0.0
updated: 2026-01-20
type: inventory
project: planning
tags: []
---
# Planning Document Inventory

---
Authoritative list of all reference docs and prompts in the Planning project. Check here to see what exists.

Note: All documents that are not Prompts, Templates, or Inventories are considered "Reference Documents"

**Naming conventions:**

- Core Context: `[Descriptive Name]`
- Prompts/Templates: `Prompt - [Name]` or `Template - [Name]`
- Other Projects: `COPY - [Project] Project Prompt`

-----

## Core Context

| Document                   | Purpose                                      | Status |
|----------------------------|----------------------------------------------|--------|
| Prompt - Planning          | Project prompt for Planning project          | ✅      |
| Document Inventory         | This document                                | ✅      |
| History Tracker            | Conversation mining queue                    | ✅      |
| Quick Start                | Fast reorientation when overwhelmed          | ✅      |

-----

## Artifacts

| Document                          | Purpose                                       | Status |
|-----------------------------------|-----------------------------------------------|--------|
| *(None yet)* | | |

-----

## History

The **History Tracker** tracks which history items need mining into reference docs.

These history items are generally cleaned chatlogs, but may include other artifacts as well. They are NOT included in the project files. However, depending on current settings, there may be many "Summary - [...]" files present, and each of these maps to a full Transcript on the user's desktop machine.

-----

## Prompts / System Files

### Project-Specific (in `prompts/`)

| Document                 | Purpose                                | Status |
|--------------------------|----------------------------------------|--------|
| Prompt - Planning        | Project prompt for Planning project    | ✅      |

### Shared Prompts (in `claude_sync/`)

| Document                             | Purpose                                                  | Status |
|--------------------------------------|----------------------------------------------------------|--------|
| Prompt - Export                      | Unified export prompt (replaces Archival + Continuation) | ✅      |
| Prompt - Reference Doc Create Update | Instructions for creating/updating reference docs        | ✅      |
| Prompt - Incognito Primer            | Create an information packet for a future Incognito chat | ✅      |
| Prompt - Sanitization                | Token-based anonymization for sensitive content          | ✅      |
| Prompt - Desanitization              | Restore content from sanitization tokens                 | ✅      |
| Prompt - Reminders Integration       | Apple Reminders integration instructions                 | ✅      |

-----

## Status Key

- ✅ = exists and current
- 🔲 = planned / to draft / adapt / migrate
