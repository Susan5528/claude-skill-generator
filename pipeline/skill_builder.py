"""Build Claude Skill from structured knowledge."""

from pathlib import Path
from typing import List
import shutil

from config import PipelineConfig
from logger import get_pipeline_logger


class SkillBuilder:
    """Build a Claude Skill from structured knowledge."""
    
    def __init__(self, config: PipelineConfig):
        """Initialize skill builder."""
        self.config = config
        self.logger = get_pipeline_logger(config.logs_folder, config.log_level)
    
    def generate_skill_md(self) -> str:
        """Generate the SKILL.md file for Claude."""
        skill_content = '''---
name: document-knowledge-base
description: Answers questions using a curated knowledge base of documents that have been converted to Markdown, cleaned, and structured for LLM consumption. Use when the user asks questions about, requests summaries of, or needs information, procedures, definitions, or FAQs from the documents in this knowledge base.
---

# Document Knowledge Base Skill

## Description
This skill provides access to a curated knowledge base of documents converted to Markdown and optimized for LLM consumption.

## When to Use This Skill

Use this skill when:
- The user asks questions about documents in the knowledge base
- The user needs information, procedures, definitions, or FAQs from the knowledge base
- The user requests summaries or overviews of topics covered in the documents
- The user needs to understand policies, rules, or procedures documented in the knowledge base
- The user is looking for specific information that should exist in the knowledge base

## How to Answer Using This Skill

### Core Principles
1. **Never Invent Information** - Only use information explicitly present in the knowledge base documents
2. **Cite Sources** - Always reference which document the information came from
3. **Handle Conflicts** - If conflicting information exists across documents, identify the conflict explicitly instead of merging silently
4. **Preserve Accuracy** - Maintain the exact meaning and context from the source documents

### Response Structure
When answering questions using this knowledge base:

1. **Identify Relevant Documents** - Determine which documents contain relevant information
2. **Extract Information** - Pull relevant passages and facts from the documents
3. **Organize Clearly** - Structure your response with clear sections and bullet points
4. **Cite Sources** - Include document names and section references
5. **Acknowledge Limitations** - If information is incomplete or absent, say so explicitly
6. **Flag Conflicts** - If different documents provide conflicting information, present both versions and note the discrepancy

## Document Prioritization

When multiple documents are relevant:

1. **More Specific Wins** - If one document is specifically about the topic and another mentions it tangentially, prefer the specific document
2. **Recency Matters** - If documents appear to have different publication dates, prefer newer information
3. **Authority** - Official policy documents take precedence over examples or case studies
4. **Completeness** - Documents with more detailed information on a topic should be weighted higher
5. **Context** - Consider the user's context and question type when prioritizing

## How to Find Information

The knowledge base is organized as follows:

- All documents are converted to Markdown format
- Each document has been cleaned and structured for LLM consumption
- Documents are categorized in the `knowledge/` folder
- An index file (`INDEX.md`) lists all documents, grouped by category, with summaries
- Each document may include the following sections, depending on what was found in the source text (a section is omitted when nothing of that kind was detected):
  - Summary
  - Document Outline
  - Main Topics
  - Core Concepts
  - Definitions & Glossary
  - Rules & Recommendations
  - Procedures & Workflows
  - Examples
  - Frequently Asked Questions
  - Keywords
  - References
  - Related Documents (by Semantic Similarity)
  - Full Content

## Important Constraints

### Do Not Violate These Rules

1. **Never make up information** that isn't in the documents
2. **Never merge conflicting information silently** - flag contradictions
3. **Always cite sources** by document name
4. **Always acknowledge when information is not available** in the knowledge base
5. **Do not speculate beyond what the documents contain**
6. **Do not apply outside knowledge to fill gaps** - stay within document boundaries

### Handling Edge Cases

- **Missing Information**: Say "This information is not available in the knowledge base"
- **Conflicting Documents**: Present all versions and note the conflict
- **Ambiguous Content**: Ask clarifying questions or note the ambiguity
- **Partial Answers**: Provide what's available and note what's missing

## Skill Integration

This skill is designed to work with:
- Question-answering scenarios
- Information retrieval
- Policy and procedure documentation
- Training and onboarding materials
- FAQ systems
- Reference documentation

## Updating the Knowledge Base

To add new documents to this skill:

1. Add the document to the `knowledge/` folder
2. Run the conversion and processing pipeline
3. The skill will automatically gain access to new information
4. Check the `INDEX.md` for the complete list of available documents

## Success Criteria

This skill is successful when:
- Answers are accurate and sourced from documents
- Conflicting information is identified and presented clearly
- Users receive cited, verifiable information
- No hallucinated information appears in responses
- The skill clearly acknowledges knowledge gaps
- Sources are traceable and verifiable
'''
        return skill_content
    
    def copy_knowledge_files(self) -> int:
        """Copy structured knowledge files to skill folder."""
        count = 0
        skill_knowledge_dir = self.config.claude_skill_folder / "knowledge"
        
        self.logger.log_info("Copying structured documents to skill folder...")
        
        for source_file in self.config.structured_folder.rglob("*.md"):
            relative_path = source_file.relative_to(self.config.structured_folder)
            target_file = skill_knowledge_dir / relative_path
            
            target_file.parent.mkdir(parents=True, exist_ok=True)
            
            try:
                shutil.copy2(source_file, target_file)
                count += 1
                self.logger.log_conversion(
                    f"[OK] Copied: {relative_path}"
                )
            except Exception as e:
                self.logger.log_error(f"Failed to copy {source_file}: {e}")
        
        return count
    
    def build_skill(self) -> Path:
        """Build the complete Claude Skill."""
        self.logger.log_info("Building Claude Skill...")
        
        # Create SKILL.md
        skill_md_content = self.generate_skill_md()
        skill_file = self.config.claude_skill_folder / "SKILL.md"
        skill_file.write_text(skill_md_content, encoding="utf-8")
        
        self.logger.log_conversion("[OK] Generated SKILL.md")
        
        # Copy knowledge files
        copied_count = self.copy_knowledge_files()
        self.logger.log_info(f"Copied {copied_count} knowledge files")
        
        # Copy index files
        index_file = self.config.output_base / "knowledge_index.md"
        if index_file.exists():
            shutil.copy2(index_file, self.config.claude_skill_folder / "INDEX.md")
            self.logger.log_conversion("[OK] Copied index file")
        
        json_index_file = self.config.output_base / "knowledge_index.json"
        if json_index_file.exists():
            shutil.copy2(json_index_file, self.config.claude_skill_folder / "index.json")
            self.logger.log_conversion("[OK] Copied JSON index")
        
        # Create README for skill
        readme_content = self._generate_skill_readme()
        readme_file = self.config.claude_skill_folder / "README.md"
        readme_file.write_text(readme_content, encoding="utf-8")
        self.logger.log_conversion("[OK] Generated README.md")
        
        self.logger.log_info("Claude Skill build complete")
        
        return self.config.claude_skill_folder
    
    def _generate_skill_readme(self) -> str:
        """Generate README for the skill folder."""
        readme = '''# Claude Skill - Knowledge Base

This folder contains a Claude Skill built from your knowledge base documents.

## Folder Structure

```
claude_skill/
├── SKILL.md           # Skill definition and usage instructions
├── README.md          # This file
├── INDEX.md           # Knowledge index (Markdown)
├── index.json         # Knowledge index (JSON)
└── knowledge/         # Structured knowledge documents
    ├── document1.md
    ├── document2.md
    └── ...
```

## Using This Skill

### With Claude Direct
You can share the SKILL.md with Claude to give it context about your knowledge base.

### With Claude AI
1. Copy the `SKILL.md` file
2. Paste it into your Claude conversation or system prompt
3. Claude will have access to the knowledge base structure and guidelines

### Importing Documents
The `knowledge/` folder contains all processed documents in Markdown format.
You can reference specific documents or paste their content into Claude conversations.

## Document Index

See `INDEX.md` for a complete list of documents, including:
- Document titles and summaries
- Main topics covered
- Keywords and reading time estimates
- Word counts

For programmatic access, use `index.json` which contains structured metadata.

## Guidelines

**Important**: When using this skill with Claude, remember:

1. **Only use information in the documents** - Don't ask Claude to speculate beyond the knowledge base
2. **Request citations** - Always ask Claude to cite which document information comes from
3. **Flag conflicts** - If Claude finds contradictory information, ask it to identify the conflict
4. **Check the index** - Use INDEX.md to understand document coverage and organization

## Updating the Knowledge Base

To add new documents:

1. Add them to the `knowledge/` source folder
2. Re-run the conversion pipeline
3. This folder will automatically be updated with new content
4. The INDEX files will be regenerated

## Integration Examples

### Example 1: Question Answering
```
User: Based on the knowledge base, what are the key policies on X?
Claude: [Uses SKILL.md to understand the knowledge base and retrieves relevant information]
```

### Example 2: Document Reference
```
User: Summarize document1.md
Claude: [Reads from knowledge/document1.md]
```

### Example 3: Cross-Document Search
```
User: Find all mentions of topic X across the knowledge base
Claude: [Uses INDEX.md and searches knowledge/ folder]
```

## Notes

- All documents have been cleaned and optimized for LLM consumption
- Each document includes structured sections for easier navigation
- The skill includes built-in conflict resolution guidelines
- Never hallucinated information should appear when following the SKILL.md guidelines

---

**Generated by:** Document Processing Pipeline
**Last Updated:** See conversion.log for details
'''
        return readme
