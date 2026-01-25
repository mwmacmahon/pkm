# Conversation Export

## Purpose

Produce an export package that enables script-based processing of the conversation. The package includes everything needed to create summary + transcript file pairs, handle content removal, and track transcription corrections.

## Philosophy

**"Save everything, process later."** No categorization decisions at export time. User says "done," confirms a few options, gets the export package, copies the whole conversation to their processing folder. Scripts handle the rest.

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

The processor will parse this format. Your job is to provide **anchors** (unique text strings) that the script can search for to identify content to remove or replace.

---

## When User Says "Done"

### Step 1: Options Checklist

Present briefly:

```
Before I produce the export:
- Outputs: keep finished only (default) / keep all / omit all?
- Skip any sections? (default: no)

Or just say "defaults" and I'll proceed.
```

### Step 2: Transcription Scan

Before producing the export package, scan for voice-dictated content:

**Scan for:**
- Already-cleaned transcriptions (look for `**Error fixes:**` sections)
- Uncleaned dictation that needs cleanup NOW

**If you find uncleaned dictation:**
1. Output cleaned version(s) BEFORE the export package
2. Add entries to `transcription_replacements` in the config

**Gate:** Before proceeding, state one of:
- "**Transcription scan:** Found N already-cleaned transcriptions, M needing cleanup now."
- "**Transcription scan:** No voice content found."

### Step 3: Produce Export Package

Output these components in order.

---

## Export Package Components

### 1. Export Config Block

```yaml
=== EXPORT CONFIG ===
filename_base: YYYY-MM-DD-short-topic-slug

outputs: finished_only | keep_all | omit_all

sections_to_remove:
  - start_anchor: "exact text where section begins"
    start_context: "nearby unique text to disambiguate if needed"
    end_anchor: "exact text where section ends"
    end_context: "nearby unique text if needed"
    reason: "brief description for placeholder"

outputs_to_remove:
  - start_anchor: "first line of code/content to remove"
    end_anchor: "last line of code/content"
    reason: "draft iteration of X" | "abandoned attempt" | etc.

transcription_replacements:
  - original_text: "exact messy text AS IT APPEARS in the conversation"
    cleaned_text: |
      The cleaned up version of what was said.

mid_conversation_transcriptions:
  - raw_anchor: "exact first 15-25 words including punctuation"
    cleaned_follows: true

transcription_errors_noted:
  - error: "misheard word" -> "correct word"
    context: "brief context"
=== END CONFIG ===
```

### 2. Summary Section

```markdown
---
version: 1.0.0
updated: [date from filename_base]
type: summary
tags: []
---

## Summary

[2-4 sentences: What was this conversation about? What state is the work in now?]

## What Was Discussed

[Narrative form - the arc of the conversation.]

## Decisions Made

[Bulleted list with reasoning]
- **[Decision]** - [Why]

## Outputs

[List what was created/updated, if anything]

## Open Threads

[Unresolved questions, things to revisit. Omit if none.]
```

### 3. Brief Description

One line for tracking:

```
brief_description: [One sentence capturing the conversation's purpose and outcome]
```

---

## Anchor Format Details

### Choosing Good Anchors

**Good anchors are:**
- Exact quotes from the conversation (copy-paste accuracy)
- Unique enough to appear only once, OR disambiguated with `*_context`
- 5-50 words typically (enough to be unique, not fragile)

**Use `*_context` when:**
- The anchor text appears multiple times
- Context should be text near the anchor (same message or adjacent)

### Examples

**Removing a tangent:**
```yaml
sections_to_remove:
  - start_anchor: "let me try checking the permissions"
    end_anchor: "okay, that wasn't the issue"
    reason: "permissions debugging tangent"
```

**Removing a draft code block:**
```yaml
outputs_to_remove:
  - start_anchor: "def broken_attempt():"
    end_anchor: "return None  # TODO fix this"
    reason: "abandoned draft"
```

**Transcription replacement:**
```yaml
transcription_replacements:
  - original_text: "I went to the salmon place"
    cleaned_text: "I went to the SAML configuration page"
```

---

## Outputs Handling

| Option | What It Means |
|--------|---------------|
| `finished_only` (default) | Keep only final versions. Remove drafts/iterations. |
| `keep_all` | Keep everything including drafts. |
| `omit_all` | Remove all code/content blocks. |

For `finished_only`: identify iteration series, keep final working version, add anchors for others to `outputs_to_remove`.

---

## Mid-Conversation Transcriptions

When voice memos are pasted mid-conversation and cleaned up inline:

```yaml
mid_conversation_transcriptions:
  - raw_anchor: "All right, trying this as a voice memo so I can"
    cleaned_follows: true
```

**`raw_anchor` rules:**
- Copy exact first 15-25 words of the raw transcript message
- Must be unique
- Must match exactly what's in the conversation

---

## Inline Fix Sections Format

When cleaning up voice transcripts, use this format:

```markdown
---

**Error fixes:**
1. "misheard word" → "correct word"

**Language fixes:**
1. Removed filler words throughout
```

---

## Before Producing

1. Review conversation for uncleaned voice sections
2. Identify all outputs and determine which to keep
3. Compile transcription errors noted throughout
4. Confirm options with user if not already specified

---

## End Note

After producing the export:

> "Export complete. Use your bookmarklet to copy the conversation, then paste into your processing folder."
