# /project:inventory - Document Inventory

Show what needs attention across the PKM system.

## v6 Structure

- Intake folder: `intake/` (global, not per-project)
- Mining queue: `knowledge-capture/YYYY-MM/` (delete when done)
- Reference docs: `reference/` (flat, tagged)

## Instructions

Scan and report on:

### 1. Files in intake folder

Check `intake/` (excluding `processed/` subfolder):
```bash
ls intake/*.md 2>/dev/null
```

List any files found with their CONFIG block status (has config vs needs /convert).

### 2. Mining queue items

Scan `knowledge-capture/` directories:
```bash
ls knowledge-capture/*/*.md 2>/dev/null
```

List items by month folder. v6 uses "delete when done" — no separate tracker.

### 3. Reference doc summary

Scan `reference/` for maintained docs (not captured/):
```bash
ls reference/*.md 2>/dev/null
```

Show count of reference docs by category prefix (Core, Project, Technical, etc).

## Output Format

```
## Document Inventory

### Intake Files
[count] files in intake/
  - filename1 (has config)
  - filename2 (needs /convert)

### Mining Queue
knowledge-capture/2026-01/: [count] items
  - 2026-01-16-cursor-privacy-deep-dive.md
  - 2026-01-15-chat-export-testing.md

### Reference Docs
[count] docs in reference/
  - Core: [N]
  - Project: [N]
  - Technical: [N]
  - [Scope] inventories: [N]

---
[Summary: X intake files, Y in mining queue, Z reference docs]
```

If a section is empty, show "(none)" instead of listing items.

## After Inventory

If there are items needing attention, ask which task to work on:
- `/project:convert` for intake files without config blocks
- `/project:intake` to process intake files
- `/project:mine` to clear the mining queue
- `/project:refdoc` to build up a specific reference doc
