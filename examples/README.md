# PKM Examples

This directory contains sample files to demonstrate the PKM system workflow.

## Files

- `raw-export-sample.md` — Sample conversation export with CONFIG block
- `canonical-sample.md` — Canonicalized output from convo-processor

## Workflow

1. Export conversation using the Export prompt → generates file like `raw-export-sample.md`
2. Run `python tools/convo-processor/cli.py process raw-export-sample.md -o output/`
3. Result looks like `canonical-sample.md` with summary.md and transcript-lite.md variants
