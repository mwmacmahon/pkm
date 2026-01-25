---
version: 1.0.0
updated: 2026-01-25
type: reference
tags: [meta, reference, pkm-system]
---
# PKM Quickstart

Common workflows and how to start them. For full details, see `docs/PKM System Reference.md`.

---

## Starting a Session

```bash
pkms    # Opens Claude Code with PKM primer loaded
```

You'll see the skill menu:
```
PKM Skills:
  Content work:    /inventory, /mine, /refdoc, /convert
  Quick ops:       /intake, /sync, /obsidian-sync

Would you like me to run intake+sync?
```

---

## Workflow Decision Tree

**What are you trying to do?**

| Goal | Workflow |
|------|----------|
| Process a Claude Projects export | [Standard Export Flow](#standard-export-flow) |
| Process raw content (voice memo, notes, etc.) | [Raw Content Flow](#raw-content-flow) |
| Process an export without inline config | [Path B Flow](#path-b-flow-no-config-block) |
| Extract insights from transcripts | [Mining Flow](#mining-flow) |
| Update a reference document | [Refdoc Flow](#refdoc-flow) |
| Push updates to Claude Projects | [Sync Flow](#sync-flow) |
| Check what needs attention | [Inventory Flow](#inventory-flow) |

---

## Standard Export Flow

**Scenario:** You said "done" in Claude Projects and extracted via bookmarklet.

```
1. Export has CONFIG block → save to intake/
2. Run /intake
3. Canonical file created in reference/transcripts/, copy in knowledge-capture/
4. Run /sync to generate variants and update bundles
```

**Commands:**
```bash
/project:intake      # Process all files in intake/
/project:sync        # Generate bundles for upload
```

**What happens:**
- convo-processor parses CONFIG block
- Creates canonical file with frontmatter in reference/transcripts/
- Copies to knowledge-capture/ for mining queue
- Moves original to intake/processed/
- Variants (transcript.md, transcript-lite.md, summary.md) generated at sync time into bundles/

---

## Raw Content Flow

**Scenario:** You have a voice memo, meeting notes, or other non-export content.

```
1. Place file in intake/
2. Run /convert to add CONFIG block
3. Run /intake to process
4. Run /sync to update bundles
```

**Commands:**
```bash
/project:convert     # Add CONFIG block interactively
/project:intake      # Process the converted file
```

**The /convert flow:**
- Claude analyzes the content
- Suggests title, slug, date
- Identifies sections to remove
- Detects sensitive content
- Generates CONFIG block inline
- File is now ready for /intake

---

## Path B Flow (No Config Block)

**Scenario:** You have an export but didn't say "done" (no CONFIG block).

```
1. Place raw export in intake/
2. /intake detects missing CONFIG
3. Choose: /convert or skip
4. /convert generates CONFIG
5. /intake processes
```

**Alternatively, use convo-processor directly:**
```bash
# Future: --analyze flag will use AI to generate frontmatter
python tools/convo-processor/cli.py canonicalize intake/file.md --analyze

# For now, /convert is the interactive way to add CONFIG
```

---

## Mining Flow

**Scenario:** You want to extract insights from transcripts into reference docs.

```
1. Run /mine
2. Select transcript from mining queue
3. Review proposed extractions
4. Approve edits to reference docs
5. Delete transcript from knowledge-capture/ when done
```

**Commands:**
```bash
/project:mine        # Start transcript-focused mining
```

**The mining process:**
1. **Selection** — See mining queue, pick a transcript
2. **Analysis** — Claude identifies extractable insights
3. **Proposal** — See what goes where (e.g., "AWS discussion → Technical - AWS.md")
4. **Approval** — Confirm each extraction
5. **Execution** — Claude edits the reference docs
6. **Cleanup** — Delete from knowledge-capture/ when fully mined

---

## Refdoc Flow

**Scenario:** You want to update a specific reference document.

```
1. Run /refdoc
2. Select target reference doc
3. Claude scans for relevant transcripts
4. Review proposed additions
5. Approve edits
```

**Commands:**
```bash
/project:refdoc      # Start doc-focused update
```

**Use this when:**
- Building up a specific doc (e.g., "Technical - AWS.md")
- Multiple transcripts have relevant content
- You know which doc needs updating

---

## Sync Flow

**Scenario:** You want to push updates to Claude Projects.

```
1. Run /sync
2. Bundles generated in bundles/{profile}/
3. Manually upload to Claude Projects
```

**Commands:**
```bash
/project:sync        # Generate all bundles

# Or sync specific bundle:
python scripts/sync.py --bundle work
```

**What happens:**
- Scans reference/ and prompts/
- Applies profile tag filters
- Invokes convo-processor with profile redaction flags
- Writes to bundles/{profile-name}/
- Prefers lite versions when available

**After sync:**
- Navigate to bundles/ in Finder
- Upload to corresponding Claude Project
- (Automation deferred — manual upload is fine)

---

## Inventory Flow

**Scenario:** You want to see what needs attention.

```bash
/project:inventory   # See status dashboard
```

**Shows:**
- Files in intake/ awaiting processing
- Mining queue count (knowledge-capture/)
- Reference docs by scope
- Recent activity

---

## Skill Quick Reference

| Skill | Purpose | When to use |
|-------|---------|-------------|
| `/project:intake` | Process intake files | After saving exports to intake/ |
| `/project:convert` | Add CONFIG to raw files | Voice memos, notes, legacy exports |
| `/project:mine` | Extract from transcripts | Clear the mining queue |
| `/project:refdoc` | Update a reference doc | Build up a specific doc |
| `/project:sync` | Generate bundles | Push updates to Projects |
| `/project:inventory` | Status dashboard | See what needs attention |

---

## Common Patterns

### Daily Workflow
```
1. pkms                  # Start session
2. yes (to intake+sync)  # Process any new files
3. /inventory            # See what needs mining
4. /mine                 # Clear a few items
5. /sync                 # Push updates
```

### Processing a Voice Memo
```
1. Save voice memo transcript to intake/
2. /convert              # Add CONFIG block
3. /intake               # Process
4. /mine                 # Extract insights
5. /sync                 # Push to Projects
```

### Updating Documentation
```
1. /refdoc               # Pick the doc to update
2. Review proposed changes from transcripts
3. Approve edits
4. /sync                 # Push updates
```

---

## Troubleshooting

### "No CONFIG block found"
- Run `/project:convert` to add one interactively
- Or manually add CONFIG block using export prompt format

### "Anchor not found"
- The section removal anchor text doesn't match exactly
- Check for whitespace, line breaks, or text changes
- Edit the CONFIG block to fix anchors

### "File not in intake/"
- Move the file to `intake/` directory
- Run `/project:intake` again

### Mining queue getting long
- Run `/project:inventory` to see count
- Dedicate a session to `/project:mine`
- Delete from knowledge-capture/ when done (canonical files stay in reference/transcripts/)

---

## Key Directories

| Directory | Purpose | Action |
|-----------|---------|--------|
| `intake/` | Raw files awaiting processing | Put exports here |
| `intake/processed/` | Processed originals | Auto-moved after intake |
| `knowledge-capture/` | Mining queue | Delete when mined |
| `reference/transcripts/` | Canonical transcript files | Don't delete |
| `bundles/` | Sync output (includes variants) | Upload to Projects |

---

## CLI Reference

For direct CLI usage without skills:

```bash
# Full pipeline
python tools/convo-processor/cli.py process intake/file.md -o output/

# Step by step
python tools/convo-processor/cli.py canonicalize intake/file.md -o output/
python tools/convo-processor/cli.py variants canonical.md -o output/

# With redaction (for sync)
python tools/convo-processor/cli.py variants canonical.md --redact health,personal,names

# Sync
python scripts/sync.py
python scripts/sync.py --bundle work --dry-run
```
