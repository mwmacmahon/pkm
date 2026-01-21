#!/bin/bash
# create-pkm-structure.sh
# Creates the PKM v4 directory structure

# Get the script's directory and go up to pkm root
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PKM_ROOT="$(dirname "$SCRIPT_DIR")"

echo "Creating PKM structure in: $PKM_ROOT"

# Base directories (scripts already exists since we're in it)
mkdir -p "$PKM_ROOT/prompts"
mkdir -p "$PKM_ROOT/docs"

# Project directories - add/remove projects as needed for local copy
PROJECTS="planning work home"

for proj in $PROJECTS; do
    mkdir -p "$PKM_ROOT/projects/$proj/prompts"
    mkdir -p "$PKM_ROOT/projects/$proj/history"
    mkdir -p "$PKM_ROOT/projects/$proj/reference"
    mkdir -p "$PKM_ROOT/projects/$proj/docs"
    mkdir -p "$PKM_ROOT/projects/$proj/outputs"
    mkdir -p "$PKM_ROOT/projects/$proj/intake"
    mkdir -p "$PKM_ROOT/projects/$proj/claude_sync"
done

echo "Created pkm/ structure"
echo "Projects: $PROJECTS"
echo ""
echo "Directory tree:"
find "$PKM_ROOT" -type d | head -40
