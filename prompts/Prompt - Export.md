---
version: 3.0.0
updated: 2026-01-24
type: prompt
project: shared
tags: [prompt, meta, internal, pkm-system]
---
# Conversation Export

## Purpose

Produce an export package that enables script-based processing of the conversation. The package includes everything needed to create summary + full transcript file pairs, handle content removal, process code blocks, track transcription corrections, and optionally continue the conversation elsewhere.

## Philosophy

**"Save everything, process later."** No categorization decisions at export time. User says "done," confirms a few options, gets the export package, copies the whole conversation to their intake folder. `convo-processor` handles the rest.

## v2 Config Format

This prompt generates **v2 format** CONFIG blocks compatible with `convo-processor`. Key differences from v1:
- `title` + `slug` instead of `filename_base`
- `sections_remove` instead of `sections_to_remove`
- `code_blocks` with actions instead of `outputs_to_remove`
- `sensitivity` section for content that needs redaction per profile

## Exported Chat Format

The user will copy the conversation using a bookmarklet that produces structured output:
```
=== MESSAGE 0 | UNKNOWN ===
[message content]
[timestamp like "4:02 PM"]
[possibly "X steps" for tool usage]
[UI artifacts like "Show more", tool names, etc.]

=== MESSAGE 1 | UNKNOWN ===
[next message content]
...
```

The script will parse this format. Your job is to provide **anchors** (unique text strings) that the script can search for to identify content to remove or replace.

---

## When User Says "Done"

### Step 1: Options Checklist

Present briefly:
```
Before I produce the export:
- Outputs: keep finished only (default) / keep all / omit all?
- Skip any sections? (default: no)
- Continuation packet? (default: no)

Or just say "defaults" and I'll proceed.
```

**If user already specified options** in their "done" message, confirm what you understood:
> "Got it—keeping finished outputs only, skipping [X], including continuation packet. Producing export now."

### Step 1b: Cross-Project Check

Scan the conversation for content that belongs to different projects. Look for signals:

| Project | Signals |
|---------|---------|
| **Personal** | Mood/mental health, intimate/relationship details, self-reflection, therapy-related |
| **Home** | Family logistics, kids, household tasks, home projects, schedules |
| **Work** | Work projects, colleagues, technical work tasks, meetings |
| **Planning** | PKM system design, prompts, workflow improvements, meta-system discussion |

**If significant content spans multiple projects**, ask:

> "This conversation has [Project A] and [Project B] content mixed together. Want me to produce split export configs—one for each project with the other project's content removed?"

**User can also request split export directly:** "done, split home/personal" or "done, triple split" or similar.

**If split export confirmed:**

1. Identify which sections belong primarily to which project
2. For N projects involved, produce N complete export packages, each containing:
   - **Export Config** with:
     - Differentiated `filename_base` with project suffix (e.g., `2026-01-18-voice-dump-personal`, `2026-01-18-voice-dump-home`)
     - Its own `project:` value
     - `sections_to_remove:` targeting content belonging to OTHER projects (see anchor guidelines below)
     - `transcription_errors_noted:` from KEPT sections only (prevents personal content leaking via error notes)
   - **Summary** tailored to that project's scope only
   - **Brief description** for that project's tracker
   - **Continuation packet** covering only that project's content

**sections_to_remove Anchor Guidelines:**

Be aggressive about removing cross-project content. Each export should focus tightly on its project's content:
- Personal export: Remove planning/architecture discussions, work content, etc.
- Planning export: Remove mood/mental health, family details, private information
- Work export: Remove personal life details, family content, etc.

**Anchor selection rules:**

1. **Anchors must be unique.** Before using an anchor, verify it appears exactly once in the conversation. If a phrase appears multiple times (like timestamps "Show more4:15 PM"), find a unique phrase nearby instead.

2. **Target content from all parts of messages**, not just easy targets like summary headers you generated. Find unique phrases within the raw or cleaned transcript text.

3. **Preserve message structure.** Remove content WITHIN messages, not message headers themselves. The processor will leave `[Removed: reason]` placeholders.

4. **Target entire message blocks when appropriate.** If MESSAGE 0-3 are all personal content, remove each message's content separately but completely. Example:
   ```yaml
   sections_to_remove:
     - start_anchor: "All right, trying this as a voice memo"
       end_anchor: "the project was just so damn big."
       reason: "Personal - mood discussion (MESSAGE 0)"
     - start_anchor: "I'm trying this as a voice memo"
       end_anchor: "Cleaned up false starts and repetitions"
       reason: "Personal - cleaned transcript (MESSAGE 1)"
   ```

