# Document Processing Pipeline for Claude Skills

A production-quality Python pipeline that converts a folder of PDF and DOCX documents into a clean, structured Markdown knowledge base optimized for Claude AI Skills.

## Features

✅ **Automatic Document Conversion** - Convert PDF, DOCX, PPTX, XLSX, and more to Markdown using MarkItDown

✅ **Intelligent Cleaning** - Remove noise, OCR artifacts, page numbers, excessive blank lines, and formatting debris

✅ **Smart Structuring** - Automatically organize content into semantic sections (Summary, Topics, Rules, Definitions, Procedures, FAQs, Examples)

✅ **Knowledge Indexing** - Generate comprehensive indexes with metadata, keywords, and summaries

✅ **Claude Skill Building** - Create production-ready skill folders with proper documentation and guidelines

✅ **Production Quality** - Type hints, error handling, logging, modular architecture, PEP 8 compliant

✅ **Flexible CLI** - Simple command-line interface with multiple processing stages

## Quick Start

### 1. Prerequisites

- Python 3.12+
- The `knowledge/` folder with your documents already populated

### 2. Installation

```bash
# Install dependencies
pip install -r requirements.txt
```

### 3. Basic Usage

```bash
# Convert everything
python main.py --all

# Run individual stages
python main.py --convert
python main.py --clean
python main.py --structure
python main.py --index
python main.py --skill
```

### 4. Output

The pipeline creates the following structure:

```
project/
├── knowledge/              (your source documents)
├── markdown/               (raw Markdown from documents)
├── clean_markdown/         (cleaned Markdown)
├── structured/             (structured for LLM consumption)
├── claude_skill/           (ready-to-use Claude Skill)
│   ├── SKILL.md           (Skill definition)
│   ├── INDEX.md           (Document index)
│   ├── README.md          (Usage guide)
│   └── knowledge/         (Structured documents)
├── logs/
│   ├── conversion.log
│   ├── errors.log
│   └── pipeline.log
├── knowledge_index.md      (Markdown index)
└── knowledge_index.json    (JSON index)
```

## CLI Options

```bash
python main.py --help

# Run all stages
python main.py --all

# Run specific stages
python main.py --convert --clean --structure

# Force overwrite all files
python main.py --all --force

# Run without skipping existing files
python main.py --all --no-skip

# Change input/output locations
python main.py --input ./docs --output ./output --all

# Adjust logging level
python main.py --all --log-level DEBUG

# Load configuration from file
python main.py --config ./config.json
```

## Configuration

### Programmatic Configuration

```python
from config import PipelineConfig

config = PipelineConfig(
    input_folder="knowledge",
    output_base=".",
    force_overwrite=False,
    skip_existing=True,
    log_level="INFO"
)

# Create output directories
config.create_output_directories()

# Save configuration
config.save_to_file("config.json")
```

### Configuration File (config.json)

```json
{
  "input_folder": "knowledge",
  "output_base": ".",
  "markdown_folder": "markdown",
  "clean_markdown_folder": "clean_markdown",
  "structured_folder": "structured",
  "claude_skill_folder": "claude_skill",
  "logs_folder": "logs",
  "supported_extensions": [".pdf", ".docx", ".doc", ".pptx", ".xlsx", ".xls", ".txt"],
  "force_overwrite": false,
  "skip_existing": true,
  "log_level": "INFO"
}
```

## Pipeline Stages

### Stage 1: Conversion
Convert all supported documents to Markdown using MarkItDown.

- Preserves folder structure
- Skips files already converted (unless source is newer)
- Handles errors gracefully
- Displays progress

**Input:** `knowledge/`
**Output:** `markdown/`

### Stage 2: Cleaning
Remove document noise and optimize for LLM consumption.

- Removes OCR artifacts
- Eliminates page numbers and headers/footers
- Normalizes headers
- Reduces excessive blank lines
- Removes decorative separators
- Cleans whitespace

**Input:** `markdown/`
**Output:** `clean_markdown/`

### Stage 3: Structuring
Organize cleaned Markdown into semantic sections.

Each document gets:
- **Summary** - Brief overview
- **Main Topics** - Extracted from headers
- **Important Rules** - Extracted from content
- **Definitions** - Term definitions found in content
- **Procedures** - Step-by-step instructions
- **FAQs** - Question and answer sections
- **Examples** - Code blocks and examples
- **Full Content** - Original Markdown preserved

**Input:** `clean_markdown/`
**Output:** `structured/`

### Stage 4: Indexing
Generate comprehensive knowledge index with metadata.

Creates:
- `knowledge_index.md` - Human-readable index
- `knowledge_index.json` - Programmatic access

Each entry includes:
- Document title and source
- Topics and keywords
- Reading time estimate
- Word count
- Summary

