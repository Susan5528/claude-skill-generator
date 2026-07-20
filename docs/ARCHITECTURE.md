# Architecture Documentation

## System Overview

The document processing pipeline transforms unstructured documents into a clean, structured knowledge base optimized for Claude AI.

```
INPUT                 PROCESSING                           OUTPUT
┌──────────────┐     ┌──────────────┐                    ┌──────────────┐
│ PDF/DOCX     │────▶│ 1. Convert   │─ markdown/ ───────▶│ Claude Skill │
│ Documents    │     │ to Markdown  │                    │ (Ready to    │
│ in knowledge/│     └──────────────┘                    │  use)        │
│ folder       │            │                             └──────────────┘
└──────────────┘            ▼
                     ┌──────────────┐
                     │ 2. Clean     │─ clean_markdown/
                     │ Markdown     │
                     └──────────────┘
                            │
                            ▼
                     ┌──────────────┐
                     │ 3. Structure │─ structured/
                     │ for LLMs     │
                     └──────────────┘
                            │
                      ┌─────┴──────┐
                      ▼            ▼
                  ┌────────┐   ┌────────┐
                  │ 4. Index│  │ 5. Skill│
                  │Generation  │Building │
                  └────────┘   └────────┘
                      │             │
                      ▼             ▼
                  INDEX.md    SKILL.md +
                  INDEX.json  knowledge/
```

## Module Architecture

### 1. Configuration (config.py)

**Responsibility:** Manage all pipeline configuration and output paths.

**Key Classes:**
- `PipelineConfig` - Dataclass holding all configuration settings

**Features:**
- Automatic output directory derivation
- Configuration persistence (save/load JSON)
- Input validation
- Output directory creation

**Usage:**
```python
config = PipelineConfig(
    input_folder="knowledge",
    output_base=".",
    force_overwrite=False,
    skip_existing=True,
    log_level="INFO"
)
config.create_output_directories()
```

### 2. Logging (logger.py)

**Responsibility:** Provide centralized, consistent logging throughout the pipeline.

**Key Classes:**
- `PipelineLogger` - Manages multiple log streams

**Features:**
- Separate loggers for conversions, errors, and general info
- File and console handlers
- Timestamp tracking
- Component identification

**Log Files:**
- `conversion.log` - All successful conversions
- `errors.log` - Errors with full details
- `pipeline.log` - General processing information

### 3. Converter (converter.py)

**Responsibility:** Convert PDF/DOCX/PPTX and other documents to Markdown.

**Key Classes:**
- `DocumentConverter` - Orchestrates document conversion

**Features:**
- Uses MarkItDown library for conversion
- Recursive folder traversal
- Smart skipping (existing files, unsupported types)
- Progress indication
- Error resilience

**Process:**
1. Discover all files in knowledge/ folder recursively
2. Filter by supported extensions
3. Check if file should be converted (skip logic)
4. Convert each file to Markdown
5. Preserve folder structure in output

**Output Structure:**
```
knowledge/
├── folder1/
│   ├── doc1.pdf
│   └── doc2.docx
└── doc3.pdf

↓

markdown/
├── folder1/
│   ├── doc1.md
│   └── doc2.md
└── doc3.md
```

### 4. Cleaner (cleaner.py)

**Responsibility:** Remove document noise and normalize Markdown.

**Key Classes:**
- `MarkdownCleaner` - Orchestrates cleaning operations
- `CleaningStats` - Tracks cleaning statistics

**Cleaning Operations:**

1. **OCR Artifact Removal**
   - Remove lines of all symbols
   - Remove excessive symbol lines

2. **Page Marker Removal**
   - Standalone page numbers
   - Common footer patterns
   - Page break markers

3. **Header Normalization**
   - Convert underline-style headers to markdown
   - Detect and fix malformed headers

4. **Blank Line Reduction**
   - Maximum 2 consecutive blank lines
   - Remove excessive spacing

5. **Separator Removal**
   - Remove decorative separators
   - Prevent duplication

