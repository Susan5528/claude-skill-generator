# Setup and Installation Guide

Your document processing pipeline is ready to use!

## What Was Created

The following Python modules have been installed in your workspace:

```
c:\Users\User\OneDrive\Documentos\knowledge\

Core Modules:
├── config.py              Configuration management
├── logger.py              Logging system
├── converter.py           Document to Markdown conversion
├── cleaner.py             Markdown cleaning and normalization
├── structurer.py          Content structuring for LLMs
├── indexer.py             Index and metadata generation
├── skill_builder.py       Claude Skill folder generation
├── main.py                Command-line interface (entry point)

Configuration & Documentation:
├── requirements.txt       Python dependencies
├── config.example.json    Example configuration file
├── README.md              Full documentation
└── SETUP.md               This file
```

## Installation Steps

### Step 1: Install Python Dependencies

Open a terminal in your workspace folder and run:

```bash
pip install -r requirements.txt
```

This installs:
- **markitdown[all]** - Document conversion library that handles PDF, DOCX, PPTX, XLSX, and more

**Note:** You already ran this in your terminal, so if markitdown is installed, you're ready to go!

### Step 2: Verify Your Knowledge Folder

Ensure you have a `knowledge/` folder in your workspace with your documents:

```
c:\Users\User\OneDrive\Documentos\knowledge\
├── knowledge/
│   ├── file1.pdf
│   ├── subfolder/
│   │   └── file2.docx
│   └── ...
```

The pipeline will automatically discover all documents recursively.

## Quick Start

### Option A: Process Everything (Recommended)

```bash
python main.py --all
```

This runs all 5 stages:
1. Convert documents to Markdown
2. Clean the Markdown
3. Structure for LLM consumption
4. Generate index
5. Build Claude Skill

### Option B: Process in Stages

Run individual stages if you prefer:

```bash
python main.py --convert      # Step 1: Convert to Markdown
python main.py --clean        # Step 2: Clean Markdown
python main.py --structure    # Step 3: Structure content
python main.py --index        # Step 4: Generate index
python main.py --skill        # Step 5: Build Claude Skill
```

### Option C: Combine Stages

```bash
python main.py --convert --clean    # Run steps 1 & 2
python main.py --structure --index  # Run steps 3 & 4
```

## Output Structure

After running the pipeline, you'll have:

```
c:\Users\User\OneDrive\Documentos\knowledge\

markdown/                   Raw Markdown from documents
clean_markdown/             Cleaned and normalized Markdown
structured/                 Structured for LLM consumption
claude_skill/               ← Your Claude Skill (ready to use!)
│   ├── SKILL.md           (Skill definition - paste this in Claude!)
│   ├── INDEX.md           (Document index)
│   ├── README.md          (Usage guide)
│   └── knowledge/         (Your structured documents)
logs/                       Processing logs
├── conversion.log
├── errors.log
└── pipeline.log
knowledge_index.md          Markdown index of all documents
knowledge_index.json        Machine-readable index
```

## Using Your Claude Skill

### With Claude Web (claude.ai)

1. Open https://claude.ai
2. Create a new conversation
3. Open the file: `claude_skill/SKILL.md`
4. Copy its entire contents
5. Paste into your Claude conversation as context
6. Add a message telling Claude you're ready to ask about the knowledge base
7. Ask your questions!

### Example Conversation

```
User: [Paste entire contents of SKILL.md here]

User: Based on the knowledge base, what are the main topics covered?

Claude: [Claude now has context and will answer from your knowledge base]
```

### With Your Own Claude Integration

If you're integrating Claude's API in your application, add `SKILL.md` to your system prompt.

## Command-Line Options

```bash
# Run all stages
python main.py --all

# Force overwrite existing files
python main.py --all --force

# Don't skip existing files (check modification times)
python main.py --all --no-skip

# Change input location
python main.py --input ./my_docs --all

# Change output location
python main.py --output ./processed --all

# Enable debug logging
python main.py --all --log-level DEBUG

# Load custom configuration
python main.py --config ./custom_config.json --all
```

## Monitoring Progress

Each stage displays progress as it processes files:

```
[1/150] Converting: documents/hr/policies.pdf
[2/150] Converting: documents/it/guidelines.docx
...
```

Check the logs for detailed information:
- `logs/conversion.log` - Conversion progress
- `logs/errors.log` - Any errors that occurred
- `logs/pipeline.log` - General pipeline information

## Customization

### Change Supported File Types

Edit the `supported_extensions` in `config.py` or `config.example.json`:

```python
config.supported_extensions = {".pdf", ".docx", ".txt"}  # Only these types
```

### Adjust Cleaning Rules

Edit the `cleaner.py` file to add or modify cleaning logic:
- Remove different types of noise
- Adjust blank line reduction
- Add custom pattern removal

### Customize Structuring

Edit the `structurer.py` extraction methods:
- Change how topics are identified
- Modify rule extraction
- Adjust FAQ detection

### Update Skill Guidelines

Edit `skill_builder.py` in the `generate_skill_md()` method to customize the instructions Claude receives.

## Troubleshooting

### "markitdown not found"
```bash
pip install "markitdown[all]"
```

### Permission Denied
Ensure you have write permissions in the workspace folder.

### No Output Generated
Check `logs/errors.log` for error details.

### Want More Verbose Output?
```bash
python main.py --all --log-level DEBUG
```

## Next Steps

1. **Run the pipeline:** `python main.py --all`
2. **Check the output:** View files in `claude_skill/`
3. **Use the skill:** Copy `claude_skill/SKILL.md` and paste into Claude
4. **Ask questions:** Claude now has access to your knowledge base!

## File Reference

- **main.py** - Run this file (entry point)
- **README.md** - Complete technical documentation
- **claude_skill/SKILL.md** - Instructions for Claude (paste into conversations)
- **claude_skill/INDEX.md** - Your document index
- **knowledge_index.md** - Searchable index of all documents
- **logs/** - Processing logs (check for errors)

## Questions?

If something isn't working:

1. Check the logs in `logs/` folder
2. Run with `--log-level DEBUG` for more info
3. Verify the `knowledge/` folder has documents
4. Ensure MarkItDown is installed: `pip install "markitdown[all]"`

Good luck with your Claude Skill! 🚀
