---
version: 4.6.0
updated: 2026-01-17
type: refdoc
project: shared
tags: []
---
# User's PKM System Reference

> **Quick reference:** `docs/PKM System Primer.md` — condensed version auto-loaded via `pkms`

## Core Philosophy

**Platform-independent AI assistant.** The point isn't just to build a knowledge system—it's to solve problems, make decisions, and produce work. The PKM system is scaffolding that makes any AI you plug it into more useful over time by preserving context. We build up a base of knowledge and prompts that can be transported to any platform if needed—local hosting, EC2, different AI providers.

**Secure, local-focused knowledge capture.** Git version controls the growing database of conversations, prompts, and reference documentation. VSCode enables efficient browsing and mass-editing. Even if we lose an AI provider, we keep all the knowledge gains.

> **TODO:** Determine PKM directory location and sync strategy:
> - Where should `PKM_ROOT` point? (local vs iCloud Drive)
> - Run Claude Code directly on iCloud Drive, or local repo with sync to iCloud?
> - Trade-offs: file locking, sync conflicts, cross-device access, git performance
> - Once decided, update `PKM_ROOT` in `~/.zshrc`

**Knowledge accumulates naturally.** Every conversation gets saved as summary + knowledge-capture files, becoming queryable context for future sessions. Over time, you build a searchable history of your thinking—decisions made, problems solved, context established.

**Reference docs distill what matters most.** When insights are stable and worth preserving, they go into reference docs. But this is a refinement step, not a blocker. The History Tracker queues transcripts worth mining. The Reference Doc Create Update prompt streamlines this process.

**Multi-platform, context-appropriate tooling.** Different tools serve different purposes. Claude Projects for mobile, voice, and RAG-powered questions. Claude Code for desktop deep work with direct file access. The system flexes to how you actually work.

**Friction kills adoption.** If a workflow requires significant activation energy, it won't happen. Manual steps are acceptable when they're lower friction than automation.

---

## Tool Ecosystem: When to Use What

The PKM system now spans multiple AI interfaces, each optimized for different work patterns.

### Claude Projects (Web Interface)

**Best for:**
- Mobile/iPad usage (only option)
- Voice capture and dictation
- RAG-powered questions ("what did we decide about X?")
- Quick questions when cache is warm
- Sessions where you need broad retrieval across documents

**Token economics:** Projects loads all uploaded documents into context before your first message. Below ~200K tokens, there's no RAG chunking—everything loads. The 5-minute cache TTL means staying active is efficient, but pausing costs full context reload.

**Optimization strategy:**
- Upload summaries, not full transcripts (summaries provide RAG discoverability without bloating context)
- Keep full transcripts available for on-demand paste-in when needed
- Stay in active conversations when working to maintain cache
- Start fresh sessions for sporadic queries with long gaps

### Claude Code (Terminal + VSCode)

