# Claude Code Setup Guide

Complete rundown of the Claude Code CLI + VSCode configuration for your PKM workflow.

**Date:** 2026-01-16
**Context:** This guide explains everything set up for Claude Code integration, including shell aliases, VSCode settings, custom slash commands, and recommended practices.

---

## Table of Contents

1. [Why Claude Code for PKM?](#why-claude-code-for-pkm)
2. [How Context Actually Works](#how-context-actually-works)
3. [CLAUDE.md Hierarchy](#claudemd-hierarchy)
4. [What Was Set Up](#what-was-set-up)
5. [Shell Aliases Explained](#shell-aliases-explained)
6. [VSCode Settings Explained](#vscode-settings-explained)
7. [Custom Slash Commands](#custom-slash-commands)
8. [Installation Steps](#installation-steps)
9. [Key Commands Reference](#key-commands-reference)
10. [Shortcuts and Thinking Triggers](#shortcuts-and-thinking-triggers)
11. [Context Management Strategy](#context-management-strategy)
12. [VSCode Extension vs CLI](#vscode-extension-vs-cli)
13. [Privacy Advantages](#privacy-advantages)
14. [Token Budget Guidelines](#token-budget-guidelines)
15. [When to Use What Tool](#when-to-use-what-tool)
16. [Recommended Practices](#recommended-practices)

---

## Why Claude Code for PKM?

From your PKM System Reference, Claude Code fits specific use cases better than Claude Projects:

| Claude Projects (Web) | Claude Code (CLI) |
|----------------------|-------------------|
| Mobile/iPad usage | Desktop deep work |
| Voice capture | File creation/editing |
| RAG-powered questions | Visible context control |
| Broad retrieval needs | Token-efficient targeted work |
| Cache warm = cheap queries | Transparency via `/context` + `/cost` |

**Key advantages for PKM work:**
- **Direct file access** — No "output as code block → copy → upload" loop
- **Script execution** — Run `process-intake.py`, `sync-prompts.py` directly
- **5x more token efficient** — No 80K token pre-load tax before you say hello
- **Git-aware** — See diffs, stage changes
- **Session persistence** — Auto-saves, resume anytime
- **Fewer parties** — Direct to Anthropic, no intermediary servers

---

## How Context Actually Works

**Common misconception:** "Claude Code only reads what I tell it to."

**Reality:** Claude Code doesn't PRE-load files like Projects does, but it **actively explores** when you give it a task — running `find`, `grep`, reading files it thinks are relevant.

**The key difference is visibility:**
- You see every file Claude reads in the conversation
- No hidden RAG/embedding layer making decisions you can't see
- No 80K token pre-load before you say hello
- `/context` shows exactly what's loaded and how many tokens each part uses

**Think of it as:** "Claude fetches what it needs, but you can watch it happen."

---

## CLAUDE.md Hierarchy

Claude Code loads multiple instruction files in order:

```
~/.claude/CLAUDE.md          # Global (applies to all projects)
./CLAUDE.md                  # Project root (your main PKM instructions)
./CLAUDE.local.md            # Local overrides (gitignored, for personal tweaks)
./.claude/commands/*.md      # Custom slash commands
```

All files are concatenated into the system prompt. **Keep total under ~150 instructions** to avoid context bloat.

Your PKM setup:
- `./CLAUDE.md` — PKM structure, conventions, workflow context
- `./.claude/commands/*.md` — `/project:mine`, `/project:intake`, etc.

---

## What Was Set Up

### Files Created

| File | Location | Purpose |
|------|----------|---------|
| `zshrc-aliases.sh` | `docs/` | Shell aliases to speed up common commands |
| `vscode-settings.json` | `docs/` | VSCode config recommendations |
| `session-bootstrap.md` | `docs/` | First-message templates for sessions |
| `mine.md` | `.claude/commands/` | Custom `/project:mine` command |
| `convert.md` | `.claude/commands/` | Custom `/project:convert` command |
| `refdoc.md` | `.claude/commands/` | Custom `/project:refdoc` command |
| `intake.md` | `.claude/commands/` | Custom `/project:intake` command |

### What Already Existed

| File | Notes |
|------|-------|
| `CLAUDE.md` | Root-level instructions Claude loads automatically |
| `.claude/settings.local.json` | Permission allowlist for bash commands |

---

## Shell Aliases Explained

**File:** `docs/zshrc-aliases.sh`

Shell aliases are shortcuts you type in Terminal/zsh.

### Core Commands

| Alias | What it does |
|-------|--------------|
| `pkm` | **Shows help** — lists all available PKM commands |
| `pkms` | **Starts** Claude Code in PKM directory |
| `pkmr` | **Resumes** last session with full context |
| `pkmp` | **Pipes clipboard** to Claude as initial message |

### Project-Specific

| Alias | What it does |
|-------|--------------|
| `pkm-planning` | Loads Planning project prompt + Document Inventory |
| `pkm-work` | Loads Work project prompt + Document Inventory |
| `pkm-home` | Loads Home project prompt + Document Inventory |

These use the **bootstrap pattern**: load project prompt + Document Inventory for focused work.

### Scripts (run outside Claude Code)

| Alias | What it does |
|-------|--------------|
| `pkm-intake` | Process conversation exports in intake folders |
| `pkm-intake-dry` | Preview intake processing (no changes) |
| `pkm-sync` | Sync shared prompts to project claude_sync/ dirs |
| `pkm-sync-dry` | Preview sync (no changes) |

### Helpers

| Function | What it does |
|----------|--------------|
| `pkm-open "Export"` | Fuzzy-open file in VSCode by partial name |
| `pkm-grep "text"` | Search PKM files for a string |
| `pkm-trackers` | Show unmined history items across all projects |

---

## VSCode Settings Explained

**File:** `docs/vscode-settings.json`

### How to Apply

1. Open VSCode
2. `Cmd+Shift+P` → "Preferences: Open User Settings (JSON)"
3. Merge in the settings you want

Or create `.vscode/settings.json` in pkm root for workspace-specific settings.

### What Each Setting Does

**Terminal settings:**
```json
"terminal.integrated.scrollback": 10000,
```
Keeps 10,000 lines of history (default ~1000). Claude outputs are long; you need to scroll back.

**File exclusions:**
```json
"files.exclude": { "**/intake/processed/**": true },
"search.exclude": { "**/claude_sync/**": true }
```
Hides noise: processed files you're done with, ephemeral sync folders you shouldn't edit.

**Diff settings:**
```json
"diffEditor.renderSideBySide": true,
```
Side-by-side view when reviewing Claude's edits.

**Markdown settings:**
```json
"[markdown]": { "editor.quickSuggestions": false }
```
Disables autocomplete popups in markdown — you don't want code suggestions while writing prose.

---

## Custom Slash Commands

**Location:** `.claude/commands/`

| Command | Purpose |
|---------|---------|
| `/project:mine` | Mine history into reference docs |
| `/project:intake` | Process intake files |
| `/project:refdoc` | Create or update a reference document |
| `/project:convert` | Convert file for intake (adds config block) |

Type these in Claude Code. Instructions load from the corresponding `.md` file.

---

## Installation Steps

### 1. Shell Aliases

```bash
# Add to your .zshrc (permanent)
cat ~/source/assistant_project_workspace/pkm/docs/zshrc-aliases.sh >> ~/.zshrc
source ~/.zshrc

# Test
pkm  # Should show help menu
```

### 2. VSCode Settings

```bash
code ~/source/assistant_project_workspace/pkm/docs/vscode-settings.json
```
Then `Cmd+Shift+P` → "Preferences: Open User Settings (JSON)" and merge what you want.

### 3. Terminal Setup (first time)

In Claude Code, run:
```
/terminal-setup
```
This configures `Shift+Enter` for multiline input.

### 4. Custom Commands

Already in place at `.claude/commands/`. Test:
```bash
pkms
# Then type: /project:mine
```

---

## Key Commands Reference

### Essential Commands

| Command | What it does |
|---------|--------------|
| `/context` | **Critical** — Shows token breakdown by source (conversation, files, CLAUDE.md). Run often. |
| `/cost` | Shows total session cost (for API users) |
| `/compact` | Compress context — keeps meaning, reduces tokens |
| `/clear` | Clear all context, start fresh |
| `/help` | Show available commands |
| `/terminal-setup` | First-time: configures Shift+Enter for multiline |
| `/ide` | Connect to VSCode if running in external terminal |

### When to Use Each

**`/context`** — The most useful command. Shows where your tokens are going:
- Conversation history
- System prompt
- Loaded files
- CLAUDE.md content

Run frequently. Ask Claude "Where is my context potentially inefficient?" after running it.

**`/compact`** — Smart compression. Use at **~70% capacity** (don't wait for 95% auto-compact).

Optional: Add focus instruction: `/compact summarize only the architectural decisions and file changes`

**`/clear`** — Nuclear option. Use when:
- Changing topics completely
- Context is hopelessly confused
- Want guaranteed fresh start

**`/cost`** — Shows API spend. Less useful day-to-day than `/context` for understanding token allocation.

---

## Shortcuts and Thinking Triggers

### In-Session Shortcuts

| Shortcut | What it does |
|----------|--------------|
| `#` | Add instruction to CLAUDE.md memory on the fly |
| `!command` | Run bash command directly (e.g., `!git status`) |
| `Esc Esc` | **Context rewind** — edit any previous message, code rewinds to that state |
| `Shift+Enter` | Multiline input (requires `/terminal-setup` first) |

### VSCode Integration

| Shortcut | What it does |
|----------|--------------|
| `Cmd+Option+K` | Insert file path with line numbers (in VSCode integrated terminal) |

### Thinking Triggers

Use these phrases for extended reasoning:

| Phrase | Effect |
|--------|--------|
| "think" | Extended thinking |
| "think hard" | More extended thinking |
| "ultrathink" | Maximum reasoning budget |

Use for complex decisions, architecture, debugging tricky issues.

---

## Context Management Strategy

```
Start session
    ↓
/context → check baseline (~CLAUDE.md only)
    ↓
Work on task (Claude fetches files as needed)
    ↓
/context → check growth
    ↓
~70% capacity? → /compact [optional focus]
    ↓
Task complete? → /clear
    ↓
New unrelated task
```

### Explore-Plan-Code-Commit Pattern

Better results come from staging the work:

1. **Explore:** Ask Claude to read files without coding — "read the export prompt and summarize what it does"
2. **Plan:** Use "think" or "think hard" for Claude to reason about approach
3. **Code/Edit:** Let Claude make changes
4. **Commit:** Have Claude generate commit message: "write a commit message for these changes"

Don't jump straight to "update this file" — the exploration step helps Claude make better decisions.

---

## VSCode Extension vs CLI

There's an official **Claude Code for VS Code** extension (anthropic.claude-code, 3M+ installs).

**CLI has features the extension lacks:**
- Checkpoints (save/restore conversation states)
- `/rewind` command
- `#` shortcut for memory
- `!` for bash commands
- Tab completion for file paths
- Context rewind via double-Escape

**Recommendation:** Learn CLI commands even if using the extension. The extension is good for visual work; CLI for power features.

---

## Privacy Advantages

One reason to prefer Claude Code over Cursor:

| Aspect | Claude Code | Cursor |
|--------|-------------|--------|
| Data routing | Direct to Anthropic | Through Cursor servers → Anthropic |
| Companies seeing content | 1 (Anthropic) | 2 (Cursor + Anthropic) |
| Embeddings stored | No | Yes (in Turbopuffer) |
| File paths stored | No | Yes (obfuscated) |

For sensitive PKM content, Claude Code = fewer parties in the data flow.

**Optional environment variables:**
```bash
export DISABLE_TELEMETRY=1
export DISABLE_ERROR_REPORTING=1
```

---

## Token Budget Guidelines

### Rules of Thumb

| Item | Guideline |
|------|-----------|
| CLAUDE.md | Keep under **150 instructions** total |
| `/compact` timing | At **~70% capacity** (don't wait for 95% auto-compact) |
| `/clear` timing | Between **unrelated tasks** |
| Average daily cost | ~$6 (90% of users under $12/day) |
| Monthly estimate | $100-200 using Sonnet |

### Token Economics Comparison

| Task | Projects (~80K base) | Claude Code (explicit) |
|------|---------------------|------------------------|
| Mining one transcript | ~95K tokens | ~15K tokens |
| Updating one prompt | ~88K tokens | ~8K tokens |
| Pure voice capture | ~82K tokens | ~2K tokens |

Claude Code is ~5x more token efficient for targeted work.

---

## When to Use What Tool

From your PKM System Reference:

| Situation | Tool | Why |
|-----------|------|-----|
| Mobile/iPad | Claude Projects | Only option |
| Voice capture | Claude Projects | Claude Code doesn't support voice |
| "What did we decide about X?" | Claude Projects | RAG helps if cache warm |
| Mining history into ref docs | Claude Code | Direct file editing, token efficient |
| Updating prompts or system docs | Claude Code | Direct file editing |
| Multi-file refactoring | Claude Code | File system access |
| Pure capture (cleaning dictation) | Plain claude.ai | 2K tokens vs 80K—40x more efficient |

---

## Recommended Practices

### Starting Sessions

1. **Minimal start** — Just `pkms`. CLAUDE.md auto-loads.
2. **Check baseline** — Run `/context` to see starting point.
3. **Project-specific** — Use `pkm-work` etc. for focused sessions.

### During Sessions

1. **Check `/context` often** — Understand where tokens are going.
2. **`/compact` at ~70%** — Don't wait for auto-compact at 95%.
3. **One project per session** — Cleaner context, less confusion.
4. **Use exploration phase** — Read before editing for better results.

### Bridging Projects ↔ Claude Code

1. Conversation happens in Claude Projects (web)
2. Say "done" → Claude produces export with config block
3. Run bookmarklet → Copy structured output
4. Paste to `projects/[name]/intake/`
5. In Claude Code: `pkm-intake` or `/project:intake`
6. Later: `/project:mine` to extract knowledge

### File Hygiene

- Edit prompts in `prompts/`, then run `pkm-sync`
- Never edit `claude_sync/` directly — gets overwritten
- Commit after significant changes
- Use Document Inventory to track what exists

---

## Quick Reference Card

```
# Shell commands
pkm               # Show all commands (help)
pkms              # Start Claude Code
pkmr              # Resume last session
pkm-planning      # Start with Planning context
pkm-work          # Start with Work context
pkm-intake        # Process intake files
pkm-sync          # Sync prompts

# In Claude Code - Essential
/context          # Show token breakdown (USE OFTEN)
/compact          # Compress context (~70% threshold)
/clear            # Fresh start
/cost             # Show session cost

# In Claude Code - Custom
/project:mine       # Mine history
/project:intake     # Process intake
/project:refdoc     # Create/update ref docs

# Shortcuts
#                 # Add to CLAUDE.md memory
!git status       # Run bash command
Esc Esc           # Context rewind
think hard        # Extended reasoning

# VSCode
Cmd+`             # Toggle terminal
Cmd+P             # Quick open file
Cmd+Shift+F       # Search files
```

---

## Files Reference

Setup files in `docs/`:

| File | What to do with it |
|------|-------------------|
| `zshrc-aliases.sh` | Append to `~/.zshrc` |
| `vscode-settings.json` | Merge into VSCode settings |
| `session-bootstrap.md` | Reference for first messages |
| `Claude Code Setup Guide.md` | This file |

Custom commands in `.claude/commands/` — already active.