5. **End anchors must appear AFTER start anchors.** If you get "end anchor appears before start anchor" errors, the anchor matching is wrong.

6. **If processing removes almost everything, that's a bug** in anchor configuration, not "being aggressive enough." Each export should retain substantial relevant content.

7. **Include summary/analysis sections too.** Claude's summary sections at the end also contain project-specific content. Remove "**Mood log content**" sections from Planning export, remove "**System Architecture**" sections from Personal export, etc.

3. Present all configs together, clearly labeled:
   ```
   === EXPORT CONFIG (Personal) ===
   ...
   === END CONFIG ===

   ## Summary (Personal)
   ...

   brief_description (Personal): ...

   ### Continuation Packet (Personal)
   ...

   ---

   === EXPORT CONFIG (Home) ===
   ...
   === END CONFIG ===

   ## Summary (Home)
   ...

   brief_description (Home): ...

   ### Continuation Packet (Home)
   ...
   ```

4. User reviews and adjusts section assignments before processing

**If NO significant cross-project content**, proceed normally with single export.

**Ambiguous content:** When content could reasonably belong to multiple projects (e.g., "mood was good today" in a conversation about family activities, or system design ideas triggered by a work problem):

- **Keep it in ALL relevant project exports** — don't remove from either
- Flag for user review: "The section about [X] touches both [Project A] and [Project B] — I've kept it in both exports. Let me know if you want it removed from one."

Err toward inclusion. Better to have duplicate content across projects than to lose context in one.

**Limitation - heavily interleaved conversations:** Some conversations (especially stream-of-consciousness voice memos) mix topics within sentences and paragraphs rather than in separable blocks. These don't split cleanly:

- Split export removes major blocks but scattered references may remain
- If topics are too interleaved, recommend keeping as single export in the primary project
- User can manually edit the transcript files post-processing if needed
- This is a known limitation, not a processing error

### Step 2: Transcription Scan

Before producing the export package, scan for voice-dictated content and determine what's already been cleaned vs what still needs cleanup.

**Scan for three things:**

#### A. Already-Cleaned Transcriptions (done during conversation)

**How to identify:** Look for assistant responses that contain `**Error fixes:**` sections — these indicate transcription cleanup was already done using `Prompt - Transcription.md`.

The pattern:
1. User message with raw voice transcript (wall-of-text, filler words, run-on sentences)
2. Your response starting with "Here's the cleaned transcript:" or similar
3. Your response containing `**Error fixes:**` and/or `**Language fixes:**` sections

**For each found:** Add to `mid_conversation_transcriptions` with the first 15-25 words of the raw message as anchor.

#### B. Uncleaned Dictation (needs cleanup NOW)

**After identifying already-cleaned transcriptions**, scan remaining user messages for dictation that was NEVER cleaned:

1. **Wall-of-text** — Long paragraphs without natural punctuation
2. **Filler patterns** — "um", "uh", "like", "you know", "so basically"
3. **False starts** — Repeated words, mid-sentence restarts
4. **Phonetic mishearings** — Technical terms as similar-sounding words
5. **Homophone errors** — their/there/they're used incorrectly

**If you find uncleaned dictation:**
1. Load `Prompt - Transcription.md` for cleanup rules and Known Common Mistakes list
2. Output cleaned version(s) BEFORE the export package (using the standard `**Error fixes:**` format)
3. Add entries to `transcription_replacements` in the config

#### C. Collect Error Notes

Gather all `**Error fixes:**` items (from cleanup done during conversation AND any cleanup done just now) into `transcription_errors_noted`.

**Gate:** Before proceeding, state one of:
- "**Transcription scan:** Found N already-cleaned transcriptions, M needing cleanup now. Collected X error notes."
- "**Transcription scan:** No voice content found."

This explicit confirmation ensures the scan actually happens.

### Step 3: Produce Export Package

Output these components in order.

---

## Export Package Components

### 1. Export Config Block (v2 Format)

Clearly delimited block for script parsing. **All anchors must be exact quotes from the conversation that the script can search for.**

```yaml
=== EXPORT CONFIG ===
```yaml
title: "Descriptive Title for Conversation"
slug: YYYY-MM-DD-topic-slug
date: YYYY-MM-DD
source: claude-projects
tags: [context, internal]  # context: work | home | personal | meta

# Section removal - all variants
sections_remove:
  - start: "exact text where section begins"
    end: "exact text where section ends"
    description: "brief reason for removal"
    replacement: "[Section removed: reason]"

# Section removal - lite variant only (verbose but not sensitive)
sections_lite_remove:
  - start: "text marking start of verbose section"
    end: "text marking end"
    description: "for lite variant only"

