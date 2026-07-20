"""Document conversion using MarkItDown library."""

from pathlib import Path
from typing import Optional, List
import sys

try:
    from markitdown import MarkItDown
except ImportError:
    print("Error: markitdown library not installed.")
    print("Install it with: pip install 'markitdown[all]'")
    sys.exit(1)

from config import PipelineConfig
from logger import get_pipeline_logger


class DocumentConverter:
    """Convert documents to Markdown using MarkItDown."""
    
    def __init__(self, config: PipelineConfig):
        """Initialize converter with configuration."""
        self.config = config
        self.logger = get_pipeline_logger(config.logs_folder, config.log_level)
    
    def should_convert(self, source_file: Path, target_file: Path) -> bool:
        """Determine if a file should be converted."""
        if not target_file.exists():
            return True
        
        if self.config.force_overwrite:
            return True
        
        if self.config.skip_existing:
            return False
        
        # Check if source is newer than target
        source_mtime = source_file.stat().st_mtime
        target_mtime = target_file.stat().st_mtime
        return source_mtime > target_mtime
    
    def convert_file(self, source_file: Path) -> Optional[str]:
        """Convert a single file to Markdown."""
        try:
            if source_file.suffix.lower() not in self.config.supported_extensions:
                return None
            
            md = MarkItDown()
            result = md.convert_local(source_file)
            return result.text_content
        
        except Exception as e:
            self.logger.log_error(
                f"Failed to convert {source_file}: {e}"
            )
            return None
    
    def convert_recursive(self) -> tuple[int, int]:
        """
        Recursively convert all documents in input folder.
        
        Returns:
            Tuple of (successful_conversions, failed_conversions)
        """
        success_count = 0
        failed_count = 0
        
        self.logger.log_info(f"Starting conversion from: {self.config.input_folder}")
        
        # Find all documents recursively
        files_to_convert: List[tuple[Path, Path]] = []
        
        for source_file in self.config.input_folder.rglob("*"):
            if not source_file.is_file():
                continue
            
            if source_file.suffix.lower() not in self.config.supported_extensions:
                continue
            
            # Calculate relative path and target location
            relative_path = source_file.relative_to(self.config.input_folder)
            target_file = self.config.markdown_folder / relative_path.with_suffix(".md")
            
            if self.should_convert(source_file, target_file):
                files_to_convert.append((source_file, target_file))
        
        total_files = len(files_to_convert)
        self.logger.log_info(f"Found {total_files} documents to process")
        
        for idx, (source_file, target_file) in enumerate(files_to_convert, 1):
            relative_path = source_file.relative_to(self.config.input_folder)
            print(f"  [{idx}/{total_files}] Converting: {relative_path}")
            
            # Create parent directory
            target_file.parent.mkdir(parents=True, exist_ok=True)
            
            # Convert file
            content = self.convert_file(source_file)
            
            if content is not None:
                try:
                    target_file.write_text(content, encoding="utf-8")
                    success_count += 1
                    self.logger.log_conversion(
                        f"[OK] Converted: {relative_path} -> {target_file.relative_to(self.config.output_base)}"
                    )
                except Exception as e:
                    failed_count += 1
                    self.logger.log_error(
                        f"Failed to write {target_file}: {e}"
                    )
            else:
                failed_count += 1
        
        self.logger.log_info(
            f"Conversion complete: {success_count} succeeded, {failed_count} failed"
        )
        
        return success_count, failed_count
