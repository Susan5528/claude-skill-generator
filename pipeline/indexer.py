"""Generate knowledge index and metadata."""

import re
from pathlib import Path
from typing import List, Dict, Optional
from dataclasses import dataclass

from config import PipelineConfig
from logger import get_pipeline_logger


@dataclass
class DocumentMetadata:
    """Metadata for a document in the knowledge base."""
    
    filename: str
    title: str
    topics: List[str]
    keywords: List[str]
    summary: str
    estimated_words: int
    source_file: str


class KnowledgeIndexer:
    """Generate indexes and metadata for knowledge base."""
    
    def __init__(self, config: PipelineConfig):
        """Initialize indexer with configuration."""
        self.config = config
        self.logger = get_pipeline_logger(config.logs_folder, config.log_level)
    
    def extract_title(self, content: str) -> str:
        """Extract document title."""
        lines = content.split("\n")
        
        for line in lines:
            if line.startswith("# "):
                return line.replace("# ", "").strip()
        
        for line in lines:
            if line.strip():
                return line.strip()[:100]
        
        return "Untitled"
    
    def _extract_list_section(self, content: str, section_name: str) -> List[str]:
        """Extract bullet-list items under a specific '## <section_name>' heading."""
        items: List[str] = []
        in_section = False

        for line in content.split("\n"):
            if line.startswith("## "):
                in_section = line[3:].strip().lower() == section_name.lower()
                continue

            if in_section:
                match = re.match(r"^-\s+(.+)$", line.strip())
                if match:
                    item = match.group(1).strip()
                    if item and item not in items:
                        items.append(item)

        return items

    def _extract_comma_section(self, content: str, section_name: str) -> List[str]:
        """Extract a comma-separated value line under a specific '## <section_name>' heading."""
        in_section = False

        for line in content.split("\n"):
            if line.startswith("## "):
                in_section = line[3:].strip().lower() == section_name.lower()
                continue

            if in_section and line.strip():
                return [item.strip() for item in line.split(",") if item.strip()]

        return []

    def extract_topics(self, content: str, title: str = "") -> List[str]:
        """
        Extract real document topics, guaranteeing at least one when possible.

        Structured documents always contain the same fixed set of section
        headers (Summary, Definitions & Glossary, Keywords, ...), so those
        headers are never treated as topics. Instead, this prefers the
        document's own "Main Topics" (its original level-2 headers, if any),
        falls back to "Core Concepts" (statistically extracted from the
        document's actual content) when no original headers exist, then to
        the document's own extracted "Keywords" when it has neither, and
        finally to the document's title - so a document only ever ends up
        with zero topics if none of these real, already-extracted signals
        are available at all.
        """
        main_topics = self._extract_list_section(content, "Main Topics")
        if main_topics:
            return main_topics[:10]

        concepts = self._extract_list_section(content, "Core Concepts")
        if concepts:
            return concepts[:10]

        keywords = self._extract_comma_section(content, "Keywords")
        if keywords:
            return keywords[:3]

        return [title] if title else []
    
    def extract_keywords(self, content: str, max_keywords: int = 15) -> List[str]:
        """Extract keywords from content."""
        # Convert to lowercase and split into words
        words = re.findall(r"\b[a-z]{4,}\b", content.lower())
        
        # Filter common English stopwords
        stopwords = {
            "the", "and", "that", "this", "with", "from", "have", "been",
            "which", "more", "some", "will", "make", "also", "where", "such",
            "are", "for", "one", "can", "their", "than", "about", "said",
            "after", "would", "could", "should", "because", "being", "into"
        }
        
        # Count word frequencies
        word_freq: Dict[str, int] = {}
        for word in words:
            if word not in stopwords and len(word) > 3:
                word_freq[word] = word_freq.get(word, 0) + 1
        
        # Sort by frequency
        sorted_keywords = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
        
        return [kw for kw, _ in sorted_keywords[:max_keywords]]
    
    def estimate_read_time(self, word_count: int) -> str:
        """Estimate reading time from a word count."""
        words = word_count

        if words < 500:
            return "Brief (< 5 min)"
        elif words < 1500:
            return "Short (5-10 min)"
        elif words < 3000:
            return "Medium (10-20 min)"
        elif words < 6000:
            return "Long (20-40 min)"
        else:
            return "Very Long (40+ min)"
    
    def extract_summary(self, content: str, max_length: int = 300) -> str:
        """Extract a brief summary."""
        lines = content.split("\n")
        
        summary_lines = []
        for line in lines:
            if not line.strip():
                continue
            if line.startswith("#"):
                continue
            if line.startswith(">"):
                continue
            
            summary_lines.append(line.strip())
            
            if sum(len(l) for l in summary_lines) >= max_length:
                break
        
        summary = " ".join(summary_lines)
        
        if len(summary) > max_length:
            summary = summary[:max_length] + "..."
        
        return summary
    
    def resolve_source_file(self, relative_path: Path) -> Path:
        """
        Resolve the real original file a structured document was built from.

        Structured/clean/markdown filenames only differ from the original by
        extension (the original's suffix is replaced with .md at conversion
        time), so this tries every supported extension against the input
        folder and returns the one that actually exists on disk, instead of
        guessing an arbitrary extension from the supported-extensions set.
        """
        base = relative_path.with_suffix("")

        for ext in sorted(self.config.supported_extensions):
            # Appended as a plain string rather than via Path.with_suffix(),
            # because filenames that contain a literal extension-like
            # substring in their stem (e.g. "Report.docx (1).pdf") make
            # with_suffix() misidentify where the real suffix starts.
            candidate = self.config.input_folder / (str(base) + ext)
            if candidate.exists():
                return candidate

        # No matching file found on disk; fall back to the relative path as-is
        # rather than fabricating an extension that may not be correct.
        return self.config.input_folder / base

    def extract_metadata(self, filepath: Path, source_path: Path) -> Optional[DocumentMetadata]:
        """Extract metadata from a structured document."""
        try:
            content = filepath.read_text(encoding="utf-8")
            title = self.extract_title(content)

            return DocumentMetadata(
                filename=filepath.name,
                title=title,
                topics=self.extract_topics(content, title),
                keywords=self.extract_keywords(content),
                summary=self.extract_summary(content),
                estimated_words=len(content.split()),
                source_file=str(source_path.relative_to(self.config.input_folder))
            )
        
        except Exception as e:
            self.logger.log_error(f"Failed to extract metadata from {filepath}: {e}")
            return None
    
    def _slugify(self, text: str) -> str:
        """
        Convert heading text into the anchor slug a Markdown renderer would
        generate for that same text (lowercase, strip punctuation, spaces to
        hyphens), so links built from this match the heading's real anchor.
        """
        slug = re.sub(r"[^\w\s-]", "", text.lower())
        slug = re.sub(r"\s+", "-", slug.strip())
        return slug

    def _group_by_category(
        self, metadata_list: List[DocumentMetadata]
    ) -> Dict[str, List[DocumentMetadata]]:
        """Group documents by their category folder (source file's parent directory)."""
        categories: Dict[str, List[DocumentMetadata]] = {}

        for meta in metadata_list:
            parts = Path(meta.source_file).parts
            category = parts[0] if len(parts) > 1 else "Uncategorized"
            categories.setdefault(category, []).append(meta)

        return categories

    def generate_markdown_index(self, metadata_list: List[DocumentMetadata]) -> str:
        """Generate a Markdown index from metadata, grouped by category folder."""
        lines = [
            "# Knowledge Base Index\n",
            "Complete index of all documents in the knowledge base, grouped by category.\n",
            f"Total documents: {len(metadata_list)}\n",
            "",
        ]

        categories = self._group_by_category(metadata_list)

        # Table of contents, grouped by category
        lines.append("## Contents\n")
        for category, docs in categories.items():
            lines.append(f"### {category.replace('_', ' ')}\n")
            for i, meta in enumerate(docs, 1):
                lines.append(f"{i}. [{meta.title}](#{self._slugify(meta.title)})")
            lines.append("")

        lines.append("---\n")

        # Detailed entries, grouped by category
        for category, docs in categories.items():
            lines.append(f"## {category.replace('_', ' ')}\n")

            for meta in docs:
                lines.append(f"### {meta.title}\n")
                lines.append(f"**File:** `{meta.filename}`\n")
                lines.append(f"**Source:** {meta.source_file}\n")
                lines.append(f"**Reading Time:** {self.estimate_read_time(meta.estimated_words)}\n")
                lines.append(f"**Word Count:** {meta.estimated_words}\n")

                if meta.topics:
                    lines.append(f"**Topics:** {', '.join(meta.topics)}\n")

                if meta.keywords:
                    lines.append(f"**Keywords:** {', '.join(meta.keywords)}\n")

                lines.append(f"\n**Summary:**\n")
                lines.append(f"{meta.summary}\n")

                lines.append("")
                lines.append("---\n")

        return "\n".join(lines)
    
    def generate_index(self) -> Path:
        """Generate index for all structured documents."""
        self.logger.log_info("Generating knowledge index...")
        
        metadata_list: List[DocumentMetadata] = []
        
        # Extract metadata from all structured files
        for structured_file in self.config.structured_folder.rglob("*.md"):
            relative_path = structured_file.relative_to(self.config.structured_folder)

            # Find corresponding original file
            source_file = self.resolve_source_file(relative_path)

            meta = self.extract_metadata(structured_file, source_file)
            if meta:
                metadata_list.append(meta)
        
        # Generate index
        index_content = self.generate_markdown_index(metadata_list)
        
        # Save index
        index_file = self.config.output_base / "knowledge_index.md"
        index_file.write_text(index_content, encoding="utf-8")
        
        self.logger.log_conversion(
            f"[OK] Generated index with {len(metadata_list)} documents"
        )
        
        # Also save as JSON for programmatic access
        import json
        json_index = {
            "total_documents": len(metadata_list),
            "documents": [
                {
                    "filename": m.filename,
                    "title": m.title,
                    "topics": m.topics,
                    "keywords": m.keywords,
                    "estimated_words": m.estimated_words,
                    "source_file": m.source_file,
                }
                for m in metadata_list
            ]
        }
        
        json_file = self.config.output_base / "knowledge_index.json"
        json_file.write_text(json.dumps(json_index, indent=2), encoding="utf-8")
        
        self.logger.log_conversion(f"[OK] Saved JSON index to {json_file}")
        
        return index_file
