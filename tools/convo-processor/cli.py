#!/usr/bin/env python3
"""
convo-processor CLI

Standalone command-line interface for processing Claude conversation exports.

Usage:
    python cli.py process input.md --output ./output/
    python cli.py process input.md --dry-run
    python cli.py parse input.md  # Just extract and show config

Examples:
    # Process a single export
    python cli.py process conversation.md --output ./processed/

    # Dry run to see what would be done
    python cli.py process conversation.md --dry-run --verbose

    # Just parse and display the config block
    python cli.py parse conversation.md
"""

import argparse
import logging
import sys
from pathlib import Path

# Add the convo-processor directory to path so 'src' can be imported as a package
TOOL_ROOT = Path(__file__).parent.resolve()
sys.path.insert(0, str(TOOL_ROOT))

from src.parsing import (
    parse_messages,
    clean_all_messages,
    extract_config_block,
    parse_config_block,
    parse_config_block_auto,
    extract_brief_description,
)
from src.content import (
    remove_by_anchors,
    apply_replacement,
    apply_mid_conversation_markers,
    extract_summary_section,
    extract_raw_transcript,
    extract_full_transcript,
    truncate_at_export_config,
    renumber_messages_one_indexed,
    consolidate_transcription_fixes,
    add_transcript_references,
)
from src.output import (
    generate_frontmatter,
    write_output,
)
from src.canonicalize import (
    canonicalize,
    load_corrections,
    canonicalize_from_content,
)
from src.variants import (
    generate_variants,
    VariantOptions,
)


