# convo-processor Continuation Packet

Last updated: 2026-01-24

## Current State

### Complete

**Phase 2: Canonicalize (Step 1)**
- v2 schema models in `src/models.py`
- v1/v2 parsing with auto-detection in `src/parsing.py`
- Canonicalize logic in `src/canonicalize.py`
- CLI command: `python cli.py canonicalize input.md -o output/`
- 85 transcription corrections in `config/corrections.yaml`

**Phase 3: Variants (Step 2)**
- Variant generation in `src/variants.py`
- CLI command: `python cli.py variants canonical.md -o output/`
- Outputs: transcript.md, transcript-lite.md, summary.md

**Testing & Documentation**
- 34 tests passing (test_parsing, test_canonicalize, test_variants)
- `tests/run_tests.py` - unified runner with `--debug` mode
- `DEVELOPMENT.md` - architecture guide
- `tests/README.md` - testing documentation

### Pipeline Flow

```
Raw Export → canonicalize → Canonical File → variants → Outputs
                ↓                               ↓
         corrections.yaml              transcript.md
                                       transcript-lite.md
                                       summary.md
```

---

## Next Steps

### 1. Path B: AI-Assisted Analysis (Optional Enhancement)

Add `--analyze` flag for AI-assisted canonicalization:

```bash
python cli.py canonicalize raw.md --analyze
```

**What it would do:**
1. Apply manual corrections first (clean up known issues)
2. Call AI API to analyze and suggest:
   - Title/slug from content
   - Sections to remove (tangents, redundant content)
   - Additional transcription corrections (novel mishearings)
   - Sensitivity detection (PII, names, health info)
3. Present suggestions for approval
4. Apply approved suggestions
5. Record ALL corrections in frontmatter

**Implementation location:** `src/analyze.py` (new) or integrate into `src/canonicalize.py`

**Considerations:**
- Requires API key management
- Could use local LLM for privacy
- Interactive approval flow vs batch mode

### 2. PKM Integration

Connect convo-processor to the main PKM intake workflow:

**Option A: Call from scripts/process-intake.py**
```python
from tools.convo_processor import canonicalize, generate_variants
```

**Option B: Standalone with PKM paths**
```bash
python cli.py canonicalize ~/pkm/intake/export.md -o ~/pkm/reference/captured/2026-01/
```

**Tasks:**
- [ ] Add output path templates matching PKM structure
- [ ] Add `--pkm-mode` flag that uses PKM conventions
- [ ] Handle mining queue copy to `knowledge-capture/`

### 3. Sensitivity Redaction

The `Sensitivity` model exists but isn't applied yet:

```yaml
sensitivity:
  key: my-key
  terms:
    health: [condition1, medication2]
    names: [PersonA, PersonB]
  sections:
    - start: "private discussion"
      end: "back to work"
      tags: [personal]
```

**Tasks:**
- [ ] Implement `apply_sensitivity_redaction()` in variants.py
- [ ] Add `--redact` flag to variants command
- [ ] Generate redacted variant alongside others

### 4. Code Block Extraction

The `extract` action for code blocks is stubbed but not implemented:

```yaml
code_blocks:
  - id: 1
    action: extract
    artifact_path: artifacts/script.py
```

**Tasks:**
- [ ] Implement extraction to separate files
- [ ] Update variant generation to reference extracted artifacts
- [ ] Add artifact manifest to output

### 5. Multi-File/Continuation Support

Handle conversations that span multiple exports:

**Tasks:**
- [ ] Detect continuation packets
- [ ] Link related transcripts
- [ ] Merge or cross-reference summaries

---

## Files Reference

| File | Purpose |
|------|---------|
| `cli.py` | CLI entry point |
| `src/models.py` | Data structures (CanonicalConfig, etc.) |
| `src/parsing.py` | Config extraction and parsing |
| `src/canonicalize.py` | Step 1: raw → canonical |
| `src/variants.py` | Step 2: canonical → outputs |
| `src/content.py` | Content transforms (v1 legacy) |
| `config/corrections.yaml` | Transcription fixes |
| `DEVELOPMENT.md` | Architecture guide |
| `tests/run_tests.py` | Test runner with debug mode |

---

## Quick Commands

```bash
# Run tests
python tests/run_tests.py

# Debug pipeline on fixture
python tests/run_tests.py --debug 001-simple-v2

# Full pipeline
python cli.py canonicalize input.md -o /tmp/out
python cli.py variants /tmp/out/canonical-*.md -o /tmp/out

# Dry run
python cli.py canonicalize input.md -o /tmp/out -n -v
```