6. **Whitespace Cleaning**
   - Remove trailing whitespace
   - Preserve intentional indentation

**Features:**
- Multi-pass processing
- Statistics tracking
- Error handling
- Preserves content integrity

### 5. Structurer (structurer.py)

**Responsibility:** Organize content into semantic sections for LLM consumption.

**Key Classes:**
- `MarkdownStructurer` - Orchestrates structuring
- `DocumentStructure` - Dataclass holding structured content

**Extraction Methods:**

1. **Title** - First markdown header or first non-empty line

2. **Summary** - First 5 lines of content (max 500 chars)

3. **Main Topics** - All level 2 headers (## Title)

4. **Important Rules** - Bullet points from rules sections

5. **Definitions** - Term: Definition patterns

6. **Procedures** - Numbered steps and instruction sequences

7. **FAQs** - Q: / A: patterns in FAQ sections

8. **Examples** - Code blocks and example sections

**Output Format:**

Each structured document includes:
- Clear section headers
- Organized content
- Full original content preserved at the end

```markdown
# [Document Title]

## Summary
[Brief overview]

## Main Topics
- Topic 1
- Topic 2

## Important Rules
- Rule 1
- Rule 2

... [other sections] ...

## Full Content
[Original Markdown preserved]
```

### 6. Indexer (indexer.py)

**Responsibility:** Generate knowledge base index with metadata.

**Key Classes:**
- `KnowledgeIndexer` - Orchestrates index generation
- `DocumentMetadata` - Dataclass holding document metadata

**Metadata Extraction:**

Each document includes:
- **Filename** - The document's filename
- **Title** - Document title
- **Topics** - Main topics (top 10)
- **Keywords** - Frequency-based keywords (top 15)
- **Summary** - 300-char summary
- **Estimated Words** - Word count
- **Source File** - Original source location

**Output Formats:**

1. **Markdown Index** (`knowledge_index.md`)
   - Human-readable
   - Table of contents
   - Detailed entries per document
   - Search-friendly format

2. **JSON Index** (`knowledge_index.json`)
   - Machine-readable
   - Programmatic access
   - Easy integration

**Keyword Extraction Algorithm:**
- Word frequency analysis
- Stopword filtering
- Minimum length requirement (4+ characters)
- Sorted by frequency

### 7. Skill Builder (skill_builder.py)

**Responsibility:** Generate production-ready Claude Skill folder.

**Key Classes:**
- `SkillBuilder` - Orchestrates skill generation

**Output Structure:**

```
claude_skill/
├── SKILL.md          # ← Paste this into Claude!
├── README.md         # Usage guide
├── INDEX.md          # Document index (copy)
├── index.json        # Machine-readable index
└── knowledge/        # All structured documents
    ├── doc1.md
    ├── doc2.md
    └── ...
```

**SKILL.md Content:**
- Description of the skill
- When to use guidelines
- How to answer using the knowledge base
- Document prioritization rules
- Important constraints (never hallucinate, flag conflicts)
- Edge case handling
- Integration guidelines

**Key Features:**
- Emphasizes accuracy and sourcing
- Explicit conflict resolution strategy
- Prevents hallucination
- Provides usage examples

### 8. Main CLI (main.py)

**Responsibility:** Provide command-line interface and orchestrate pipeline.

**Key Functions:**
- `parse_arguments()` - Parse CLI arguments
- `main()` - Orchestrate pipeline stages

**Features:**
- Multiple processing stages (--convert, --clean, etc.)
- Combined operations (--all)
- Configurable behavior (--force, --skip-existing)
- Output control (--log-level)
- Configuration file support (--config)

**Execution Flow:**
1. Parse arguments
2. Load/create configuration
3. Create output directories
4. Execute requested stages in order
5. Print summary of results

## Data Flow

### File Lifecycle

```
knowledge/file.pdf
    ↓
[Converter uses MarkItDown]
    ↓
markdown/file.md (raw)
    ↓
[Cleaner removes noise]
    ↓
clean_markdown/file.md (cleaned)
    ↓
[Structurer extracts sections]
    ↓
structured/file.md (structured)
    ↓
[SkillBuilder copies]
    ↓
claude_skill/knowledge/file.md (final)
```

### Error Handling Strategy

- **Per-File Basis**: One file's failure doesn't stop the pipeline
- **Error Logging**: All errors go to `logs/errors.log`
- **Statistics**: Success/failure counts reported per stage
- **Graceful Degradation**: Invalid files are skipped, pipeline continues

### Skipping Strategy

Files are skipped based on configuration:
- `force_overwrite=False, skip_existing=True`: Skip all existing files
- `force_overwrite=False, skip_existing=False`: Skip only if target is newer
- `force_overwrite=True`: Always overwrite

## Performance Considerations

### Sequential Processing
- Files processed one at a time
- Reduces memory footprint
- Suitable for large document collections

### Smart Skipping
- Existing files checked before processing
- Saves time on re-runs
- Modification time comparison available

### Progress Indication
- Live progress bars during processing
- File-by-file feedback
- Summary statistics at completion

## Extensibility Points

### 1. Add Cleaning Rules
Edit `cleaner.py` methods to add new cleaning operations.

### 2. Change Structure Extraction
Modify `structurer.py` extraction methods to identify different sections.

### 3. Customize Skill Instructions
Edit `skill_builder.py` `generate_skill_md()` method.

### 4. Add New Processing Stages
- Add new module (e.g., `processor.py`)
- Create stage in main.py
- Add CLI argument

## Configuration Management

### Configuration Sources (Priority Order)

1. **Command-line Arguments** (highest priority)
2. **Configuration File** (--config)
3. **Default Values** (lowest priority)

### Configuration Persistence

```python
# Save configuration
config.save_to_file("config.json")

# Load configuration
config = PipelineConfig.load_from_file("config.json")
```

## Quality Assurance

### Type Hints
- Full type annotations throughout
- Enables IDE support and type checking
- Catches errors early

### Error Handling
- Try-catch blocks at I/O boundaries
- Error logging for all failures
- Graceful degradation

### Logging
- Comprehensive logging at each stage
- Timestamp tracking
- Component identification

### Modular Design
- Single Responsibility Principle
- Clear dependencies
- Reusable components

## Integration Examples

### Use Case 1: Programmatic Access

```python
from config import PipelineConfig
from converter import DocumentConverter
from cleaner import MarkdownCleaner

config = PipelineConfig()
config.create_output_directories()

# Convert documents
converter = DocumentConverter(config)
success, failed = converter.convert_recursive()

# Clean markdown
cleaner = MarkdownCleaner(config)
success, failed = cleaner.clean_recursive()
```

### Use Case 2: Custom Processing

```python
from structurer import MarkdownStructurer

structurer = MarkdownStructurer(config)

# Process single file
structure = structurer.structure_content(markdown_content)

# Access structured data
print(structure.title)
print(structure.main_topics)
print(structure.important_rules)
```

### Use Case 3: Batch Operations

```python
from indexer import KnowledgeIndexer

indexer = KnowledgeIndexer(config)
index_file = indexer.generate_index()  # Generates both MD and JSON
```

## Troubleshooting Guide

### Issue: No Files Converted
- Check knowledge/ folder exists and has files
- Verify file extensions are in supported_extensions
- Check logs/errors.log for specific errors

### Issue: Memory Usage
- Files are processed sequentially (low memory)
- For very large files, consider splitting them first
- Check available disk space for output folders

### Issue: Slow Processing
- Normal for large document collections
- Can't parallelize due to I/O dependencies
- Consider filtering input to smaller subsets

## Future Enhancement Ideas

- [ ] Parallel processing of independent files
- [ ] Vector embedding generation for semantic search
- [ ] Support for web scraping
- [ ] Database backend for metadata
- [ ] Web UI for pipeline management
- [ ] Docker containerization
- [ ] Multi-language support
- [ ] ML-based section detection
- [ ] Document similarity analysis
- [ ] Automatic topic clustering