def setup_logging(verbose: bool) -> logging.Logger:
    """Configure logging based on verbosity level."""
    logger = logging.getLogger("convo-processor")
    logger.setLevel(logging.DEBUG if verbose else logging.INFO)
    logger.handlers = []

    handler = logging.StreamHandler()
    if verbose:
        formatter = logging.Formatter('%(asctime)s [%(levelname)s] %(message)s', datefmt='%H:%M:%S')
    else:
        formatter = logging.Formatter('%(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)

    return logger


def cmd_parse(args):
    """Parse and display the config block from a file."""
    logger = setup_logging(args.verbose)

    input_path = Path(args.input)
    if not input_path.exists():
        logger.error(f"Input file not found: {input_path}")
        return 1

    content = input_path.read_text(encoding='utf-8')

    try:
        config_block = extract_config_block(content)
    except Exception as e:
        logger.error(f"Error extracting config: {e}")
        return 1

    if not config_block:
        logger.error("No EXPORT CONFIG block found in file")
        return 1

    config = parse_config_block(config_block)

    print(f"\n{'=' * 60}")
    print("EXPORT CONFIG")
    print('=' * 60)
    print(f"filename_base: {config.filename_base}")
    print(f"project: {config.project}")
    print(f"outputs: {config.outputs}")
    print(f"sections_to_remove: {len(config.sections_to_remove)}")
    print(f"outputs_to_remove: {len(config.outputs_to_remove)}")
    print(f"transcription_replacements: {len(config.transcription_replacements)}")
    print(f"mid_conversation_transcriptions: {len(config.mid_conversation_transcriptions)}")
    print(f"continuation_packet: {config.continuation_packet}")

    if args.verbose:
        print(f"\nRaw config block:\n{config_block}")

    return 0


def cmd_process(args):
    """Process a conversation export file."""
    logger = setup_logging(args.verbose)

    input_path = Path(args.input)
    if not input_path.exists():
        logger.error(f"Input file not found: {input_path}")
        return 1

    logger.info(f"Processing: {input_path}")

    content = input_path.read_text(encoding='utf-8')

    # Extract config
    try:
        config_block = extract_config_block(content)
    except Exception as e:
        logger.error(f"Error extracting config: {e}")
        return 1

    if not config_block:
        logger.error("No EXPORT CONFIG block found in file")
        return 1

    config = parse_config_block(config_block)

    if not config.brief_description:
        config.brief_description = extract_brief_description(content)

    logger.info(f"  Config: filename_base={config.filename_base}")
    logger.info(f"  Sections to remove: {len(config.sections_to_remove)}")
    logger.info(f"  Outputs to remove: {len(config.outputs_to_remove)}")
    logger.info(f"  Transcription replacements: {len(config.transcription_replacements)}")

    # Parse messages
    messages = parse_messages(content)

    # Check format
    has_message_delimiters = not (len(messages) == 1 and messages[0].role == "UNKNOWN")

    if has_message_delimiters:
        logger.info(f"  Parsed {len(messages)} messages")
        messages = clean_all_messages(messages)
        full_content = extract_full_transcript(messages, config)
    else:
        logger.info(f"  Pre-formatted content (no message delimiters)")
        full_content = extract_raw_transcript(content)

    # Track metrics
    sections_removed = 0
    outputs_removed = 0
    replacements_applied = 0

    # Apply sections_to_remove
    for spec in config.sections_to_remove:
        logger.info(f"  Removing section: {spec.reason or spec.start_anchor[:30]}...")
        full_content, removed = remove_by_anchors(full_content, spec, logger)
        if removed:
            sections_removed += 1

    # Apply outputs_to_remove
    for spec in config.outputs_to_remove:
        logger.info(f"  Removing output: {spec.reason or spec.start_anchor[:30]}...")
        full_content, removed = remove_by_anchors(full_content, spec, logger)
        if removed:
            outputs_removed += 1

    # Apply transcription_replacements
    for spec in config.transcription_replacements:
        search_preview = (spec.original_text or spec.find_anchor)[:30]
        logger.info(f"  Applying replacement: {search_preview}...")
        full_content, replaced = apply_replacement(full_content, spec, logger)
        if replaced:
            replacements_applied += 1

    # Extract summary
    summary_content = extract_summary_section(content)
    if not summary_content:
        logger.warning("  No summary section found - creating minimal summary")
        summary_content = f"# {config.filename_base}\n\nNo summary section found in export."

    # Create transcript content
    if has_message_delimiters:
        transcript_content = truncate_at_export_config(full_content)
        transcript_content += "\n\n---\n\n## End of Transcript"

        if config.mid_conversation_transcriptions:
            logger.info(f"  Mid-conversation transcriptions to mark: {len(config.mid_conversation_transcriptions)}")
            transcript_content, marked_count = apply_mid_conversation_markers(
                transcript_content, config.mid_conversation_transcriptions, logger
            )
            if marked_count > 0:
                logger.info(f"  Marked {marked_count} raw transcript(s) for removal")

        full_content = renumber_messages_one_indexed(full_content)
        transcript_content = renumber_messages_one_indexed(transcript_content)
        transcript_content = consolidate_transcription_fixes(transcript_content, logger)
    else:
        transcript_content = full_content + "\n\n---\n\n## End of Transcript"
        transcript_content = consolidate_transcription_fixes(transcript_content, logger)

    # Add frontmatter
    if not summary_content.strip().startswith('---'):
        summary_content = generate_frontmatter('summary', config.project, config.filename_base) + summary_content

    transcript_content = generate_frontmatter('transcript', config.project, config.filename_base) + transcript_content
    raw_content = generate_frontmatter('raw', config.project, config.filename_base) + full_content

    # Add transcript reference to summary
    transcript_filename = f"Transcript - {config.filename_base}.md"
    summary_content = add_transcript_references(summary_content, [transcript_filename])

    # Write outputs
    if args.output:
        output_dir = Path(args.output)

        summary_path = output_dir / f"Transcript-Summary - {config.filename_base}.md"
        transcript_path = output_dir / f"Transcript - {config.filename_base}.md"
        raw_path = output_dir / f"Raw - {config.filename_base}.md"

        write_output(summary_content, summary_path, args.dry_run, logger)
        write_output(transcript_content, transcript_path, args.dry_run, logger)
        write_output(raw_content, raw_path, args.dry_run, logger)

    # Report metrics
    print(f"\n{'=' * 60}")
    print("Processing Complete")
    print('=' * 60)
    print(f"  Messages: {len(messages)}")
    print(f"  Sections removed: {sections_removed}")
    print(f"  Outputs removed: {outputs_removed}")
    print(f"  Replacements applied: {replacements_applied}")

    if args.output:
        print(f"\n  Output directory: {args.output}")

    return 0


def cmd_canonicalize(args):
    """
    Step 1: Canonicalize a raw export into canonical format.

    This creates a canonical file with:
    - Rich v2 frontmatter
    - Transcription corrections applied
    - Backmatter preserved

    Section removal happens in Step 2 (variants).
    """
    logger = setup_logging(args.verbose)

    input_path = Path(args.input)
    if not input_path.exists():
        logger.error(f"Input file not found: {input_path}")
        return 1

    logger.info(f"Canonicalizing: {input_path}")

    # Load corrections if specified
    corrections = []
    if args.corrections:
        corrections_path = Path(args.corrections)
        if corrections_path.exists():
            corrections = load_corrections(corrections_path)
            logger.info(f"Loaded {len(corrections)} transcription corrections")
        else:
            logger.warning(f"Corrections file not found: {corrections_path}")

    # Also check for default corrections file
    default_corrections = TOOL_ROOT / 'config' / 'corrections.yaml'
    if default_corrections.exists() and not args.corrections:
        default_corr = load_corrections(default_corrections)
        corrections.extend(default_corr)
        if default_corr:
            logger.info(f"Loaded {len(default_corr)} default corrections")

    try:
        canonical_content, config, backmatter = canonicalize(
            input_path,
            corrections=corrections,
            logger=logger
        )
    except ValueError as e:
        logger.error(str(e))
        return 1
    except Exception as e:
        logger.error(f"Error during canonicalization: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1

    # Determine output path
    if args.output:
        output_dir = Path(args.output)
        output_dir.mkdir(parents=True, exist_ok=True)

        # Generate filename from slug
        filename = f"canonical-{config.slug}.md"
        output_path = output_dir / filename

        if args.dry_run:
            logger.info(f"WOULD WRITE: {output_path}")
            print(f"\n{'=' * 60}")
            print("CANONICAL OUTPUT (first 2000 chars)")
            print('=' * 60)
            print(canonical_content[:2000])
            if len(canonical_content) > 2000:
                print(f"... ({len(canonical_content) - 2000} more chars)")
        else:
            output_path.write_text(canonical_content, encoding='utf-8')
            logger.info(f"Wrote: {output_path}")
    else:
        # No output specified, print to stdout
        print(canonical_content)

    # Report
    if args.output and not args.dry_run:
        print(f"\n{'=' * 60}")
        print("Canonicalization Complete")
        print('=' * 60)
        print(f"  Title: {config.title}")
        print(f"  Slug: {config.slug}")
        print(f"  Date: {config.date}")
        print(f"  Tags: {config.tags}")
        print(f"  Corrections applied: {len(config.transcription_fixes_applied)}")
        print(f"  Sections to remove: {len(config.sections_remove)}")
        print(f"  Has summary: {'Yes' if backmatter.summary else 'No'}")
        print(f"  Has continuation: {'Yes' if backmatter.continuation else 'No'}")
        print(f"\n  Output: {output_path}")

    return 0


def cmd_variants(args):
    """
    Step 2: Generate variants from a canonical file.

    Creates:
    - transcript.md: Main content with sections_remove applied
    - transcript-lite.md: Content with sections_lite_remove + code_blocks processed
    - summary.md: Summary from backmatter
    """
    logger = setup_logging(args.verbose)

    input_path = Path(args.input)
    if not input_path.exists():
        logger.error(f"Canonical file not found: {input_path}")
        return 1

    logger.info(f"Generating variants from: {input_path}")

    # Configure what to generate
    redact_categories = []
    if hasattr(args, 'redact') and args.redact:
        redact_categories = [c.strip() for c in args.redact.split(',') if c.strip()]
        logger.info(f"Redacting categories: {redact_categories}")

    # Set output_dir for artifact extraction
    output_dir = Path(args.output) if args.output else None

    options = VariantOptions(
        generate_transcript=not args.no_transcript,
        generate_lite=not args.no_lite,
        generate_summary=not args.no_summary,
        redact_categories=redact_categories,
        output_dir=output_dir,
    )

    try:
        result = generate_variants(input_path, options, logger)
    except ValueError as e:
        logger.error(str(e))
        return 1
    except Exception as e:
        logger.error(f"Error generating variants: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1

    # Determine output
    if args.output:
        output_dir = Path(args.output)
        output_dir.mkdir(parents=True, exist_ok=True)

        # Generate filenames from slug
        slug = result.config.slug if result.config else input_path.stem.replace('canonical-', '')

        files_written = []

        if result.transcript:
            transcript_path = output_dir / f"transcript-{slug}.md"
            if args.dry_run:
                logger.info(f"WOULD WRITE: {transcript_path}")
            else:
                transcript_path.write_text(result.transcript, encoding='utf-8')
                files_written.append(transcript_path)
                logger.info(f"Wrote: {transcript_path}")

        if result.transcript_lite:
            lite_path = output_dir / f"transcript-lite-{slug}.md"
            if args.dry_run:
                logger.info(f"WOULD WRITE: {lite_path}")
            else:
                lite_path.write_text(result.transcript_lite, encoding='utf-8')
                files_written.append(lite_path)
                logger.info(f"Wrote: {lite_path}")

        if result.summary:
            summary_path = output_dir / f"summary-{slug}.md"
            if args.dry_run:
                logger.info(f"WOULD WRITE: {summary_path}")
            else:
                summary_path.write_text(result.summary, encoding='utf-8')
                files_written.append(summary_path)
                logger.info(f"Wrote: {summary_path}")

        # Report
        if not args.dry_run:
            print(f"\n{'=' * 60}")
            print("Variant Generation Complete")
            print('=' * 60)
            print(f"  Source: {input_path}")
            print(f"  Output directory: {output_dir}")
            print(f"  Files written: {len(files_written)}")
            for f in files_written:
                print(f"    - {f.name}")

    else:
        # No output specified - print to stdout
        if result.transcript:
            print("=== TRANSCRIPT ===")
            print(result.transcript[:2000])
            if len(result.transcript) > 2000:
                print(f"... ({len(result.transcript) - 2000} more chars)")

    return 0


def main():
    parser = argparse.ArgumentParser(
        description="Process Claude conversation exports",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Commands:
  canonicalize  Step 1: Create canonical file with v2 frontmatter
  variants      Step 2: Generate transcript, lite, summary from canonical file
  process       Combined: canonicalize + variants (legacy v1 pipeline)
  parse         Debug: Parse and display config block

Examples:
  # Step 1: Canonicalize a raw export
  python cli.py canonicalize export.md -o output/

  # Step 1 with custom corrections
  python cli.py canonicalize export.md -o output/ --corrections my-corrections.yaml

  # Step 2: Generate variants from canonical file
  python cli.py variants output/canonical-2026-01-24-topic.md -o output/

  # Dry run to see output without writing
  python cli.py canonicalize export.md -o output/ --dry-run

  # Legacy v1 processing (transcript/summary/raw)
  python cli.py process export.md -o output/
"""
    )

    subparsers = parser.add_subparsers(dest='command', help='Commands')

    # Canonicalize command (Step 1)
    canon_parser = subparsers.add_parser(
        'canonicalize',
        help='Step 1: Create canonical file with v2 frontmatter'
    )
    canon_parser.add_argument('input', help='Input file path')
    canon_parser.add_argument('-o', '--output', help='Output directory')
    canon_parser.add_argument('--corrections', help='Path to corrections YAML file')
    canon_parser.add_argument('-n', '--dry-run', action='store_true', help='Show what would be done')
    canon_parser.add_argument('-v', '--verbose', action='store_true', help='Verbose output')

    # Variants command (Step 2)
    variants_parser = subparsers.add_parser(
        'variants',
        help='Step 2: Generate transcript, lite, summary from canonical file'
    )
    variants_parser.add_argument('input', help='Canonical file path')
    variants_parser.add_argument('-o', '--output', help='Output directory')
    variants_parser.add_argument('-n', '--dry-run', action='store_true', help='Show what would be done')
    variants_parser.add_argument('-v', '--verbose', action='store_true', help='Verbose output')
    variants_parser.add_argument('--no-transcript', action='store_true', help='Skip transcript generation')
    variants_parser.add_argument('--no-lite', action='store_true', help='Skip transcript-lite generation')
    variants_parser.add_argument('--no-summary', action='store_true', help='Skip summary generation')
    variants_parser.add_argument('--redact', help='Comma-separated categories to redact (e.g., health,personal,names)')

    # Parse command (debug)
    parse_parser = subparsers.add_parser('parse', help='Parse and display config block')
    parse_parser.add_argument('input', help='Input file path')
    parse_parser.add_argument('-v', '--verbose', action='store_true', help='Verbose output')

    # Process command (legacy v1)
    process_parser = subparsers.add_parser('process', help='Process a conversation export (legacy v1)')
    process_parser.add_argument('input', help='Input file path')
    process_parser.add_argument('-o', '--output', help='Output directory')
    process_parser.add_argument('-n', '--dry-run', action='store_true', help='Show what would be done')
    process_parser.add_argument('-v', '--verbose', action='store_true', help='Verbose output')

    args = parser.parse_args()

    if args.command == 'canonicalize':
        return cmd_canonicalize(args)
    elif args.command == 'variants':
        return cmd_variants(args)
    elif args.command == 'parse':
        return cmd_parse(args)
    elif args.command == 'process':
        return cmd_process(args)
    else:
        parser.print_help()
        return 1


if __name__ == '__main__':
    sys.exit(main())
