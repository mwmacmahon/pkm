#!/usr/bin/env python3
"""
Generate debug outputs for all test fixtures.

Usage:
    python tests/generate_debug_outputs.py              # Generate for all fixtures
    python tests/generate_debug_outputs.py 001-ui-artifacts  # Specific fixture
    python tests/generate_debug_outputs.py --clean      # Remove existing outputs first

This creates a debug-output/ directory (gitignored) with full pipeline visibility
for each fixture, making it easy to inspect what the pipeline actually produces.
"""

import argparse
import shutil
import sys
from pathlib import Path

TESTS_DIR = Path(__file__).parent.resolve()
TOOL_ROOT = TESTS_DIR.parent
FIXTURES_DIR = TESTS_DIR / "fixtures"
OUTPUT_DIR = TESTS_DIR / "debug-output"

# Add tool root to path for imports
sys.path.insert(0, str(TOOL_ROOT))


def get_fixtures():
    """Get all fixture directories."""
    return sorted([d for d in FIXTURES_DIR.iterdir() if d.is_dir()])


def generate_for_fixture(fixture_dir: Path, output_base: Path):
    """Run the full pipeline on a single fixture."""
    from src.canonicalize import canonicalize, load_corrections
    from src.variants import generate_variants
    import logging

    input_path = fixture_dir / "input.md"
    if not input_path.exists():
        print(f"  Skipping {fixture_dir.name} - no input.md")
        return False

    output_dir = output_base / fixture_dir.name
    output_dir.mkdir(parents=True, exist_ok=True)

    # Set up logging
    log_path = output_dir / "pipeline.log"

    # Clear any existing handlers
    logging.root.handlers = []
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s [%(levelname)s] %(message)s',
        handlers=[
            logging.FileHandler(log_path, mode='w'),
        ]
    )
    logger = logging.getLogger(f"debug-{fixture_dir.name}")

    print(f"\n  Processing {fixture_dir.name}...")

    # Step 0: Copy input
    input_copy = output_dir / "00-input.md"
    input_copy.write_text(input_path.read_text())

    # Load corrections
    corrections_path = TOOL_ROOT / "config" / "corrections.yaml"
    corrections = []
    if corrections_path.exists():
        corrections = load_corrections(corrections_path)

    # Step 1: Canonicalize
    try:
        canonical_content, config, backmatter = canonicalize(
            input_path,
            corrections=corrections,
            logger=logger
        )
        canonical_path = output_dir / "01-canonical.md"
        canonical_path.write_text(canonical_content)
        print(f"    ✓ Canonicalize: {config.title or config.slug}")
        print(f"      Corrections applied: {len(config.transcription_fixes_applied)}")
    except Exception as e:
        print(f"    ✗ Canonicalize failed: {e}")
        return False

    # Step 2: Generate variants
    try:
        result = generate_variants(canonical_path, logger=logger)

        if result.transcript:
            transcript_path = output_dir / "02-transcript.md"
            transcript_path.write_text(result.transcript)
            print(f"    ✓ Transcript generated")

        if result.transcript_lite:
            lite_path = output_dir / "03-transcript-lite.md"
            lite_path.write_text(result.transcript_lite)
            print(f"    ✓ Transcript-lite generated")

        if result.summary:
            summary_path = output_dir / "04-summary.md"
            summary_path.write_text(result.summary)
            print(f"    ✓ Summary generated")
        else:
            print(f"    - No summary in backmatter")

    except Exception as e:
        print(f"    ✗ Variants failed: {e}")
        return False

    # Copy expected canonical for comparison
    expected_path = fixture_dir / "expected-canonical.md"
    if expected_path.exists():
        expected_copy = output_dir / "expected-canonical.md"
        expected_copy.write_text(expected_path.read_text())

    return True


def main():
    parser = argparse.ArgumentParser(
        description="Generate debug outputs for test fixtures",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python tests/generate_debug_outputs.py
  python tests/generate_debug_outputs.py 002-section-removal
  python tests/generate_debug_outputs.py --clean
"""
    )
    parser.add_argument("fixture", nargs="?",
                        help="Specific fixture to generate (e.g., 001-ui-artifacts)")
    parser.add_argument("--clean", action="store_true",
                        help="Remove existing outputs before generating")

    args = parser.parse_args()

    if args.clean and OUTPUT_DIR.exists():
        print(f"Cleaning {OUTPUT_DIR}...")
        shutil.rmtree(OUTPUT_DIR)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("Generating Debug Outputs")
    print("=" * 60)
    print(f"Output directory: {OUTPUT_DIR}")

    if args.fixture:
        fixture_dir = FIXTURES_DIR / args.fixture
        if not fixture_dir.exists():
            print(f"Fixture not found: {fixture_dir}")
            available = [d.name for d in get_fixtures()]
            print(f"Available: {available}")
            return 1
        fixtures = [fixture_dir]
    else:
        fixtures = get_fixtures()

    success_count = 0
    fail_count = 0

    for fixture_dir in fixtures:
        if generate_for_fixture(fixture_dir, OUTPUT_DIR):
            success_count += 1
        else:
            fail_count += 1

    print("\n" + "=" * 60)
    print(f"Complete: {success_count} succeeded, {fail_count} failed")
    print("=" * 60)
    print(f"\nOutputs in: {OUTPUT_DIR}")
    print("\nEach fixture directory contains:")
    print("  00-input.md           - Original input")
    print("  01-canonical.md       - After canonicalize")
    print("  02-transcript.md      - Full transcript variant")
    print("  03-transcript-lite.md - Lite transcript variant")
    print("  04-summary.md         - Summary variant")
    print("  expected-canonical.md - Expected output (for comparison)")
    print("  pipeline.log          - Processing log")

    return 0 if fail_count == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