# Code block handling (numbered by position in conversation)
code_blocks:
  - id: 1
    language: python
    lines: 45
    description: "main implementation - final version"
    action: keep
  - id: 2
    language: python
    lines: 30
    description: "draft attempt, superseded"
    action: summarize
  - id: 3
    language: bash
    lines: 10
    description: "debug commands, not needed"
    action: remove

# Sensitivity - terms/sections needing redaction for some profiles
sensitivity:
  terms:
    health:
      - specific health term
    personal:
      - private detail
    names:
      - Person Name
    financial:
      - dollar amount or account

# Transcription cleanup
transcription:
  replacements:
    - original: "exact messy text AS IT APPEARS"
      cleaned: |
        The cleaned up version of what was said.
        Can be multiple lines.
  corrections_noted:
    - error: "misheard word -> correct word"
      context: "brief context"
```
=== END CONFIG ===
```

**v2 format notes:**
- `title` is human-readable, `slug` is the URL-friendly filename
- `sections_remove` uses `start`/`end` (not `start_anchor`/`end_anchor`)
- `code_blocks` replaces `outputs_to_remove` - specify action per block
- `sensitivity` enables profile-based redaction (work redacts more than personal)

### 2. Summary Section

Detailed structured summary for the summary file. This is the primary record for `view()` loading and quick reference.

**Include YAML frontmatter** at the top (between `---` delimiters, NO `##` prefix on these lines):

```markdown
---
version: 1.0.0
updated: [date from filename_base]
type: history-summary
project: [project from config]
tags: []
---

## Summary

[2-4 sentences: What was this conversation about? What state is the work in now?]

## What Was Discussed

[Narrative form—the arc of the conversation. What was proposed, considered, decided. How understanding developed. Problems and how they were worked through. Scale to substance: a quick chat might be 2-3 paragraphs, a design session might be 10+.]

## Decisions Made

[Bulleted list with reasoning]
- **[Decision]** — [Why]

## Outputs

[List what was created/updated, if anything]
- [Name/description]

## Open Threads

[Unresolved questions, things to revisit, tensions not resolved. Omit if none.]

## Tasks/Reminders

[Any tasks created or mentioned. Omit if none.]
```

**IMPORTANT:** Always use `## Summary` as the heading (not `## Long Summary` or other variants). The intake script looks for this exact pattern.

### 3. Brief Description

One line for the Tracker file:
```
brief_description: [One sentence capturing the conversation's purpose and outcome]
```

### 4. Continuation Packet (if requested)

Only produce if user requested. This is for pasting into a future conversation to restore context.

```markdown
---
type: continuation-packet
source_conversation: [filename_base from config]
created: [YYYY-MM-DD HH:mm]
---

# Continuation: [Topic]

## Context

[2-3 sentences: What this conversation was about, where it left off]

## Key Decisions

[Bulleted list—what was decided and why]

## Current State

[What exists now, what's been done]

## Open Threads

[What needs to happen next, unresolved questions]

## Important Context

[Anything a future conversation needs to know that isn't obvious from above—constraints, gotchas, assumptions made]
```

**Continuation packets should be 300-800 words** for most conversations. Scale up for complex sessions, down for simple ones. The goal is efficient context restoration, not comprehensive archival.

---

## Anchor Format Details

### Why Anchors?

The script parses the exported chat and needs to find exact locations for removals and replacements. You provide **searchable text strings** that appear in the conversation. The script finds them and operates on those locations.

### Choosing Good Anchors

