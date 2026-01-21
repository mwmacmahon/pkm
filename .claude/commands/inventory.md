# /project:inventory - Document Inventory

Show what needs attention across the PKM system.

## Instructions

Scan and report on:

### 1. Files in intake folders

Check each project's `intake/` folder (excluding `processed/` subfolder):
```
projects/planning/intake/
projects/work/intake/
projects/home/intake/
```

List any files found, grouped by project.

### 2. Unmined history items

Parse each project's `reference/History Tracker.md` and extract entries from the "Processed (Unmined)" section.

List unmined items grouped by project, showing:
- Filename
- Description (if available)
- Target Docs (if specified)

### 3. Target ref doc summary

From the unmined history items, extract all "Target Docs" references. Aggregate and display:
- Each target ref doc name
- Count of how many unmined history items reference it

## Output Format

```
## Document Inventory

### Intake Files
[project]: [count] files
  - filename1
  - filename2

### Unmined History Items
[project]: [count] items
  - [filename] → [target docs]

### Target Ref Docs (by reference count)
  - [ref doc name]: [N] items
  - [ref doc name]: [N] items

---
[Summary: X intake files, Y unmined history items, Z target ref docs]
```

If a section is empty, show "(none)" instead of listing items.

## After Inventory

If there are items needing attention, ask User which task to work on:
- `/convert` for intake files without config blocks
- `/intake` to process intake files
- `/mine` to clear the mining queue
- `/refdoc` to build up a specific target doc
