"""Configuration management for the document processing pipeline."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Set
import json
import logging


@dataclass
class PipelineConfig:
    """Configuration for the document processing pipeline."""
    
    # Input and output paths
    input_folder: Path = Path("knowledge")
    output_base: Path = Path(".")
    markdown_folder: Path = field(init=False)
    clean_markdown_folder: Path = field(init=False)
    structured_folder: Path = field(init=False)
    claude_skill_folder: Path = field(init=False)
    logs_folder: Path = field(init=False)
    
    # Supported file extensions
    supported_extensions: Set[str] = field(default_factory=lambda: {
        ".pdf", ".docx", ".doc", ".pptx", ".xlsx", ".xls", ".txt"
    })
    
    # Behavior settings
    force_overwrite: bool = False
    skip_existing: bool = True
    log_level: str = "INFO"
    
    def __post_init__(self):
        """Initialize derived paths."""
        self.input_folder = Path(self.input_folder)
        self.output_base = Path(self.output_base)
        
        self.markdown_folder = self.output_base / "markdown"
        self.clean_markdown_folder = self.output_base / "clean_markdown"
        self.structured_folder = self.output_base / "structured"
        self.claude_skill_folder = self.output_base / "claude_skill"
        self.logs_folder = self.output_base / "logs"
        
        # Ensure input folder exists
        if not self.input_folder.exists():
            raise FileNotFoundError(f"Input folder not found: {self.input_folder}")
    
    def create_output_directories(self) -> None:
        """Create all necessary output directories."""
        for folder in [
            self.markdown_folder,
            self.clean_markdown_folder,
            self.structured_folder,
            self.claude_skill_folder / "knowledge",
            self.logs_folder,
        ]:
            folder.mkdir(parents=True, exist_ok=True)
    
    def to_dict(self) -> dict:
        """Convert configuration to dictionary."""
        return {
            "input_folder": str(self.input_folder),
            "output_base": str(self.output_base),
            "markdown_folder": str(self.markdown_folder),
            "clean_markdown_folder": str(self.clean_markdown_folder),
            "structured_folder": str(self.structured_folder),
            "claude_skill_folder": str(self.claude_skill_folder),
            "logs_folder": str(self.logs_folder),
            "supported_extensions": list(self.supported_extensions),
            "force_overwrite": self.force_overwrite,
            "skip_existing": self.skip_existing,
            "log_level": self.log_level,
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "PipelineConfig":
        """Create configuration from dictionary."""
        return cls(
            input_folder=Path(data.get("input_folder", "knowledge")),
            output_base=Path(data.get("output_base", ".")),
            supported_extensions=set(data.get("supported_extensions", cls.__dataclass_fields__["supported_extensions"].default_factory())),
            force_overwrite=data.get("force_overwrite", False),
            skip_existing=data.get("skip_existing", True),
            log_level=data.get("log_level", "INFO"),
        )
    
    def save_to_file(self, filepath: Path) -> None:
        """Save configuration to JSON file."""
        filepath.parent.mkdir(parents=True, exist_ok=True)
        with open(filepath, "w") as f:
            json.dump(self.to_dict(), f, indent=2)
    
    @classmethod
    def load_from_file(cls, filepath: Path) -> "PipelineConfig":
        """Load configuration from JSON file."""
        with open(filepath, "r") as f:
            data = json.load(f)
        return cls.from_dict(data)


def get_logger(name: str, level: str = "INFO") -> logging.Logger:
    """Get a configured logger instance."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    
    logger.setLevel(getattr(logging, level))
    return logger