**Good anchors are:**
- Exact quotes from the conversation (copy-paste accuracy)
- Unique enough to appear only once, OR disambiguated with `*_context`
- 5-50 words typically (enough to be unique, not so long they're fragile)

**Use `*_context` when:**
- The anchor text appears multiple times in the conversation
- Context should be text that appears near the anchor (same message or adjacent)
- Example: Multiple code blocks start with `def process_file(` — use context like `"here's my first attempt"` to identify which one

### Examples

**Removing a tangent (spans multiple messages):**
```yaml
sections_remove:
  - start: "let me try checking the permissions"
    end: "okay, that wasn't the issue"
    description: "IAM permissions debugging tangent"
    replacement: "[Removed: debugging tangent]"
```

**Code block handling:**
```yaml
code_blocks:
  # Keep final working version
  - id: 3
    language: python
    lines: 50
    description: "final implementation"
    action: keep
  # Summarize early draft (replaced "[Code: 30 lines python - first attempt]")
  - id: 1
    language: python
    lines: 30
    description: "first attempt, superseded"
    action: summarize
  # Remove debugging code entirely
  - id: 2
    language: bash
    lines: 5
    description: "debug commands"
    action: remove
```

**Sensitivity terms (for profile-based redaction):**
```yaml
sensitivity:
  terms:
    health:
      - "my anxiety medication"
      - "therapy appointment"
    names:
      - "John Smith"
      - "Acme Corp"
    financial:
      - "$150,000"
```

**Transcription replacement:**
```yaml
transcription:
  replacements:
    - original: "I went to the salmon place and updated the certificates"
      cleaned: |
        I went to the SAML configuration page and updated the certificates.
        The SSO settings needed the new IdP metadata.
```

Note: `original` must be the **exact raw text** as it appears in the conversation (before any cleanup). The script will find this and replace it with `cleaned`.

---

## Code Block Handling

**"Code blocks"** = code, documents, structured content created during conversation:
- Code (scripts, functions, configs)
- Drafted documents (prompts, reference docs, reports)
- Structured outputs (tables, lists, specifications)
- Any substantial content block that's a deliverable

### Actions

| Action | What It Means | In Transcript |
|--------|---------------|---------------|
| `keep` | Include in full transcript | Block appears as-is |
| `summarize` | Replace with description (lite variant only) | `[Code: N lines language - description]` |
| `remove` | Remove entirely | Block removed |
| `extract` | Write to separate artifact file | `[Code extracted to artifacts/filename]` |

### Default Behavior (finished_only)

Review all code blocks and number them by position in conversation:

1. **Identify iteration series** — Same function/document revised multiple times
2. **Keep the final working version** — `action: keep`
3. **Summarize earlier drafts** — `action: summarize`
4. **Remove debug/abandoned code** — `action: remove`

Signs a block should be summarized/removed:
- Followed by "that's not quite right", "let me fix that", "actually..."
- Superseded by a later version
- Contains TODO comments or placeholder code
- Was explicitly abandoned

Signs a block is final to keep:
- Last version in a series
- Followed by "that works", "perfect", confirmation
- No subsequent revisions
- User accepted/used it

---

## Sections to Remove

When user wants parts omitted from the final transcript, identify **start and end anchors**.

Sections typically span multiple messages and represent:
- Debugging tangents that didn't lead anywhere
- False starts on approaches that were abandoned
- Off-topic diversions
- Sensitive content user wants excluded

**Always ask for clarification** if user's description is vague:
> "Can you give me a phrase from where that section starts and where it ends?"

---

## Transcription Replacements

When voice-dictated content needs cleanup that wasn't done inline during the conversation:

1. Copy the **exact raw text** as `original_text` (this is what the script will search for)
2. Provide the cleaned version as `cleaned_text`
3. The script will find the original and replace it

**Important:** `original_text` must match **exactly** what appears in the conversation. Don't clean it up — that's what `cleaned_text` is for.

**Prefix matching:** For long transcriptions, you can use `...` at the end of `original_text` to indicate a prefix match. The script will find the prefix and replace everything until the next message delimiter or section break.

```yaml
# Prefix match example - replaces from "All right so I'm gonna" until next section
transcription_replacements:
  - original_text: "All right so I'm gonna do a quick test here um basically..."
    cleaned_text: |
      All right, so I'm going to do a quick test here. Basically...
```

Use this for:
- Substantial transcription errors not caught during conversation
- Voice dumps that need restructuring
- Content that was "cleaned" in a later message but original is still in transcript

---

## Mid-Conversation Transcriptions

When voice memos are pasted mid-conversation and cleaned up inline (user posts raw transcript, assistant responds with cleaned version), use `mid_conversation_transcriptions` instead of `transcription_replacements`.

### How It Works

1. User pastes raw Siri transcript in a message
2. Assistant responds with cleaned version (often with "Error fixes:" section)
3. At export time, record the raw message's anchor

**In the config:**
```yaml
mid_conversation_transcriptions:
  - raw_anchor: "All right, trying this as a voice memo so I can"
    cleaned_follows: true
```

**`raw_anchor` rules:**
- Copy the **exact first 15-25 words** of the raw transcript message, including punctuation (commas, periods, etc.)
- Must be **unique** — don't use the same anchor twice (the script replaces content on first match)
- Must match what's actually in the conversation — copy-paste, don't retype

### Processing Behavior

The intake script handles these specially:

- **Transcript file:** Raw message replaced with `[Raw transcription removed - cleaned version follows]`
- **Full file:** Both raw and cleaned messages kept for archival

This avoids redundancy in the working transcript while preserving everything in the full record.

### When to Use Each

| Situation | Use |
|-----------|-----|
| Raw transcript cleaned **inline during conversation** | `mid_conversation_transcriptions` |
| Raw transcript found **at export time** (never cleaned) | `transcription_replacements` |
| Minor errors fixed as part of response | Neither — leave as-is |

### Inline Fix Sections Format

When cleaning up voice transcripts mid-conversation, use this consistent format at the end of each cleaned transcript:

```markdown
---

**Error fixes:**
1. "misheard word" → "correct word"
2. "another error" → "correction"

**Language fixes:**
1. Removed filler words throughout
2. Cleaned up false starts and repetitions
```

**IMPORTANT:** Always use `**Error fixes:**` and `**Language fixes:**` exactly as shown (with colon, bold). The intake script will consolidate these into a Transcription Patterns section at the end of the transcript file. Omit a section if empty.

### Collecting Error Notes for Config

Consolidate significant errors from all cleanup sections into `transcription_errors_noted`:

```yaml
transcription_errors_noted:
  - error: "hypovatic" → "hypomanic"
    context: "mood discussion"
  - error: "GPC four" → "GPT-4"
    context: "AI history"
  - error: "esky art" → "ASCII art"
    context: "game development"
```

**Format rules:**
- Always use `error:` field (not `misheard:` or variants)
- Always use `→` arrow (not `->`)
- Keep `context:` brief (2-4 words)
- Only include notable misheard words, not filler removal

These accumulate for improving transcription prompts over time.

---

## Mobile Workflow

Export package is identical on mobile and desktop. The difference is what happens after:

**Desktop:** Copy entire conversation to intake folder. Script processes.

**Mobile:**
- Copy continuation packet if needed for immediate use
- Conversation stays in claude.ai
- Later (on desktop): return to conversation, copy to intake folder

Include a brief note at the end of the export package:

> "Export complete. Use your bookmarklet to copy the conversation, then paste into your intake folder. If on mobile, grab the continuation packet above for your next session."

---

## Transcription Error Tracking

Include any transcription errors caught during the conversation:
```yaml
transcription_errors_noted:
  - error: "salmon" → "SAML"
    context: "auth discussion"
  - error: "bamboo" → "Jira"
    context: "task management"
```

These accumulate across exports and can later be consolidated into the Known Common Mistakes list.

**If no transcription errors were found**, use:
```yaml
transcription_errors_noted: none
```

**Format reminder:** Always use `error:` + `context:` format with `→` arrow for consistency.

---

## Before Producing

1. Review the conversation for any uncleaned voice sections
2. Identify all outputs and determine which to keep (for `finished_only`)
3. Compile list of transcription errors noted throughout
4. Confirm options with user if not already specified
5. Get current date for filename_base

---

## Example Export Package

For a medium-length planning conversation with one debugging tangent and multiple script iterations:

```yaml
=== EXPORT CONFIG ===
filename_base: 2026-01-15-export-system-design
project: planning

outputs: finished_only

sections_to_remove:
  - start_anchor: "let me check if it's a permissions issue"
    end_anchor: "okay that wasn't it, let's try something else"
    reason: "permissions debugging tangent"

outputs_to_remove:
  - start_anchor: "def process_intake_v1("
    end_anchor: "return None  # placeholder"
    reason: "first draft, superseded"
  - start_anchor: "def process_intake_v2("
    start_context: "let me try handling the edge case"
    end_anchor: "raise ValueError"
    reason: "second draft with bug"

transcription_replacements: none

mid_conversation_transcriptions: none

transcription_errors_noted:
  - error: "salmon" -> "SAML"
    context: "auth discussion"

continuation_packet: no
=== END CONFIG ===

## Summary

Designed the new conversation export system for the PKM. Moved from multiple export prompts to a single Export prompt with anchor-based content identification. Established the intake folder workflow where raw conversations get dumped and scripts process them later.

## What Was Discussed

User opened by wanting to redesign how conversation exports work. The previous system had three separate prompts (Archival, Continuation Packet, Transcriber) which was cumbersome...

[...narrative continues...]

## Decisions Made

- **Single export prompt** — Replaces three separate prompts. Options handled via checklist.
- **Anchor-based removal** — Instead of vague descriptions, export provides exact text strings the script can search for.
- **Unified removal format** — Sections, code blocks, and documents all use same start/end anchor pattern.

## Work Products

- Drafted: Prompt - Export.md (v2 with anchor format)

## Open Threads

- Script needs updating to parse new anchor format
- Bookmarklet role detection not working (using UNKNOWN for now)

brief_description: Redesigned export system with anchor-based content identification for deterministic script processing.

---

Export complete. Use your bookmarklet to copy the conversation, then paste into your intake folder. If on mobile, grab the continuation packet above for your next session.
```