**Best for:**
- Desktop deep work: mining transcripts, updating reference docs, system work
- Any task involving file creation or editing
- Sessions where you want explicit context control
- Token-efficient work (you load only what's needed)
- Transparency about costs via `/cost` command and JSONL logs

**Key advantages over Projects:**
- Direct file read/write—no "output as code block → copy → upload" loop
- Can run scripts directly (process-intake.py, sync-projects.py)
- Explicit context control—load exactly what you need
- Git-aware—can see diffs, stage changes
- 5x more token efficient for targeted work (15K context vs 80K)

**Setup:** Use your own API key (`ANTHROPIC_API_KEY` env var) for full transparency. The `/cost` command shows actual consumption. Local JSONL logs in `~/.claude/logs/` enable detailed tracking.

**Bootstrap pattern:** Start with `pkms` which loads the PKM System Primer automatically. Then use `/project:[name]` skills to load project-specific context.

### Decision Matrix

| Situation | Tool | Reasoning |
|-----------|------|-----------|
| Mobile/iPad, any task | Claude Projects | Only option for Claude on mobile |
| Mobile voice capture | Claude Projects, Voice Memos, or TBD voice app | Claude for interactive; Voice Memos for pure capture |
| Desktop voice capture | TBD voice capture app | Claude Code doesn't support voice |
| Quick "what did we decide" question | Claude Projects | If cache warm, RAG helps |
| Mining transcripts into ref docs | Claude Code | Direct file editing, token efficient |
| Updating prompts or system docs | Claude Code | Direct file editing |
| Multi-file refactoring | Claude Code | File system access essential |
| Pure capture (cleaning dictation) | Plain claude.ai (no project) | 2K tokens vs 80K—40x more efficient |

---

## Usage Scenarios

### 1. Daily Assistant (Work, Home, )

Ongoing conversations in the relevant Claude Project. A mix of:

- **Knowledge capture** — talking through what's happening, what you're thinking
- **Action-taking** — scheduling todos, reminders via Apple Reminders integration
- **Questions and advice** — "what should I do about X?", "how do I do Y again?"
- **Quick reference doc updates** — "update [Doc X] with this" (small changes mid-conversation)

Can be voice, text, or hybrid. Voice for thinking out loud; text for structured requests.

**End-of-session ritual:** Say "done" to create an export package. Copy conversation via bookmarklet to intake folder. The process-intake script creates summary + transcript files and updates the History Tracker.

### 2. Desktop Deep Work (Claude Code)

Dedicated sessions for file-intensive work:

- Mining history items into reference docs
- Updating prompts or system documentation
- Running scripts (process-intake.py, sync-projects.py)
- Multi-file edits and refactoring

Start with a bootstrap message to load context, then work with direct file access. More token-efficient than Projects for targeted work.

### 3. Mining Sessions (Dedicated Synthesis)

Synthesizing archived history items into reference docs:

1. Check the History Tracker for queued items (status: Processed)
2. Load the archived item(s) and target ref doc(s)
3. Extract insights, decisions, patterns into the ref doc
4. Update the Tracker status to "Mined"

In Claude Code: directly edit files. In Projects: output updated docs for manual copy.

This decouples capture from synthesis. Mine when you have energy for deliberate work.

### 4. Meta-System Work (Planning Project)

Improving the system itself:

- Update project prompts
- Create or refine task-specific prompts
- Update PKM system documentation
- Discuss workflow improvements

Can happen in Projects (for discussion/planning) or Claude Code (for implementation).

### 5. Problem Solving / Deep Dive / Advice

Long, detailed conversations about a specific topic. Use Projects for RAG access to relevant context, or Claude Code if file access is needed.

Export if worth preserving.

### 6. Sensitive Topic Discussion (Incognito Mode)

For topics requiring extra privacy, use incognito mode in Projects. No access to project knowledge (no RAG). Use Incognito Primers to carry context across sessions—they accumulate reference info and can use sanitization protocols.

### 7. Anonymization / De-anonymization (Rare)

For extra-sensitive content going to external/untrusted AI:

1. Anonymize using the Sanitization prompt (token-based substitution)
2. Process in incognito or external AI
3. De-anonymize results using the Desanitization prompt with your key

---

## Projects Structure

| Project     | Purpose                                      | Reminders List |
|-------------|----------------------------------------------|----------------|
| **Planning**| Meta-system: prompts, system design, PKM docs| Planning       |
| **Work**    | Active work: projects, decisions, daily flow | Work (3-tier)  |
| **Home**    | Home projects, family logistics              | Home (3-tier) + Groceries |


Each project has its own `History Tracker.md` file in `reference/` — the mining queue for that project.

### Directory Structure

```
pkm/
├── docs/                      # Shared documentation (PKM System Reference)
├── prompts/                   # Shared prompts (source of truth)
├── scripts/                   # Automation (process-intake.py, sync-projects.py)
│   └── helpers/               # Script helper modules
├── .claude/
│   └── commands/              # Claude Code skill definitions
└── projects/
    ├── planning/              # Meta-system work
    ├── work/                  # Work projects and daily flow
    └── home/                  # Home and family
        ├── prompts/           # Project-specific prompt
        ├── reference/         # Document Inventory, History Tracker, ref docs
        ├── history/           # Processed exports
        │   ├── summary/       # Summary files
        │   ├── knowledge-capture/  # Clean transcripts and artifacts
        │   ├── raw/           # Full formatted transcripts (claudeignored)
        │   └── mined/         # Fully mined summaries (claudeignored)
        ├── intake/            # Raw exports awaiting processing
        │   └── processed/     # Original files after processing
        ├── outputs/           # Generated artifacts
        └── claude_sync/       # Ephemeral, synced to Claude Projects (gitignored)
```

### Claude Projects vs Local Files

**Claude Projects** (web interface) has uploaded files for RAG access. **Local files** (git repo) are the source of truth.

**Sync strategy for Projects:**
- Upload summaries and knowledge-capture files to keep context lean
- Upload prompts and reference docs
- Raw transcripts stay local (claudeignored), paste in on-demand when needed

**sync-projects.py** populates `claude_sync/` directories:
- Phase 1: Shared prompts → all projects
- Phase 2: Project's own docs + history summaries + knowledge-capture → its `claude_sync/`
- Phase 3: Cross-project visibility → planning (key files from other projects)

**History summary sync modes** (`--summaries` flag):
- `all` (default) — Sync all summaries including mined ones
- `unmined` — Only sync summaries not yet mined (excludes `history/mined/`)
- `none` — Don't sync any history summaries

Choose based on how many history items you have and what's useful in practice.

---

## Conversation Export System

The export system uses a **"save everything, process later"** philosophy. No categorization decisions at export time.

### Workflow

**Step 1: Generate Export Package (any device)**
- Say "done" at end of conversation
- Claude produces: config block + long summary + brief description
- This works on phone, tablet, or desktop

**Step 2: Extract Conversation (desktop)**
- Move to desktop if not already there
- Run the bookmarklet to extract conversation text
- Paste to project's `intake/` folder with `=== MESSAGE N | ROLE ===` delimiters

**Step 3: Process Intake (Claude Code)**
- Run `/project:intake` skill (or `python scripts/process-intake.py`)
- Creates three files in `history/`:
  - `Summary - YYYY-MM-DD-slug.md` — Structured summary for quick reference
  - `Transcript - YYYY-MM-DD-slug.md` — Cleaned transcript (in knowledge-capture/)
  - `Raw - YYYY-MM-DD-slug.md` — Complete formatted transcript (in raw/, claudeignored)
- Original moved to `intake/processed/`
- History Tracker updated automatically

**For non-conversation artifacts:**
- Use `/project:convert` skill to add config block + summary to any document
- This allows voice memos, meeting notes, or other content to enter the same pipeline
- Artifacts get `Artifact - YYYY-MM-DD-slug.md` filenames in knowledge-capture/

### Export Package Components

When user says "done", Claude produces:

**1. Export Config Block** — YAML with filename, project, and removal specs using anchor-based identification:
```yaml
=== EXPORT CONFIG ===
filename_base: YYYY-MM-DD-short-topic-slug
project: planning | work | home
outputs: finished_only | keep_all | omit_all
sections_to_remove:
  - start_anchor: "exact text where section begins"
    end_anchor: "exact text where section ends"
    reason: "brief description"
outputs_to_remove:
  - start_anchor: "first line of content"
    end_anchor: "last line of content"
    reason: "draft iteration" | "abandoned attempt"
transcription_replacements:
  - original_text: "messy voice text"
    cleaned_text: "cleaned version"
continuation_packet: yes | no
=== END CONFIG ===
```

**2. Long Summary** — Detailed structured summary (context, discussion narrative, decisions, outputs, open threads)

**3. Brief Description** — One line for History Tracker

**4. Continuation Packet** (if requested) — 300-800 words for seeding future conversations

### Why Anchor-Based Removal?

The script does deterministic find-and-replace based on exact text strings. This is more reliable than having Claude summarize or re-output entire conversations. Claude provides searchable text quotes; the script finds and operates on those locations.

### Continuation Packets

Distilled context for future conversations. Used when:
- Long-running topics you'll pick up later
- Complex work that needs state preservation
- Switching between tools (Projects → Claude Code)

**Sections:** Context, Key Decisions, Current State, Open Threads, Important Context

### Incognito Primers

Self-contained packets for incognito chats where RAG isn't available. Accumulate across sessions (v1 → v2 → v3...). Include distilled reference content inline since it won't be accessible via RAG.

---

## History Mining Workflow

Each project has a `History Tracker.md` file (in `reference/`) that serves as the mining queue.

### How It Works

1. **History items get queued** — process-intake script adds entries when processing exports
2. **Tracker entries include:**
   - Date, Filename, Brief description
   - Related docs (ref docs that would benefit from mining)
   - Status: Awaiting → Processed → Mined
3. **Mining happens in dedicated sessions** — Browse the queue, pick items, extract insights into ref docs
4. **Update status when mined** — Or add notes if partially mined

### Entry Points

- **"Let's do some mining"** — Browse the History Tracker, pick from queue
- **"I want to update [Doc X]"** — Check Tracker for items mentioning that doc
- **"Mine this into [Doc X]"** — Load the archived item, extract into target doc

### Mining in Different Tools

**In Claude Code:** Use `/project:mine` command. Follows the standard interactive workflow with approval gates.

**In Claude Projects:** Output updated docs as code blocks for manual copy. More friction, but works when you're mobile or want RAG access to find what to mine.

### Why This Works

- Summaries and knowledge-capture files provide RAG discoverability in Projects
- Raw files available locally for detailed review when needed (claudeignored)
- Tracker is the active queue, not a comprehensive archive
- File-based: tracked in git, visible in the repo

---

## Reference Doc System

### Where They Live

- **Source of truth:** Local git repo (`pkm/projects/[name]/reference/`)
- **Synced to:** Claude Project Knowledge (for RAG retrieval in web interface)
- **Editing tools:** VSCode or Claude Code for direct edits

### How They Get Updated

**In Claude Code (preferred for desktop):**
1. Say "update [Doc X] with this" or "create a new doc for [Topic]"
2. Claude reads current version, proposes changes
3. Claude edits files directly
4. Run sync-projects.py to update claude_sync/ folders

**In Claude Projects:**
1. Same initiation, but Claude outputs updated doc as code block
2. Copy to local file, run sync script
3. More friction, but works on mobile or when RAG context is useful

### Document Categories

Each project defines its own categories in its Document Inventory. Common patterns:

- **Core Context:** Stable background (role, family, profile)
- **Projects:** Time-bounded initiatives
- **Technical/Environment:** Domain-specific reference
- **Prompts:** Task-specific instructions

### Conflict Handling

You are the reconciliation point. If multiple conversations touch the same doc, you merge manually. Git helps see diffs.

---

## Claude Code Skills

Claude Code supports custom skills (slash commands) for PKM operations. These skills follow a consistent interactive pattern with approval gates.

### Available Skills

| Skill | Purpose |
|-------|---------|
| `/project:planning` | Load Planning project context |
| `/project:work` | Load Work project context |
| `/project:home` | Load Home project context |

| `/project:intake` | Process intake files into history/ |
| `/project:convert` | Convert any file for intake (adds config block + summary) |
| `/project:mine` | Mine history items into reference docs |
| `/project:refdoc` | Create or update a reference document |
| `/project:sync` | Sync content to claude_sync/ directories |

### Two Approaches to Mining

**History-focused:** `/project:mine` — Start with a history item, extract insights into multiple reference docs. Good for processing the mining queue.

**Refdoc-focused:** `/project:refdoc` — Start with a reference doc, pull in relevant content from multiple history items. Good for building up a specific doc.

Both approaches are valid; choose based on whether you're clearing the queue or building a specific document.

### Workflow and Formatting

**Canonical source:** `prompts/Prompt - Reference Doc Create Update.md` defines:
- The 4-phase workflow (Selection → Proposal → Drafting → Execution)
- UI formatting patterns (table overview + details per item)
- Update principles and conflict handling
- Naming conventions for new docs

The skill definitions (in `.claude/commands/`) reference this prompt and add Claude Code-specific details like `vscode://file/[path]` links for clickable file opening.

### Standard 4-Phase Workflow

1. **Selection** — Present options as table + details. User picks by number or specifies file.
2. **Proposal** — Show proposed changes as table + details. **Wait for approval.**
3. **Drafting** — Show proposed edits clearly. Flag conflicts. **Wait for approval.**
4. **Execution** — Only after approval: make edits, update trackers, move files.

### UI Principles

- **Table overview first** — scannable summary of all options
- **Details per item** — description and context below the table
- **Numbered entries** — allow user to select by number
- **Clickable vscode links** — `vscode://file/[path]` opens in editor (Claude Code only)
- **Clear prompts** — "Enter a number, or specify a different file"
- **Explicit approval gates** — never proceed without user confirmation

### Why This Pattern?

- **Transparency** — user sees exactly what will change before it happens
- **Control** — user can modify, add, or remove proposed changes
- **Reversibility** — easier to adjust approach before edits than after
- **Trust** — Claude doesn't make assumptions about what user wants

---

## Context Loading Strategies

### In Claude Projects

**Task Prompts:** Always full load. Prompts are short and need precise following.

**Reference Docs:** RAG usually sufficient. Claude should note which docs seem relevant and offer to load specific ones if needed. Ask before reloading if already in context.

**Token awareness:** ~1 token per 4 characters. Be mindful that all uploaded files load into context below ~200K threshold.

### In Claude Code

**Explicit loading:** Start with `pkms` which loads the PKM System Primer. Use `/project:[name]` skills to load project-specific context. Then load specific files as needed via read commands.

**Advantage:** You control exactly what's in context. More token-efficient for targeted work.

**Token-efficient patterns:**
- Start minimal — `pkms` loads primer, CLAUDE.md auto-loads
- Use `/project:[name]` to load project context when needed
- Load specific files as needed
- Don't keep large transcripts in context after you're done with them
- Use `/compact` when context gets heavy

**Context commands:**

| Command | When to use |
|---------|-------------|
| `/cost` | Check token usage (do this frequently) |
| `/compact` | When context feels heavy or `/cost` shows high usage |
| `/clear` | Starting a completely fresh topic |

**Example session flow:**
```
1. $ pkms                          # Start (loads primer, shows skills)
2. > /project:planning             # Load project context
3. > /project:mine                 # Run a skill
4. > ... work on tasks ...
5. > /cost                         # Check usage
6. > /compact                      # If needed
7. > Ctrl+C                        # Exit (auto-saves)

Later:
8. $ pkmr                          # Resume where you left off
```

---

## Apple Reminders Integration

Claude has tool access to Apple Reminders for task management. Full conventions, list IDs, and usage details are in `Prompt - Reminders Integration`.

### Three-Tier System (Home & Work)

Home and Work use a three-tier structure to prevent notification fatigue:

| Tier | Purpose | Due Dates |
|------|---------|-----------|
| **Immediate** | This week's deadlines, time-sensitive admin | Yes, this week |
| **Scheduled** | Recurring maintenance, future one-time tasks | Yes, future |
| **Backlog** | "Eventually" items, research steps | No |

**Weekly review** reminders (one per context) triage all three tiers. The key insight: keep Immediate short and trustworthy so notifications actually mean something.

Planning uses a single flat list — they don't need this complexity.

### Lists Overview

| Context | Lists | Notes |
|---------|-------|-------|
| Home | Reminders (Immediate), Scheduled, Backlog, Groceries | Three-tier + shopping |
| Work | Work (Immediate), Work Scheduled, Work Backlog | Three-tier |
| Planning | Planning | Single list, PKM tasks only |

| Per-project | History Tracker (file) | Mining queue |

### Device Availability

Reminders tools only work on phone/iPad. If on laptop and reminder creation fails:
1. Claude outputs full reminder details (title, list, notes, priority, due date)
2. User can copy-paste into Reminders manually
3. Claude offers to create it later when on mobile

This is a workaround, not a blocker.

---

## Local Editing Workflow

### Source of Truth

The git repo (`pkm/`) is the source of truth. Edit files directly via:
- **Claude Code** — AI-assisted editing with file system access
- **VSCode** — for multi-file search/replace, reviewing diffs

### Git Integration

- All prompts, reference docs, scripts are tracked
- `claude_sync/` directories are gitignored (ephemeral, regenerated)
- Commit changes after significant updates
- Use diffs to see what changed before committing

### Scripts

```bash
# Process conversation exports in intake folders
python scripts/process-intake.py

# Sync content to claude_sync/ directories for Projects upload
python scripts/sync-projects.py

# Preview mode for both
python scripts/process-intake.py --dry-run
python scripts/sync-projects.py --dry-run --verbose
```

### Shell Aliases

Shell aliases for faster PKM workflows are defined in `docs/zshrc-aliases.sh`.

**Setup** (add to `~/.zshrc`):
```bash
export PKM_ROOT=~/source/assistant_project_workspace/pkm  # Adjust path as needed
source "$PKM_ROOT/docs/zshrc-aliases.sh"
```

**Available commands:**

| Command | Purpose |
|---------|---------|
| `pkm` | Show all available PKM commands |
| `pkms` | Start Claude Code (loads primer, shows skills) |
| `pkmr` | Resume last Claude Code session |
| `pkm-intake` | Process intake files (outside Claude) |
| `pkm-sync` | Sync to claude_sync/ (outside Claude) |
| `pkm-sync-unmined` | Sync with only unmined summaries |
| `pkm-trackers` | Show unmined history items across projects |
| `pkm-open <name>` | Fuzzy-open a file in VSCode |
| `pkm-grep <text>` | Search PKM files |

Project-specific context is loaded via skills inside Claude Code: `/project:planning`, `/project:work`, `/project:home`.

The `PKM_ROOT` environment variable allows moving the PKM directory without updating all aliases.

---

## Voice Mode

### Capabilities (Tested January 2026)

- **Full tool access** — can view documents, create/search/update reminders, handle complex tasks
- **Does NOT require text mode** for tool invocation
- **Auto-cutoff** — ~10-20 seconds when pauses detected (timing inconsistent)
- **Continuous speech** extends recording time

### Minimal Response Strategy

When User is dumping information, Claude should stay out of the way:
- **Primary:** Voice note only (zero audio, ~5 second visual delay)
- **Fallback:** Semicolon (;) if voice notes break
- **Avoid:** Period (.) — causes noticeable breath noise

Default to minimal unless explicitly asked for analysis.

### When to Use Voice

- Direct conversation with Claude
- Thinking out loud when alone
- Rapid information capture

### When NOT to Use Voice

- Passive meeting capture (Claude might interrupt)
- Reviewing long/complex outputs (use text)
- Creating exports (use text)

---

## Token Economics

### The Reality of "Free" Project Content

Anthropic's claim that "project content doesn't count against limits" is misleading. Empirical testing reveals:

- **First use:** Full token cost + 25% cache write premium
- **Subsequent uses (within 5 min):** 10% of normal cost (cache read)
- **Cache TTL:** ~3-5 minutes (has been quietly reduced)
- **Break-even:** After 2 requests, you recover the write premium

**Key insight:** Below ~200K tokens, Projects loads ALL documents into context—no RAG chunking. An 80K project loads 80K tokens before you say hello.

### Cost Comparison Across Tools

| Task | Projects (80K loaded) | Claude Code (explicit) | Plain claude.ai |
|------|----------------------|------------------------|-----------------|
| Mining one transcript | ~95K tokens | ~15K tokens | N/A |
| Updating one prompt | ~88K tokens | ~8K tokens | N/A |
| Pure voice capture | ~82K tokens | ~2K tokens | ~2K tokens |

**Verdict:** Claude Code is ~5x more token efficient for targeted work.

### Optimization Strategies

**In Projects:**
- Stay in active conversations to maintain cache (queries within 5 min of each other)
- Upload summaries, not full transcripts
- Start fresh for sporadic queries with long gaps

**In Claude Code:**
- Bootstrap with project prompt + inventory only
- Load additional files on demand
- Use `/cost` command to track consumption
- Check `~/.claude/logs/` for detailed token logging

**Cross-tool strategy:**
- Use Projects for mobile, voice, RAG-powered questions
- Use Claude Code for desktop deep work
- Use plain claude.ai (no project) for pure capture—40x more efficient than Projects

### Manual Steps as Features

Some things are deliberately manual because they're lower friction:
- Copy-paste from Projects (faster than re-outputting)
- Manual reconciliation when conversations touch same doc
- Using continuation packets to transfer context between tools

---

## Privacy & Sensitive Content

### Tool Privacy Comparison

| Tool | Data Passes Through | Stored | Training | Notes |
|------|---------------------|--------|----------|-------|
| Claude Projects | Anthropic | Yes (for RAG) | No (opt-out) | Flagged content retained 2 years |
| Claude Code (API key) | Anthropic | No | No | Full transparency via logs |
| Plain claude.ai | Anthropic | Per conversation | No (opt-out) | No project context |

**Key insight:** All Anthropic products run safety classifiers. Flagged content (even false positives) can be retained for up to 2 years regardless of other settings.

### Incognito Mode (Claude Projects)

For topics requiring extra privacy:
- Do NOT contribute to project memory
- Do NOT become searchable
- Conversation disappears after closing

**State persistence:** Use Incognito Primers. Create before ending; paste into future incognito chats.

### Sanitization (When Needed)

For extra-sensitive content going to external/untrusted AI:

1. Use the **Sanitization prompt** to replace sensitive items with tokens (`<PERSON_01>`, `<COMPANY_01>`)
2. The prompt produces both sanitized content and a key

The **Context section** preserves relationships using only tokens—safe to share. The **Mappings section** stays private.

Use the **Desanitization prompt** to restore original content when done.

---

## Output Standards

### Code Blocks, Not Artifacts

Artifacts are currently unreliable (contents getting deleted mid-conversation). Always output documents and code as **code blocks** until this is resolved.

### YAML Frontmatter

All file outputs include:
```yaml
---
version: 1.0.0
updated: YYYY-MM-DD HH:mm
type: project-prompt | prompt | refdoc | inventory | export | key | other
project: planning | work | home | shared
tags: []
---
```

---

## Key Principles

- **Capture fast, mine later** — get immediate value from conversations; synthesize when ready
- **Friction kills adoption** — if it's clunky, simplify it
- **Right tool for the context** — Projects for mobile/voice/RAG, Claude Code for desktop/files
- **Manual steps are features** when low-friction (copy-paste, reconciliation, context bootstrap)
- **You are the reconciliation point** — between tools, between conversations and ref docs
- **Token efficiency matters** — explicit context loading beats automatic 80K loads
- **Privacy is contextual** — different tools have different tradeoffs; choose appropriately

---

## Quick Reference

| Task | Skill/Command |
|------|---------------|
| Load project context | `/project:planning`, `/project:work`, `/project:home` |
| Process intake files | `/project:intake` |
| Convert file for intake | `/project:convert` |
| Mine history items | `/project:mine` |
| Create/update ref doc | `/project:refdoc` |
| Sync to Claude Projects | `/project:sync` or `python scripts/sync-projects.py` |
| Sync (unmined summaries only) | `python scripts/sync-projects.py --summaries unmined` |
| Preview sync | `python scripts/sync-projects.py -n -v` |
| Check Claude Code costs | `/cost` |
| Start Claude Code | `pkms` (loads primer automatically) |
| Export conversation (Projects) | Say "done" → bookmarklet → paste to intake |