**Input:** `structured/`
**Output:** `knowledge_index.md`, `knowledge_index.json`

### Stage 5: Claude Skill Building
Create production-ready Claude Skill folder.

Generates:
- `SKILL.md` - Comprehensive skill definition
- `INDEX.md` - Document index (copy of knowledge_index.md)
- `README.md` - Usage guide
- `knowledge/` - All structured documents
- `index.json` - Machine-readable index

**Input:** `structured/`
**Output:** `claude_skill/`

## Module Architecture

### config.py
Configuration management with dataclass-based settings, file persistence, and validation.

### logger.py
Centralized logging with separate handlers for conversions, errors, and general info.

### converter.py
Document conversion using MarkItDown with recursive folder traversal and smart skipping.

### cleaner.py
Markdown cleaning with multiple passes for OCR artifacts, page markers, headers, and whitespace.

### structurer.py
Automatic document structuring with semantic section extraction.

### indexer.py
Index generation with metadata extraction and keyword analysis.

### skill_builder.py
Claude Skill generation with proper documentation and guidelines.

### main.py
Command-line interface with argument parsing and orchestration.

## Logging

The pipeline creates detailed logs:

**conversion.log** - All successful conversions and processing steps
**errors.log** - All errors encountered during processing
**pipeline.log** - General information and process flow

Each log entry includes timestamp, level, component, and message.

## Error Handling

The pipeline is designed to continue processing even when individual files fail:

- Document conversion failures are logged and skipped
- Markdown cleaning continues on error
- Structuring continues even if some files fail
- Global statistics report success and failure counts

Check `logs/errors.log` for details on any failures.

## Production Quality Standards

✅ **Type Hints** - Full type annotations throughout
✅ **Dataclasses** - Used for configuration and data structures
✅ **Modular Design** - Each stage is a separate, reusable module
✅ **Comments** - Only where useful, not over-documented
✅ **PEP 8** - Follows Python style guidelines
✅ **DRY Principle** - No duplicated code
✅ **Exception Handling** - Proper error handling throughout
✅ **Separation of Concerns** - Clear responsibility boundaries

## Customization

### Modify Supported Extensions

```python
config.supported_extensions = {".pdf", ".docx", ".txt"}
```

### Adjust Cleaning Behavior

Edit the `MarkdownCleaner` class in `cleaner.py` to add or modify cleaning rules.

### Customize Structuring

Edit the extraction methods in `structurer.py` to adjust how sections are identified and extracted.

### Modify Skill Guidelines

Edit the `generate_skill_md()` method in `skill_builder.py` to customize the Claude Skill instructions.

## Performance Considerations

- **Batch Processing** - All files are processed with progress indication
- **Memory Efficiency** - Files are processed one at a time
- **Skipping Strategy** - Existing files are skipped by default (configurable)
- **Error Resilience** - One file's failure doesn't stop the pipeline

## Troubleshooting

### MarkItDown Not Found
```bash
pip install "markitdown[all]"
```

### Permission Denied on Output
Ensure write permissions in the output directory.

### Out of Memory
Process in smaller batches or increase system memory. The pipeline processes files sequentially.

### Missing Input Folder
Ensure the `knowledge/` folder exists with documents before running.

## Integration with Claude

### Using the Skill

1. Copy `claude_skill/SKILL.md`
2. Paste it into your Claude conversation as context
3. Add your documents to the conversation
4. Claude will follow the skill guidelines

### Example Usage

```
System Prompt:
[Paste SKILL.md here]

User: Based on the knowledge base, what are the key compliance requirements?

Claude: [Uses the knowledge base to answer accurately]
```

## Project Structure

```
project/
├── main.py                 # CLI entry point
├── config.py              # Configuration management
├── logger.py              # Logging utilities
├── converter.py           # Document conversion
├── cleaner.py             # Markdown cleaning
├── structurer.py          # Document structuring
├── indexer.py             # Index generation
├── skill_builder.py       # Skill folder generation
├── requirements.txt       # Python dependencies
└── README.md              # This file
```

## Requirements

- Python 3.12+
- markitdown[all] (handles PDF, DOCX, PPTX, XLSX, and more)
- pathlib (standard library)
- dataclasses (standard library)
- logging (standard library)
- json (standard library)

## License

Use freely for your projects.

## Support

For issues or questions:

1. Check `logs/errors.log` for error details
2. Run with `--log-level DEBUG` for verbose output
3. Verify the input folder structure
4. Ensure MarkItDown is properly installed

## Roadmap

Future enhancements could include:

- [ ] Support for web scraping
- [ ] Integration with document management systems
- [ ] Advanced NLP-based topic extraction
- [ ] Multi-language support
- [ ] Vector embedding generation for semantic search
- [ ] Docker containerization
- [ ] Web UI for pipeline management
