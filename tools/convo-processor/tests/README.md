# convo-processor Test Suite

Tests for the conversation export processing pipeline.

## Running Tests

```bash
# Run all tests (works with or without pytest)
python tests/run_tests.py

# Run with verbose output
python tests/run_tests.py -v

# Run specific test module
python tests/run_tests.py test_parsing
python tests/run_tests.py test_canonicalize
python tests/run_tests.py test_variants

# Run with pytest (if installed)
python -m pytest tests/ -v
```

## Test Modules

| Module | Tests | Description |
|--------|-------|-------------|
| `test_parsing.py` | 7 | Message parsing, config extraction, YAML-like parsing |
| `test_canonicalize.py` | 16 | Step 1: raw → canonical conversion |
| `test_variants.py` | 24 | Step 2: canonical → transcript/lite/summary |

**Total: 47 tests**

## What's Tested

### Parsing (`test_parsing.py`)
- Message delimiter parsing (`=== MESSAGE N | ROLE ===`)
- UI artifact removal (timestamps, "Show more", etc.)
- Config block extraction (single and multiple)
- YAML-like block parsing
- v1 ExportConfig construction

### Canonicalize (`test_canonicalize.py`)
- **UI artifact cleaning** - timestamps, "Show more", thinking summaries, step counts
- **Transcription corrections** - voice mishearings like "lamb da" → "Lambda"
- Config version detection (v1 vs v2)
- v1 → v2 config migration
- v2 config parsing (title, slug, sections_remove, code_blocks, etc.)
- Frontmatter generation
- Backmatter extraction (summary, continuation)
- Full canonicalize pipeline with fixtures

### Variants (`test_variants.py`)
- **Section removal** - anchor-based removal with replacement markers
- **Lite-specific removal** - sections_lite_remove for transcript-lite
- **Code block processing** - keep/summarize/remove actions
- Canonical file parsing (frontmatter + content + backmatter)
- Fuzzy anchor matching (case-insensitive, normalized)
- Variant generation options
- Full variant pipeline with fixtures

## Fixtures

Test fixtures in `tests/fixtures/` represent realistic conversation exports.

**See `fixtures/FIXTURES.md` for detailed documentation on creating and maintaining fixtures.**

```
fixtures/
├── 001-ui-artifacts/           # Timestamps, "Show more", thinking summaries
│   ├── input.md
│   └── expected-canonical.md
├── 002-section-removal/        # sections_remove and sections_lite_remove
│   ├── input.md                # Has a sports tangent to remove
│   └── expected-canonical.md
├── 003-transcription-corrections/  # Voice transcription mishearings
│   ├── input.md                # "lamb da", "salmon", "chat gpt", etc.
│   └── expected-canonical.md
├── 004-code-blocks/            # Code block actions (keep/summarize/remove)
│   ├── input.md                # Multiple Python code blocks
│   └── expected-canonical.md
├── 005-full-export/            # Complex realistic export
│   ├── input.md                # UI artifacts + sections + code + corrections
│   └── expected-canonical.md
└── 006-v1-migration/           # v1 config format → v2
    ├── input.md                # filename_base, sections_to_remove
    └── expected-canonical.md
```

### What Each Fixture Tests

| Fixture | Primary Tests |
|---------|--------------|
| 001-ui-artifacts | Timestamp removal, "Show more", thinking summaries, step counts |
| 002-section-removal | Anchor-based section removal, lite-specific sections |
| 003-transcription-corrections | Voice mishearing fixes (Lambda, EC2, SAML, ChatGPT) |
| 004-code-blocks | Code block processing actions |
| 005-full-export | Full pipeline with all features combined |
| 006-v1-migration | Legacy config format migration |

## Debug Mode: Full Pipeline Visibility

### Generate Debug Outputs for All Fixtures

```bash
# Generate outputs for all fixtures
python tests/generate_debug_outputs.py

# Generate for specific fixture
python tests/generate_debug_outputs.py 001-ui-artifacts

# Clean and regenerate
python tests/generate_debug_outputs.py --clean
```

Output goes to `tests/debug-output/` (gitignored):
```
debug-output/
├── 001-ui-artifacts/
│   ├── 00-input.md               # Original input
│   ├── 01-canonical.md           # After canonicalize
│   ├── 02-transcript.md          # Full transcript variant
│   ├── 03-transcript-lite.md     # Lite variant
│   ├── 04-summary.md             # Summary variant
│   ├── expected-canonical.md     # For comparison
│   └── pipeline.log              # Processing details
├── 002-section-removal/
│   └── ...
└── ...
```

### Debug with run_tests.py

```bash
# Run debug pipeline on a fixture
python tests/run_tests.py --debug 002-section-removal

# Run on any input file
python tests/run_tests.py --debug-file path/to/input.md

# Specify output directory
python tests/run_tests.py --debug 001-ui-artifacts --debug-output /tmp/test-output
```

## Adding Tests

### Simple test (no fixtures)

```python
def test_something():
    """Description of what's being tested."""
    result = function_under_test(input_data)
    assert result == expected_value
```

### Fixture-based test

```python
def test_with_fixture():
    """Test using a fixture directory."""
    fixture = FIXTURES_DIR / "001-ui-artifacts"
    input_path = fixture / "input.md"

    if not input_path.exists():
        print("  (skipping - fixture not found)")
        return

    corrections = load_corrections(TOOL_ROOT / "config" / "corrections.yaml")
    canonical, config, backmatter = canonicalize(input_path, corrections=corrections)

    # Verify key behaviors
    assert "4:02 PM" not in canonical, "Timestamps should be removed"
    assert "Python script" in canonical, "Content should be preserved"
```

### Adding a new fixture

1. Create directory: `fixtures/NNN-description/`
2. Add `input.md` with realistic raw export content including:
   - Message delimiters (`=== MESSAGE N | ROLE ===`)
   - UI artifacts (timestamps, "Show more", etc.)
   - CONFIG block with relevant fields
   - Summary and Continuation backmatter
3. Add `expected-canonical.md` with expected output
4. Write tests that reference the fixture

## Test Design Philosophy

- **Realistic fixtures**: Based on actual conversation export patterns
- **Feature coverage**: Each fixture targets specific features
- **No pytest required**: Tests run standalone via `run_tests.py`
- **Pytest compatible**: Same tests work with pytest for richer output
- **Debug-friendly**: `generate_debug_outputs.py` shows full pipeline
- **Self-documenting**: Each test has a docstring explaining what it tests
