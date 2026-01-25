# /project:convert - Convert a file for intake processing

Converts a raw conversation or document into intake-ready format by adding the EXPORT CONFIG block and summary. Use this for files that don't have the config block yet (legacy exports, manual pastes, etc.).

**What it does:** Analyzes the content, cleans up transcription issues, identifies outputs to keep/remove, and generates the v2 YAML config block that `convo-processor` needs.

## Usage

```
/project:convert path/to/file.md
/project:convert                   # prompts for file path
```

---

## Step 1: Read and Analyze

1. Get the file path from the argument, or ask:
   > "Which file do you want to prepare for intake?"

2. Read the entire file

3. Analyze what you're working with:
   - Is it a conversation transcript? An artifact? Notes? A document?
   - Are there code blocks or structured outputs?
   - Does it look voice-dictated? (run-on sentences, unusual phrasing, potential mishearings)
   - How long/complex is it?
   - Is there sensitive content? (health, personal, financial info)

---

## Step 2: Transcription Cleanup Pass

Scan the content for dictation issues. Look for:

**Mishearings:**
- Technical terms rendered phonetically (salmon → SAML, cue → queue, etc.)
- Product/company names as regular words
- Homophones used incorrectly

**Dictation artifacts:**
- Filler words: "um", "uh", "like", "you know", "so basically"
- Repeated words or false starts
- Run-on sentences that should be broken up
- Punctuation spoken literally ("period", "comma", "new line")

**Structure issues:**
- Wall-of-text paragraphs that should be split
- Lists spoken as run-on prose
- Missing paragraph breaks between topics

If you find issues, note them. You'll add them to `transcription.corrections` in the config or use the global corrections file.

For significant cleanup, show the user what you found:
> "I noticed some likely transcription issues:
> - 'salmon' appears to mean 'SAML' (auth context)
> - There's a run-on paragraph about X that could be restructured
>
> I'll add these as corrections in the config."

---

## Step 3: Review Code Blocks (if any)

If the file contains code blocks:

1. **Number each block** - by position in the file (1, 2, 3...)
2. **Identify the language** - python, bash, yaml, etc.
3. **Determine action**:
   - `keep` - Include in transcript as-is
   - `summarize` - Replace with description (for lite variant)
   - `remove` - Remove entirely
   - `extract` - Extract to separate artifact file

Signs a code block should be **summarized/removed**:
- Followed by "that's not quite right", "let me fix", "actually..."
- Superseded by a later version
- Contains TODOs or placeholder code

Signs a code block should be **kept**:
- Last version in a series
- Followed by confirmation ("that works", "perfect")
- User accepted/used it

---

## Step 4: Options Checklist

Present to the user:

```
Before I generate the config:

1. Title: (descriptive name for this conversation)
2. Scope: work / home / personal / meta?
3. Brief description: (one sentence for the tracker)
4. Sensitivity:
   - Any health-related content?
   - Personal/private details?
   - Names to redact for work scope?
   - Financial information?
5. Sections to remove? (describe any parts to omit entirely)
6. Anything else to note?

Or say "defaults" with a scope and I'll proceed.
```

**If user's description of sections to remove is vague**, ask for specifics:
> "Can you give me a phrase from where that section starts and where it ends?"

---

## Step 5: Generate v2 Config Block

Create the config block with **exact text anchors** for any removals:

```yaml
=== EXPORT CONFIG ===
```yaml
title: "Descriptive Title for Conversation"
slug: YYYY-MM-DD-topic-slug
date: YYYY-MM-DD
source: claude-projects
tags: [scope, internal]

sections_remove:
  - start: "exact text where section begins"
    end: "exact text where section ends"
    description: "brief reason for removal"
    replacement: "[Section removed: reason]"

sections_lite_remove:
  - start: "text marking start of verbose section"
    end: "text marking end"
    description: "for lite variant only"

code_blocks:
  - id: 1
    language: python
    lines: 25
    description: main implementation
    action: keep
  - id: 2
    language: python
    lines: 15
    description: draft attempt
    action: summarize

# Only if sensitive content present:
sensitivity:
  terms:
    health:
      - specific term to redact
    personal:
      - private detail
    names:
      - Person Name
    financial:
      - $amount or account info
```
=== END CONFIG ===
```

### v2 Format Notes

| v2 Field | Purpose |
|----------|---------|
| `title` | Human-readable title |
| `slug` | YYYY-MM-DD-topic-slug format |
| `date` | Conversation date |
| `source` | Usually `claude-projects` |
| `tags` | Scope + sensitivity tags |
| `sections_remove` | Anchor-based removal (all variants) |
| `sections_lite_remove` | Removal for lite variant only |
| `code_blocks` | How to handle each code block |
| `sensitivity` | Terms to redact per category |

### Anchor Guidelines

**Good anchors are:**
- Exact quotes from the file (copy-paste accuracy)
- Unique enough to appear only once
- 5-50 words typically

---

## Step 6: Generate Summary

**REQUIRED:** You must generate a properly formatted summary section. The processor depends on this.

Follow the format from `prompts/Prompt - Export.md`:

```markdown
---

## Summary

[2-4 sentences: What is this about? What state is the work in?]

## What Was Discussed

[Narrative form - the arc of the content. What was proposed, considered, decided.
Scale to substance: brief content = 2-3 paragraphs, complex session = 10+.]

## Decisions Made

[Bulleted list with reasoning, if applicable]
- **[Decision]** — [Why]

## Outputs

[List what was created/updated, if any]

## Open Threads

[Unresolved questions, things to revisit. Omit if none.]

## Continuation Context

[What would be helpful context if continuing this work later]
```

---

## Step 7: Append to File

Add to the end of the file **in this exact order**:
1. The EXPORT CONFIG block (with code fences)
2. A separator (`---`)
3. The Summary section

Then tell the user:
> "v2 config block added. The file is ready for intake processing.
> - If it's not already in an `intake/` folder, move it there
> - Run `/project:intake` to process it with convo-processor"

---

## v1 vs v2 Format

If you encounter a file with v1 format (`filename_base`, `sections_to_remove`), convo-processor will auto-convert it. But for new files, always use v2 format.

| v1 (legacy) | v2 (current) |
|-------------|--------------|
| `filename_base` | `title` + `slug` |
| `project` | `tags: [scope]` |
| `sections_to_remove` | `sections_remove` |
| `outputs_to_remove` | `code_blocks` with actions |
| (none) | `sensitivity` for redaction |

---

## Notes

- No continuation packets needed (those are for web conversations being continued elsewhere)
- Anchors in `start`/`end` must match **exactly** what's in the file
- The script will search for anchors literally - accuracy matters
- For voice memos, consider using `tools/convo-processor/config/corrections.yaml` for common mishearings
