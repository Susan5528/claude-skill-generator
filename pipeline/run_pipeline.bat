@echo off
REM Quick start script for the document processing pipeline
REM Run this file to process all documents with one click
REM This script lives in pipeline\ and always operates from the project root
REM (the folder containing pipeline\, knowledge\, and output\), regardless of
REM the directory it is launched from.

cd /d "%~dp0.."

echo.
echo ================================================
echo  Document Processing Pipeline - Quick Start
echo ================================================
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed or not in PATH
    echo Please install Python 3.12+ and add it to your PATH
    pause
    exit /b 1
)

REM Check if markitdown is installed
python -c "import markitdown" >nul 2>&1
if errorlevel 1 (
    echo Installing dependencies...
    pip install -r pipeline/requirements.txt
    if errorlevel 1 (
        echo Error: Failed to install dependencies
        pause
        exit /b 1
    )
)

echo Starting pipeline...
echo.

REM Run the pipeline with all stages
python pipeline/main.py --input knowledge --output output --all

if errorlevel 1 (
    echo.
    echo Error: Pipeline failed
    echo Check output/logs/errors.log for details
    pause
    exit /b 1
)

echo.
echo ================================================
echo  Pipeline Complete!
echo ================================================
echo.
echo Your Claude Skill is ready in: output/claude_skill/
echo.
echo Next steps:
echo 1. Open output/claude_skill/SKILL.md
echo 2. Copy its entire contents
echo 3. Paste into your Claude conversation
echo 4. Ask questions about your documents!
echo.
pause
