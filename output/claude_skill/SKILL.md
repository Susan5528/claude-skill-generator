---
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
