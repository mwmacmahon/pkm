# /project:convert - Convert a file for intake processing

Converts a raw conversation or document into intake-ready format by adding the EXPORT CONFIG block and summary. Use this for files that don't have the config block yet (legacy exports, manual pastes, etc.).

**What it does:** Analyzes the content, cleans up transcription issues, identifies outputs to keep/remove, and generates the YAML config block that `process-intake.py` needs.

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

If you find issues, note them. You'll add them to `transcription_replacements` in the config.

For significant cleanup, show the user what you found:
> "I noticed some likely transcription issues:
> - 'salmon' appears to mean 'SAML' (auth context)
> - There's a run-on paragraph about X that could be restructured
>
> I'll add these as replacements in the config."

---

## Step 3: Review Outputs (if any)

If the file contains code blocks, documents, or structured content:

1. **Identify iteration series** - Same thing revised multiple times?
2. **Determine which are final** - Usually the last version, or one confirmed as working
3. **Note drafts to remove** - Earlier iterations, abandoned attempts, TODO-laden code

Signs something is a **draft to remove**:
- Followed by "that's not quite right", "let me fix", "actually..."
- Superseded by a later version
- Contains TODOs or placeholder code
- Was explicitly abandoned

Signs something is **final to keep**:
- Last version in a series
- Followed by confirmation ("that works", "perfect")
- User accepted/used it

---

## Step 4: Options Checklist

Present to the user:

```
Before I generate the config:

1. Project: planning / work / home?
2. Brief description: (one sentence for the tracker)
3. Outputs:
   - finished_only (default) - remove drafts, keep final versions
   - keep_all - keep everything including drafts
   - omit_all - remove all code/content blocks
4. Sections to remove? (describe any parts to omit entirely)
5. Anything else to note?

Or say "defaults" with a project name and I'll proceed.
```

**If user's description of sections to remove is vague**, ask for specifics:
> "Can you give me a phrase from where that section starts and where it ends?"

---

## Step 5: Generate Config Block

Create the config block with **exact text anchors** for any removals:

```yaml
=== EXPORT CONFIG ===
filename_base: YYYY-MM-DD-topic-slug
project: [project]

outputs: finished_only | keep_all | omit_all

sections_to_remove:
  - start_anchor: "exact text where section begins"
    start_context: "nearby text to disambiguate if needed"
    end_anchor: "exact text where section ends"
    end_context: "nearby text if needed"
    reason: "brief description for placeholder"

outputs_to_remove:
  - start_anchor: "first line of code/content to remove"
    end_anchor: "last line of code/content"
    reason: "draft iteration" | "abandoned attempt" | etc.

transcription_replacements:
  - original_text: "exact messy text AS IT APPEARS"
    cleaned_text: |
      The cleaned up version.
      Can be multiple lines.

transcription_errors_noted:
  - misheard: "wrong" -> actual: "correct" (context: brief)
=== END CONFIG ===
```

### Anchor Guidelines

**Good anchors are:**
- Exact quotes from the file (copy-paste accuracy)
- Unique enough to appear only once, OR disambiguated with `*_context`
- 5-50 words typically

**Use `*_context` when:**
- The anchor text appears multiple times
- Context should be nearby text that makes it unique

---

## Step 6: Generate Summary

**REQUIRED:** You must generate a properly formatted summary section. The intake processor depends on this. Do not skip this step even if the document already has summary-like content.

If the document already has a summary section (e.g., `## Summary`, `## Snapshot`, or similar), you can adapt/move that content into the proper format below. Otherwise, generate a new summary from the document content.

Follow the format from `prompts/Prompt - Export.md`:

```markdown
---
version: 1.0.0
updated: [date from filename_base]
type: history-summary
project: [project]
tags: []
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
```

---

## Step 7: Generate Brief Description

One line for the History Tracker:

```
brief_description: [One sentence capturing purpose and outcome]
```

---

## Step 8: Append to File

Add to the end of the file **in this exact order**:
1. The EXPORT CONFIG block
2. The Summary section (with frontmatter) — **do not skip this**
3. The brief_description line

The summary must appear immediately after the config block. The intake processor extracts this section to create the summary transcript file.

Then tell the user:
> "Config block added. The file is ready for intake processing.
> - If it's not already in an `intake/` folder, move it there
> - Run `/project:intake` to process it"

---

## Notes

- No continuation packets needed (those are for web conversations being continued elsewhere)
- `original_text` in replacements must match **exactly** what's in the file
- The script will search for anchors literally - accuracy matters
