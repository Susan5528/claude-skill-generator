#!/bin/bash
# Quick start script for the document processing pipeline
# Run this file to process all documents with one click
# This script lives in pipeline/ and always operates from the project root
# (the folder containing pipeline/, knowledge/, and output/), regardless of
# the directory it is launched from.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
cd "$PROJECT_ROOT" || exit 1

echo ""
echo "================================================"
echo "  Document Processing Pipeline - Quick Start"
echo "================================================"
echo ""

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    if ! command -v python &> /dev/null; then
        echo "Error: Python is not installed or not in PATH"
        echo "Please install Python 3.12+ and add it to your PATH"
        read -p "Press Enter to exit"
        exit 1
    fi
    PYTHON_CMD="python"
else
    PYTHON_CMD="python3"
fi

echo "Found: $($PYTHON_CMD --version)"

# Check if markitdown is installed
if ! $PYTHON_CMD -c "import markitdown" 2>/dev/null; then
    echo "Installing dependencies..."
    pip install -r pipeline/requirements.txt
    if [ $? -ne 0 ]; then
        echo "Error: Failed to install dependencies"
        read -p "Press Enter to exit"
        exit 1
    fi
fi

echo "Starting pipeline..."
echo ""

# Run the pipeline with all stages
$PYTHON_CMD pipeline/main.py --input knowledge --output output --all

if [ $? -ne 0 ]; then
    echo ""
    echo "Error: Pipeline failed"
    echo "Check output/logs/errors.log for details"
    read -p "Press Enter to exit"
    exit 1
fi

echo ""
echo "================================================"
echo "  Pipeline Complete!"
echo "================================================"
echo ""
echo "Your Claude Skill is ready in: output/claude_skill/"
echo ""
echo "Next steps:"
echo "1. Open output/claude_skill/SKILL.md"
echo "2. Copy its entire contents"
echo "3. Paste into your Claude conversation"
echo "4. Ask questions about your documents!"
echo ""
read -p "Press Enter to exit"
