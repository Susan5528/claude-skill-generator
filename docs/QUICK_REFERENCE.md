# Quick Reference Guide

## Installation

```bash
pip install -r requirements.txt
```

## Running the Pipeline

### Basic Commands

```bash
# Process everything
python main.py --all

# Process individual stages
python main.py --convert
python main.py --clean
python main.py --structure
python main.py --index
python main.py --skill
```

### Run Scripts (Windows/Mac/Linux)

```bash
# Windows
run_pipeline.bat

# Windows PowerShell
run_pipeline.ps1

# Mac/Linux
chmod +x run_pipeline.sh
./run_pipeline.sh
```

## Command Options

### Processing Stages

```bash
python main.py --convert          # Convert docs to Markdown
python main.py --clean            # Clean Markdown
python main.py --structure        # Structure for LLMs
python main.py --index            # Generate index
python main.py --skill            # Build Claude Skill
python main.py --all              # Run all stages
```

### Behavior Control

```bash
python main.py --all --force      # Overwrite all existing files
python main.py --all --no-skip    # Don't skip existing (check time)
python main.py --all --skip-existing  # Skip existing (default)
```

### Paths

```bash
python main.py --input ./docs --all           # Custom input
python main.py --output ./processed --all     # Custom output
python main.py --input ./docs --output ./out --all
```

### Logging

```bash
python main.py --all --log-level DEBUG       # Verbose logging
python main.py --all --log-level WARNING     # Less verbose
```

### Configuration Files

```bash
python main.py --config ./config.json --all  # Load config
```

## Common Tasks

### Task 1: Process Everything from Scratch

```bash
python main.py --all --force
```

This will:
- Convert all documents to Markdown
- Clean the Markdown
- Structure for LLMs
- Generate index
- Build Claude Skill

### Task 2: Update Existing Installation

```bash
python main.py --all
```

This will:
- Skip already-converted files
- Process only new or updated documents
- Regenerate index and skill

### Task 3: Force Re-process Specific Stage

```bash
python main.py --clean --force
```

### Task 4: Process Only New Documents

```bash
python main.py --convert --clean --structure
```

### Task 5: Debug Processing Issues

```bash
python main.py --all --log-level DEBUG
```

Then check:
- `logs/conversion.log` - Conversion details
- `logs/errors.log` - All errors
- `logs/pipeline.log` - Overall progress

### Task 6: Use Custom Configuration

```bash
# Create config.json with custom settings
python main.py --config ./config.json --all
```

## File Locations

### Input
- `knowledge/` - Your documents (any subfolder structure)

### Output
- `markdown/` - Raw Markdown from documents
- `clean_markdown/` - Cleaned Markdown
- `structured/` - Structured for LLMs
- `claude_skill/` - Your Claude Skill (USE THIS!)
- `logs/` - Processing logs
- `knowledge_index.md` - Markdown index
- `knowledge_index.json` - JSON index

## Using Your Claude Skill

### Step 1: Get the Skill File
```
claude_skill/SKILL.md
```

### Step 2: Use with Claude Web (claude.ai)

1. Open https://claude.ai
2. Create new conversation
3. Paste entire contents of `claude_skill/SKILL.md`
4. Ask your questions

### Step 3: Example Usage

```
User: [Paste SKILL.md here]

User: What are the main topics in the knowledge base?

Claude: Based on the knowledge base...
```

## Configuration File Example

```json
{
  "input_folder": "knowledge",
  "output_base": ".",
  "supported_extensions": [".pdf", ".docx", ".txt"],
  "force_overwrite": false,
  "skip_existing": true,
  "log_level": "INFO"
}
```

## Troubleshooting

### Q: Python command not found
**A:** Install Python 3.12+ from python.org and add to PATH

### Q: "markitdown not found"
**A:** Run `pip install "markitdown[all]"`

### Q: No files were converted
**A:** 
- Check `knowledge/` folder exists
- Check file types are supported
- Check `logs/errors.log` for details

### Q: "Permission denied"
**A:** Ensure write permissions on output directory

### Q: Processing is slow
**A:** Normal for large documents. Files process sequentially.

### Q: How do I know if it worked?
**A:**
1. Check `claude_skill/SKILL.md` exists
2. Check `claude_skill/knowledge/` has .md files
3. Check `knowledge_index.md` was created

## Python API Usage

### Quick Start

```python
from config import PipelineConfig
from converter import DocumentConverter
from cleaner import MarkdownCleaner
from structurer import MarkdownStructurer
from indexer import KnowledgeIndexer
from skill_builder import SkillBuilder

# Create configuration
config = PipelineConfig()
config.create_output_directories()

# Run conversion
converter = DocumentConverter(config)
success, failed = converter.convert_recursive()

# Run cleaning
cleaner = MarkdownCleaner(config)
success, failed = cleaner.clean_recursive()

# Run structuring
structurer = MarkdownStructurer(config)
success, failed = structurer.structure_recursive()

# Generate index
indexer = KnowledgeIndexer(config)
index_file = indexer.generate_index()

# Build skill
builder = SkillBuilder(config)
skill_path = builder.build_skill()

print(f"Done! Skill is at {skill_path}")
```

### Processing Single File

```python
from cleaner import MarkdownCleaner
from pathlib import Path

cleaner = MarkdownCleaner(config)
content = Path("markdown/file.md").read_text()
cleaned_content, stats = cleaner.clean_text(content)

print(f"Removed {stats.lines_removed} lines")
print(f"Removed {stats.blank_lines_reduced} blank lines")
```

### Structuring Content

```python
from structurer import MarkdownStructurer

structurer = MarkdownStructurer(config)

# Get structure
content = Path("clean_markdown/file.md").read_text()
structure = structurer.structure_content(content)

# Access structured data
print(f"Title: {structure.title}")
print(f"Topics: {structure.main_topics}")
print(f"Rules: {structure.important_rules}")

# Get formatted markdown
formatted = structurer.format_structured_markdown(structure)
```

## Performance Tips

1. **First Run**: Expect it to take time depending on document count
2. **Subsequent Runs**: Only new/modified documents are processed (use --no-skip to check all)
3. **Large Files**: Single very large files may take longer
4. **Multiple Conversions**: Run with --force only if needed

## File Structure Preservation

Input structure is preserved in output:

```
knowledge/
├── project_a/
│   ├── doc1.pdf
│   └── subdir/doc2.docx
└── project_b/
    └── doc3.pdf

↓ (becomes)

markdown/
├── project_a/
│   ├── doc1.md
│   └── subdir/doc2.md
└── project_b/
    └── doc3.md
```

## Supported File Types

Default supported extensions:
- `.pdf` - PDF documents
- `.docx` - Microsoft Word (2007+)
- `.doc` - Microsoft Word (legacy)
- `.pptx` - PowerPoint presentations
- `.xlsx` - Excel spreadsheets
- `.xls` - Excel (legacy)
- `.txt` - Text files

Modify in `config.py` to support different types.

## Next Steps

1. Run `python main.py --all`
2. Check `claude_skill/SKILL.md`
3. Paste into Claude
4. Ask questions!

## Getting Help

- Check `SETUP.md` for installation
- Check `README.md` for full documentation
- Check `ARCHITECTURE.md` for technical details
- Check `logs/` folder for error messages
- Run with `--log-level DEBUG` for verbose output
