#!/usr/bin/env python3
"""
process-intake.py

Processes PKM intake files containing EXPORT CONFIG blocks.
Parses structured chat exports (=== MESSAGE N | ROLE ===) and applies
anchor-based removals and replacements.

Usage:
    python process-intake.py [--dry-run] [--verbose] [--force] [--project PROJECT]

Environment:
    ANTHROPIC_API_KEY    Optional, for future Haiku API calls if needed
"""

import argparse
import logging
import re
import sys
from pathlib import Path
from typing import Optional

# Load .env file if present
try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent.parent / ".env")
except ImportError:
    pass  # python-dotenv not installed, rely on environment

# Import from helpers modules
from helpers.config import PKM_ROOT, PROJECTS
from helpers.models import ProcessingMetrics, ProcessingResult
from helpers.discovery import discover_intake_files, is_new_format_file, check_git_status
from helpers.parsing import (
    parse_messages,
    clean_all_messages,
    extract_config_block,
    extract_all_config_blocks,
    parse_config_block,
    validate_config,
    extract_brief_description,
    check_for_truncated_export,
)
from helpers.content import (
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
from helpers.tracker import generate_frontmatter
from helpers.output import write_output_file, move_to_processed, copy_to_mining_queue


# =============================================================================
# Logging Setup
# =============================================================================

def setup_logging(verbose: bool) -> logging.Logger:
    """Configure logging based on verbosity level."""
    logger = logging.getLogger("process_intake")
    logger.setLevel(logging.DEBUG if verbose else logging.INFO)

    # Clear existing handlers
    logger.handlers = []

    handler = logging.StreamHandler()
    if verbose:
        formatter = logging.Formatter('%(asctime)s [%(levelname)s] %(message)s', datefmt='%H:%M:%S')
    else:
        formatter = logging.Formatter('%(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)

    return logger


# =============================================================================
# Main Processing
# =============================================================================

def prompt_user_confirmation(
    file_path: Path,
    metrics: ProcessingMetrics,
    summary_path: Optional[Path],
    full_path: Optional[Path],
    pkm_root: Path,
    logger: logging.Logger
) -> str:
    """Display metrics and prompt for confirmation."""
    print("\n" + "=" * 60)
    print(f"PROCESSING COMPLETE: {file_path.name}")
    print("=" * 60)
    print(f"\nMetrics:")
    print(f"  Input lines:          {metrics.input_lines:,}")
    print(f"  Input messages:       {metrics.input_messages}")
    print(f"  Summary output lines: {metrics.summary_lines:,}")
    print(f"  Full output lines:    {metrics.full_lines:,}")
    print(f"  Sections removed:     {metrics.sections_removed}")
    print(f"  Outputs removed:      {metrics.outputs_removed}")
    print(f"  Replacements applied: {metrics.replacements_applied}")

    if summary_path:
        print(f"\nCreated: {summary_path.relative_to(pkm_root)}")
    if full_path:
        print(f"Created: {full_path.relative_to(pkm_root)}")

    print("\n" + "-" * 60)
    print("Options:")
    print("  [Enter]  Continue to next file")
    print("  revert   Restore original file, delete outputs")
    print("  quit     Stop processing (keep current results)")
    print("-" * 60)

    try:
        response = input(">>> ").strip().lower()
    except (KeyboardInterrupt, EOFError):
        return "quit"

    if response == "revert":
        return "revert"
    elif response in ["quit", "q"]:
        return "quit"
    else:
        return "continue"


def revert_processing(
    original_path: Path,
    original_content: str,
    summary_path: Optional[Path],
    transcript_path: Optional[Path],
    full_path: Optional[Path],
    logger: logging.Logger
) -> None:
    """Revert processing."""
    try:
        original_path.write_text(original_content, encoding='utf-8')
        logger.info(f"  Restored: {original_path.name}")
    except Exception as e:
        logger.error(f"  Failed to restore {original_path.name}: {e}")

    for path in [summary_path, transcript_path, full_path]:
        if path and path.exists():
            try:
                path.unlink()
                logger.info(f"  Deleted: {path.name}")
            except Exception as e:
                logger.error(f"  Failed to delete {path.name}: {e}")


def process_single_config(
    file_path: Path,
    content: str,
    original_content: str,
    config,
    metrics: ProcessingMetrics,
    pkm_root: Path,
    dry_run: bool,
    interactive: bool,
    logger: logging.Logger,
    is_source_project: bool = True
) -> ProcessingResult:
    """
    Process a single export config from a file.

    This handles the core processing logic for one config, used both for
    single-config files and split exports with multiple configs.

    Args:
        is_source_project: If True, write raw files. For split exports, only the
                          source project (where the intake file lives) gets raw files.
    """
    # Extract project-specific summary section for split exports
    # Look for "## Summary (ProjectName)" pattern
    project_title = config.project.title()
    summary_pattern = rf'## Summary \({project_title}\)\s*\n(---\n.*?---\n)?(.*?)(?=\n---\n|\nbrief_description|\Z)'
    summary_match = re.search(summary_pattern, content, re.DOTALL)

    if summary_match:
        # Found project-specific summary
        frontmatter = summary_match.group(1) or ''
        summary_body = summary_match.group(2).strip()
        summary_content = frontmatter + summary_body
    else:
        # Fall back to generic ## Summary section
        summary_content = extract_summary_section(content)

    if not summary_content:
        logger.warning("  No summary section found - creating minimal summary")
        summary_content = f"# {config.filename_base}\n\nNo summary section found in export."

    # Extract project-specific brief_description
    brief_pattern = rf'brief_description \({project_title}\):\s*(.+?)(?:\n|$)'
    brief_match = re.search(brief_pattern, content)
    if brief_match:
        config.brief_description = brief_match.group(1).strip()
    elif not config.brief_description:
        config.brief_description = extract_brief_description(content)

    # Parse messages
    messages = parse_messages(content)

    # Check if this is structured message format or raw/pre-formatted content
    has_message_delimiters = not (len(messages) == 1 and messages[0].role == "UNKNOWN")

    if has_message_delimiters:
        messages = clean_all_messages(messages)
        full_content = extract_full_transcript(messages, config)
    else:
        full_content = extract_raw_transcript(content)

    # Apply sections_to_remove
    for spec in config.sections_to_remove:
        logger.info(f"  Removing section: {spec.reason or spec.start_anchor[:30]}...")
        full_content, removed = remove_by_anchors(full_content, spec, logger)
        if removed:
            metrics.sections_removed += 1

    # Apply outputs_to_remove
    for spec in config.outputs_to_remove:
        logger.info(f"  Removing output: {spec.reason or spec.start_anchor[:30]}...")
        full_content, removed = remove_by_anchors(full_content, spec, logger)
        if removed:
            metrics.outputs_removed += 1

    # Apply transcription_replacements
    for spec in config.transcription_replacements:
        search_preview = (spec.original_text or spec.find_anchor)[:30]
        logger.info(f"  Applying replacement: {search_preview}...")
        full_content, replaced = apply_replacement(full_content, spec, logger)
        if replaced:
            metrics.replacements_applied += 1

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
                logger.info(f"  Marked {marked_count} raw transcript(s) for removal in transcript file")

        full_content = renumber_messages_one_indexed(full_content)
        transcript_content = renumber_messages_one_indexed(transcript_content)
        transcript_content = consolidate_transcription_fixes(transcript_content, logger)
    else:
        transcript_content = full_content + "\n\n---\n\n## End of Transcript"
        transcript_content = consolidate_transcription_fixes(transcript_content, logger)

    # Add YAML frontmatter
    if not summary_content.strip().startswith('---'):
        summary_content = generate_frontmatter(
            'reference-summary', config.project, config.filename_base
        ) + summary_content

    transcript_content = generate_frontmatter(
        'reference-transcript', config.project, config.filename_base
    ) + transcript_content

    # Add transcript reference to summary
    transcript_filename = f"Transcript - {config.filename_base}.md"
    summary_content = add_transcript_references(summary_content, [transcript_filename])

    # Write output files
    summary_path = write_output_file(
        config.project, config.filename_base, "summary",
        summary_content, pkm_root, dry_run, logger
    )

    # Write transcript to reference/transcripts/standard/
    transcript_path = write_output_file(
        config.project, config.filename_base, "transcript",
        transcript_content, pkm_root, dry_run, logger
    )

    # Copy transcript to knowledge-capture/ (mining queue)
    copy_to_mining_queue(
        config.project, config.filename_base, transcript_content,
        pkm_root, dry_run, logger
    )

    # Only write raw files to source project (for split exports, raw stays with original)
    raw_path = None
    if is_source_project:
        raw_content = generate_frontmatter(
            'reference-raw', config.project, config.filename_base
        ) + full_content
        raw_path = write_output_file(
            config.project, config.filename_base, "raw",
            raw_content, pkm_root, dry_run, logger
        )

    return ProcessingResult(
        success=True,
        input_file=file_path,
        summary_file=summary_path,
        full_file=raw_path,
        metrics=metrics
    )


def process_file(
    file_path: Path,
    pkm_root: Path,
    dry_run: bool,
    interactive: bool,
    logger: logging.Logger
) -> ProcessingResult:
    """Process a single intake file."""
    rel_path = file_path.relative_to(pkm_root)
    logger.info(f"\n[Processing] {rel_path}")

    metrics = ProcessingMetrics()

    # Read file
    try:
        content = file_path.read_text(encoding='utf-8')
        original_content = content
        metrics.input_lines = len(content.split('\n'))
    except Exception as e:
        return ProcessingResult(
            success=False,
            input_file=file_path,
            error=f"Failed to read file: {e}"
        )

    # Check format
    if not is_new_format_file(content):
        return ProcessingResult(
            success=False,
            input_file=file_path,
            skipped_reason="legacy format (no EXPORT CONFIG block)"
        )

    # Check for truncated export (has EXPORT CONFIG but no END CONFIG)
    truncation_error = check_for_truncated_export(content)
    if truncation_error:
        return ProcessingResult(
            success=False,
            input_file=file_path,
            error=truncation_error
        )

    # Extract all config blocks (supports split exports)
    config_blocks = extract_all_config_blocks(content)
    if not config_blocks:
        return ProcessingResult(
            success=False,
            input_file=file_path,
            error="Could not extract EXPORT CONFIG block"
        )

    # If multiple configs, process each separately
    if len(config_blocks) > 1:
        logger.info(f"  Found {len(config_blocks)} export configs (split export)")

        # Determine source project from intake path (e.g., projects/personal/intake/ -> personal)
        source_project = None
        for part in file_path.parts:
            if part in PROJECTS:
                source_project = part
                break

        results = []
        for i, config_block in enumerate(config_blocks):
            config = parse_config_block(config_block)
            is_source = (config.project == source_project)
            logger.info(f"  Processing config {i+1}/{len(config_blocks)}: project={config.project}" +
                       (" (source - includes raw)" if is_source else " (no raw)"))
            result = process_single_config(
                file_path, content, original_content, config, metrics,
                pkm_root, dry_run, interactive, logger,
                is_source_project=is_source
            )
            results.append(result)

        # Move original to processed if all succeeded
        all_succeeded = all(r.success for r in results)
        if all_succeeded and not dry_run:
            move_to_processed(file_path, dry_run, logger)

        # Return combined result
        return ProcessingResult(
            success=all_succeeded,
            input_file=file_path,
            metrics=metrics,
            error="; ".join(r.error for r in results if r.error) or None
        )

    # Single config - proceed normally
    config_block = config_blocks[0]

    config = parse_config_block(config_block)

    if not config.brief_description:
        config.brief_description = extract_brief_description(content)

    errors = validate_config(config)
    if errors:
        return ProcessingResult(
            success=False,
            input_file=file_path,
            error=f"Config validation errors: {', '.join(errors)}"
        )

    logger.info(f"  Config: project={config.project}, outputs={config.outputs}")
    logger.info(f"  Sections to remove: {len(config.sections_to_remove)}")
    logger.info(f"  Outputs to remove: {len(config.outputs_to_remove)}")
    logger.info(f"  Transcription replacements: {len(config.transcription_replacements)}")

    # Parse messages
    messages = parse_messages(content)
    metrics.input_messages = len(messages)

    # Check if this is structured message format or raw/pre-formatted content
    # If we get a single UNKNOWN message, there were no === MESSAGE N | ROLE === delimiters
    has_message_delimiters = not (len(messages) == 1 and messages[0].role == "UNKNOWN")

    if has_message_delimiters:
        logger.info(f"  Parsed {len(messages)} messages")
        # Clean messages
        messages = clean_all_messages(messages)
        # Build full transcript from messages
        full_content = extract_full_transcript(messages, config)
    else:
        logger.info(f"  Pre-formatted content (no message delimiters)")
        # For pre-formatted files, use the raw content before the config block
        full_content = extract_raw_transcript(content)

    # Apply sections_to_remove
    for spec in config.sections_to_remove:
        logger.info(f"  Removing section: {spec.reason or spec.start_anchor[:30]}...")
        full_content, removed = remove_by_anchors(full_content, spec, logger)
        if removed:
            metrics.sections_removed += 1

    # Apply outputs_to_remove
    for spec in config.outputs_to_remove:
        logger.info(f"  Removing output: {spec.reason or spec.start_anchor[:30]}...")
        full_content, removed = remove_by_anchors(full_content, spec, logger)
        if removed:
            metrics.outputs_removed += 1

    # Apply transcription_replacements
    for spec in config.transcription_replacements:
        search_preview = (spec.original_text or spec.find_anchor)[:30]
        logger.info(f"  Applying replacement: {search_preview}...")
        full_content, replaced = apply_replacement(full_content, spec, logger)
        if replaced:
            metrics.replacements_applied += 1

    # Extract summary (from export config section)
    summary_content = extract_summary_section(content)
    if not summary_content:
        logger.warning("  No summary section found - creating minimal summary")
        summary_content = f"# {config.filename_base}\n\nNo summary section found in export."

    # Create transcript content
    if has_message_delimiters:
        # For structured messages: truncate at export config and renumber
        transcript_content = truncate_at_export_config(full_content)
        transcript_content += "\n\n---\n\n## End of Transcript"

        # Apply mid-conversation transcription markers to transcript only
        # (removes raw transcripts when cleaned version follows, keeps both in full)
        if config.mid_conversation_transcriptions:
            logger.info(f"  Mid-conversation transcriptions to mark: {len(config.mid_conversation_transcriptions)}")
            transcript_content, marked_count = apply_mid_conversation_markers(
                transcript_content, config.mid_conversation_transcriptions, logger
            )
            if marked_count > 0:
                logger.info(f"  Marked {marked_count} raw transcript(s) for removal in transcript file")

        # Convert 0-indexed message numbers to 1-indexed for readability
        full_content = renumber_messages_one_indexed(full_content)
        transcript_content = renumber_messages_one_indexed(transcript_content)

        # Consolidate transcription fixes into a summary section at the end
        transcript_content = consolidate_transcription_fixes(transcript_content, logger)
    else:
        # For pre-formatted content: full_content is already truncated by extract_raw_transcript
        # Just use it as-is for the transcript
        transcript_content = full_content + "\n\n---\n\n## End of Transcript"

        # Consolidate transcription fixes for pre-formatted content too
        transcript_content = consolidate_transcription_fixes(transcript_content, logger)

    # Add YAML frontmatter to output files
    # Summary may already have frontmatter from the export, check first
    if not summary_content.strip().startswith('---'):
        summary_content = generate_frontmatter(
            'reference-summary', config.project, config.filename_base
        ) + summary_content

    # Transcript and raw always need frontmatter added
    transcript_content = generate_frontmatter(
        'reference-transcript', config.project, config.filename_base
    ) + transcript_content

    raw_content = generate_frontmatter(
        'reference-raw', config.project, config.filename_base
    ) + full_content

    # Add transcript reference to summary
    transcript_filename = f"Transcript - {config.filename_base}.md"
    summary_content = add_transcript_references(summary_content, [transcript_filename])

    metrics.summary_lines = len(summary_content.split('\n'))
    metrics.full_lines = len(raw_content.split('\n'))

    # Write output files
    summary_path = write_output_file(
        config.project, config.filename_base, "summary",
        summary_content, pkm_root, dry_run, logger
    )

    # Write transcript to reference/transcripts/standard/
    transcript_path = write_output_file(
        config.project, config.filename_base, "transcript",
        transcript_content, pkm_root, dry_run, logger
    )

    # Copy transcript to knowledge-capture/ (mining queue)
    copy_to_mining_queue(
        config.project, config.filename_base, transcript_content,
        pkm_root, dry_run, logger
    )

    raw_path = write_output_file(
        config.project, config.filename_base, "raw",
        raw_content, pkm_root, dry_run, logger
    )

    # Move original to processed/
    if summary_path and transcript_path and raw_path:
        move_to_processed(file_path, dry_run, logger)
    elif dry_run:
        move_to_processed(file_path, dry_run, logger)

    # Interactive confirmation
    output_files = [p for p in [summary_path, transcript_path, raw_path] if p]
    if interactive and not dry_run and output_files:
        action = prompt_user_confirmation(
            file_path, metrics, summary_path, raw_path, pkm_root, logger
        )

        if action == "revert":
            revert_processing(file_path, original_content, summary_path, transcript_path, raw_path, logger)
            return ProcessingResult(
                success=False,
                input_file=file_path,
                skipped_reason="reverted by user",
                metrics=metrics
            )
        elif action == "quit":
            result = ProcessingResult(
                success=True,
                input_file=file_path,
                summary_file=summary_path,
                full_file=raw_path,
                metrics=metrics
            )
            result.error = "QUIT_REQUESTED"
            return result

    return ProcessingResult(
        success=True,
        input_file=file_path,
        summary_file=summary_path,
        full_file=raw_path,
        metrics=metrics
    )


def main():
    parser = argparse.ArgumentParser(
        description="Process PKM intake files with EXPORT CONFIG blocks",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python process-intake.py                    # Process all committed files
  python process-intake.py --dry-run          # Show what would happen
  python process-intake.py --force            # Include uncommitted files
  python process-intake.py --verbose          # Detailed logging
  python process-intake.py --project planning # Only process planning project
  python process-intake.py -y                 # Skip interactive prompts
        """
    )

    parser.add_argument("--dry-run", "-n", action="store_true",
                        help="Show what would be done without making changes")
    parser.add_argument("--force", "-f", action="store_true",
                        help="Process uncommitted files")
    parser.add_argument("--verbose", "-v", action="store_true",
                        help="Enable detailed logging")
    parser.add_argument("--project", "-p", choices=PROJECTS,
                        help="Process only specified project")
    parser.add_argument("--auto", "-y", action="store_true",
                        help="Skip interactive confirmation")

    args = parser.parse_args()

    logger = setup_logging(args.verbose)

    from datetime import datetime
    logger.info(f"PKM Intake Processor - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    if args.dry_run:
        logger.info("DRY RUN - no changes will be made\n")

    # Discover files
    logger.info("Discovering intake files...")
    files = discover_intake_files(PKM_ROOT, PROJECTS, args.project)
    logger.info(f"  Found {len(files)} file(s)")

    if not files:
        logger.info("\nNo intake files found.")
        return 0

    # Filter by git status
    logger.info("\nChecking git status...")
    files_to_process = []
    skipped_uncommitted = []

    for file in files:
        is_committed, status = check_git_status(file, PKM_ROOT, logger)
        rel_path = file.relative_to(PKM_ROOT)

        if is_committed or args.force:
            files_to_process.append(file)
            if args.verbose:
                logger.debug(f"  OK ({status}): {rel_path}")
        else:
            skipped_uncommitted.append((file, status))
            logger.info(f"  SKIP ({status}): {rel_path}")

    if not files_to_process:
        logger.info("\nNo files to process after git check.")
        if skipped_uncommitted:
            logger.info(f"Use --force to process {len(skipped_uncommitted)} uncommitted file(s)")
        return 0

    # Process files
    logger.info(f"\nProcessing {len(files_to_process)} file(s)...")

    results = []
    quit_requested = False
    for file in files_to_process:
        result = process_file(file, PKM_ROOT, args.dry_run, not args.auto, logger)
        results.append(result)

        if result.error == "QUIT_REQUESTED":
            result.error = None
            quit_requested = True
            logger.info("\nUser requested to stop processing.")
            break

    # Summary
    successful = [r for r in results if r.success]
    failed = [r for r in results if not r.success and not r.skipped_reason]
    skipped_legacy = [r for r in results if r.skipped_reason]

    logger.info("\n" + "=" * 60)
    logger.info(f"Summary: {len(successful)} processed, {len(skipped_legacy)} skipped (legacy), "
                f"{len(skipped_uncommitted)} skipped (uncommitted), {len(failed)} errors")

    if failed:
        logger.info("\nErrors:")
        for r in failed:
            rel_path = r.input_file.relative_to(PKM_ROOT)
            logger.info(f"  {rel_path}: {r.error}")

    if skipped_legacy:
        logger.info("\nSkipped (legacy format - no EXPORT CONFIG block):")
        for r in skipped_legacy:
            rel_path = r.input_file.relative_to(PKM_ROOT)
            logger.info(f"  {rel_path}")

    if skipped_uncommitted and not args.force:
        logger.info(f"\nNote: {len(skipped_uncommitted)} file(s) skipped due to uncommitted changes.")
        logger.info("Use --force to process them anyway.")

    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
