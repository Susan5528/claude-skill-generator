"""Markdown cleaning and normalization."""

import re
from pathlib import Path
from typing import List
from dataclasses import dataclass

from config import PipelineConfig
from logger import get_pipeline_logger


@dataclass
class CleaningStats:
    """Statistics from cleaning operations."""

    lines_removed: int = 0
    blank_lines_reduced: int = 0
    headers_normalized: int = 0
    artifacts_removed: int = 0
    paragraphs_reconstructed: int = 0


class MarkdownCleaner:
    """Clean and normalize Markdown documents."""
    
    def __init__(self, config: PipelineConfig):
        """Initialize cleaner with configuration."""
        self.config = config
        self.logger = get_pipeline_logger(config.logs_folder, config.log_level)
    
    def clean_text(self, text: str) -> tuple[str, CleaningStats]:
        """
        Clean Markdown text by removing noise and normalizing.
        
        Returns:
            Tuple of (cleaned_text, statistics)
        """
        stats = CleaningStats()
        lines = text.split("\n")
        original_count = len(lines)
        
        # Remove OCR artifacts and noise
        lines = self._remove_ocr_artifacts(lines, stats)
        
        # Remove page numbers and common footers/headers
        lines = self._remove_page_markers(lines, stats)

        # Normalize headers
        lines = self._normalize_headers(lines, stats)

        # Rejoin PDF-wrapped sentence fragments into complete sentences
        lines = self._reconstruct_paragraphs(lines, stats)

        # Remove excessive blank lines
        lines = self._reduce_blank_lines(lines, stats)
        
        # Remove unnecessary separators and lines
        lines = self._remove_unnecessary_separators(lines, stats)
        
        # Clean up whitespace
        lines = self._clean_whitespace(lines)
        
        stats.lines_removed = original_count - len(lines)
        
        return "\n".join(lines), stats
    
    def _remove_ocr_artifacts(self, lines: List[str], stats: CleaningStats) -> List[str]:
        """Remove common OCR artifacts."""
        cleaned = []
        
        for line in lines:
            # Skip lines that are all special characters (likely artifacts)
            if re.match(r"^[\s\-_\*\|\.]+$", line):
                stats.artifacts_removed += 1
                continue
            
            # Remove lines with excessive symbols (30+ consecutive non-alphanumeric chars)
            if re.search(r"[^\w\s]{20,}", line):
                stats.artifacts_removed += 1
                continue
            
            cleaned.append(line)
        
        return cleaned
    
    def _remove_page_markers(self, lines: List[str], stats: CleaningStats) -> List[str]:
        """Remove page numbers, headers, and footers."""
        cleaned = []
        
        for line in lines:
            # Skip standalone page numbers
            if re.match(r"^\s*\d+\s*$", line):
                stats.artifacts_removed += 1
                continue
            
            # Skip common footer patterns
            if re.match(r"^\s*(Page \d+|Copyright|©|\[Page).*", line, re.IGNORECASE):
                stats.artifacts_removed += 1
                continue
            
            # Skip lines with just page break markers
            if re.match(r"^(---\s*)?~{10,}(---)?$", line):
                stats.artifacts_removed += 1
                continue
            
            cleaned.append(line)
        
        return cleaned
    
    def _normalize_headers(self, lines: List[str], stats: CleaningStats) -> List[str]:
        """Normalize and fix header formatting."""
        cleaned = []
        prev_was_underline = False
        
        for i, line in enumerate(lines):
            # Detect underline-style headers and convert to markdown
            if i > 0 and re.match(r"^(=+|-+)$", line.strip()):
                # Look at the previous line
                if cleaned and not cleaned[-1].startswith("#"):
                    prev_line = cleaned[-1]
                    underline_char = line.strip()[0]
                    
                    # Determine header level
                    if underline_char == "=":
                        level = 1
                    else:
                        level = 2
                    
                    # Replace previous line with markdown header
                    cleaned[-1] = "#" * level + " " + prev_line
                    stats.headers_normalized += 1
                    prev_was_underline = True
                    continue
            
            # Skip consecutive underlines
            if prev_was_underline and re.match(r"^(=+|-+)$", line.strip()):
                continue
            
            cleaned.append(line)
            prev_was_underline = False
        
        return cleaned
    
    def _is_structural_line(self, line: str) -> bool:
        """Check if a line is Markdown structure that must not be merged into prose."""
        stripped = line.strip()

        if stripped.startswith("#"):
            return True

        if stripped.startswith(">"):
            return True

        if re.match(r"^[-*+]\s+", stripped):
            return True

        if re.match(r"^\d+[\.\)]\s+", stripped):
            return True

        if stripped.count("|") >= 2:
            return True

        if re.match(r"^(=+|-+)$", stripped):
            return True

        if re.match(r"^(\*{3,}|_{3,}|-{3,})$", stripped):
            return True

        if stripped.startswith("http://") or stripped.startswith("https://"):
            return True

        return False

    def _reconstruct_paragraphs(self, lines: List[str], stats: CleaningStats) -> List[str]:
        """
        Rejoin PDF-wrapped sentence fragments into complete sentences.

        MarkItDown's PDF extraction frequently emits one sentence fragment per
        line, separated by blank lines, instead of full sentences or
        paragraphs. This merges consecutive plain-text fragments (with a
        single space) until a sentence-ending punctuation mark is reached, so
        that no words are added, removed, or reordered - only rejoined.
        Markdown structure (headers, lists, blockquotes, tables, code fences,
        separators, bare URLs) is left untouched.
        """
        result: List[str] = []
        buffer: List[str] = []
        in_code_block = False
        seen_content_line = False

        def flush() -> None:
            if buffer:
                merged = re.sub(r"\s+", " ", " ".join(buffer)).strip()
                if merged:
                    result.append(merged)
                    result.append("")
                    stats.paragraphs_reconstructed += 1
                buffer.clear()

        for line in lines:
            stripped = line.strip()

            if stripped.startswith("```") or stripped.startswith("~~~"):
                flush()
                result.append(line)
                in_code_block = not in_code_block
                seen_content_line = True
                continue

            if in_code_block:
                result.append(line)
                continue

            if not stripped:
                continue

            if self._is_structural_line(line):
                flush()
                result.append(line)
                result.append("")
                seen_content_line = True
                continue

            # The document's first content line is treated as its title
            # (structurer.py and indexer.py both fall back to "first
            # non-empty line" as the title) and is kept on its own line
            # rather than merged into the opening paragraph, even though it
            # rarely ends in sentence-terminal punctuation.
            if not seen_content_line:
                result.append(stripped)
                result.append("")
                seen_content_line = True
                continue

            buffer.append(stripped)

            if re.search(r"[.!?]['\")\]]*$", stripped):
                flush()

        flush()

        return result

    def _reduce_blank_lines(self, lines: List[str], stats: CleaningStats) -> List[str]:
        """Reduce excessive blank lines to maximum of 2 consecutive."""
        cleaned = []
        blank_count = 0
        
        for line in lines:
            if not line.strip():
                blank_count += 1
                if blank_count <= 2:
                    cleaned.append(line)
                else:
                    stats.blank_lines_reduced += 1
            else:
                blank_count = 0
                cleaned.append(line)
        
        return cleaned
    
    def _remove_unnecessary_separators(self, lines: List[str], stats: CleaningStats) -> List[str]:
        """Remove decorative separators and unnecessary lines."""
        cleaned = []
        
        for line in lines:
            # Skip multiple consecutive decorative separators
            if re.match(r"^(\*{3,}|_{3,}|-{3,})$", line.strip()):
                # Only keep if the previous line wasn't a separator
                if cleaned and not re.match(r"^(\*{3,}|_{3,}|-{3,})$", cleaned[-1].strip()):
                    cleaned.append(line)
                else:
                    stats.artifacts_removed += 1
                continue
            
            cleaned.append(line)
        
        return cleaned
    
    def _clean_whitespace(self, lines: List[str]) -> List[str]:
        """Clean up trailing whitespace and normalize indentation."""
        cleaned = []
        
        for line in lines:
            # Remove trailing whitespace but preserve intentional indentation
            line = line.rstrip()
            cleaned.append(line)
        
        return cleaned
    
    def clean_file(self, source_file: Path, target_file: Path) -> bool:
        """Clean a single Markdown file."""
        try:
            content = source_file.read_text(encoding="utf-8")
            cleaned_content, stats = self.clean_text(content)
            
            target_file.parent.mkdir(parents=True, exist_ok=True)
            target_file.write_text(cleaned_content, encoding="utf-8")
            
            relative_source = source_file.relative_to(self.config.markdown_folder)
            relative_target = target_file.relative_to(self.config.output_base)
            
            self.logger.log_conversion(
                f"[OK] Cleaned: {relative_source} -> {relative_target} "
                f"({stats.lines_removed} lines removed, "
                f"{stats.blank_lines_reduced} blank lines reduced)"
            )
            
            return True
        
        except Exception as e:
            self.logger.log_error(f"Failed to clean {source_file}: {e}")
            return False
    
    def clean_recursive(self) -> tuple[int, int]:
        """
        Recursively clean all Markdown files.
        
        Returns:
            Tuple of (successful_cleans, failed_cleans)
        """
        success_count = 0
        failed_count = 0
        
        self.logger.log_info(f"Starting cleaning from: {self.config.markdown_folder}")
        
        # Find all markdown files
        files_to_clean: List[Path] = []
        
        for source_file in self.config.markdown_folder.rglob("*.md"):
            relative_path = source_file.relative_to(self.config.markdown_folder)
            target_file = self.config.clean_markdown_folder / relative_path
            
            if self.config.force_overwrite or not target_file.exists():
                files_to_clean.append(source_file)
        
        total_files = len(files_to_clean)
        self.logger.log_info(f"Found {total_files} files to clean")
        
        for idx, source_file in enumerate(files_to_clean, 1):
            relative_path = source_file.relative_to(self.config.markdown_folder)
            print(f"  [{idx}/{total_files}] Cleaning: {relative_path}")
            
            target_file = self.config.clean_markdown_folder / relative_path
            
            if self.clean_file(source_file, target_file):
                success_count += 1
            else:
                failed_count += 1
        
        self.logger.log_info(
            f"Cleaning complete: {success_count} succeeded, {failed_count} failed"
        )
        
        return success_count, failed_count
