#!/usr/bin/env pwsh
# Quick start script for the document processing pipeline
# Run this file to process all documents with one click
# This script lives in pipeline\ and always operates from the project root
# (the folder containing pipeline\, knowledge\, and output\), regardless of
# the directory it is launched from.

$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  Document Processing Pipeline - Quick Start" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

# Check if Python is available
try {
    $pythonVersion = python --version 2>&1
    Write-Host "Found: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "Error: Python is not installed or not in PATH" -ForegroundColor Red
    Write-Host "Please install Python 3.12+ and add it to your PATH" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

# Check if markitdown is installed
try {
    python -c "import markitdown" 2>&1 | Out-Null
} catch {
    Write-Host "Installing dependencies..." -ForegroundColor Yellow
    pip install -r pipeline/requirements.txt
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Error: Failed to install dependencies" -ForegroundColor Red
        Read-Host "Press Enter to exit"
        exit 1
    }
}

Write-Host "Starting pipeline..." -ForegroundColor Yellow
Write-Host ""

# Run the pipeline with all stages
python pipeline/main.py --input knowledge --output output --all

if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "Error: Pipeline failed" -ForegroundColor Red
    Write-Host "Check output/logs/errors.log for details" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host ""
Write-Host "================================================" -ForegroundColor Green
Write-Host "  Pipeline Complete!" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Green
Write-Host ""
Write-Host "Your Claude Skill is ready in: output/claude_skill/" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "1. Open output/claude_skill/SKILL.md" -ForegroundColor White
Write-Host "2. Copy its entire contents" -ForegroundColor White
Write-Host "3. Paste into your Claude conversation" -ForegroundColor White
Write-Host "4. Ask questions about your documents!" -ForegroundColor White
Write-Host ""
Read-Host "Press Enter to exit"
