"""Logging utilities for the document processing pipeline."""

import logging
from pathlib import Path
from datetime import datetime
from typing import Optional


class PipelineLogger:
    """Centralized logging for the pipeline with file outputs."""
    
    def __init__(self, logs_folder: Path, level: str = "INFO"):
        """Initialize logger with file and console handlers."""
        self.logs_folder = Path(logs_folder)
        self.logs_folder.mkdir(parents=True, exist_ok=True)
        
        self.level = getattr(logging, level)
        self.setup_loggers()
    
    def setup_loggers(self) -> None:
        """Setup main loggers for different components."""
        # Setup conversion logger
        self.conversion_logger = self._create_logger(
            "conversion",
            self.logs_folder / "conversion.log"
        )
        
        # Setup error logger
        self.error_logger = self._create_logger(
            "errors",
            self.logs_folder / "errors.log",
            level=logging.ERROR
        )
        
        # Setup general logger
        self.general_logger = self._create_logger(
            "pipeline",
            self.logs_folder / "pipeline.log"
        )
    
    def _create_logger(
        self,
        name: str,
        filepath: Path,
        level: Optional[int] = None
    ) -> logging.Logger:
        """Create a logger with file and console handlers."""
        logger = logging.getLogger(name)
        logger.setLevel(level or self.level)
        
        # Remove existing handlers to avoid duplicates
        logger.handlers.clear()
        
        # File handler
        file_handler = logging.FileHandler(filepath)
        file_handler.setLevel(level or self.level)
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(level or self.level)
        
        # Formatter
        formatter = logging.Formatter(
            "[%(asctime)s] %(levelname)s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        logger.addHandler(file_handler)
        logger.addHandler(console_handler)
        
        return logger
    
    def log_conversion(self, message: str) -> None:
        """Log a conversion event."""
        self.conversion_logger.info(message)
    
    def log_error(self, message: str) -> None:
        """Log an error event."""
        self.error_logger.error(message)
    
    def log_info(self, message: str) -> None:
        """Log an info event."""
        self.general_logger.info(message)
    
    def log_warning(self, message: str) -> None:
        """Log a warning event."""
        self.general_logger.warning(message)


# Global logger instance (lazy-loaded)
_logger_instance: Optional[PipelineLogger] = None


def get_pipeline_logger(logs_folder: Path, level: str = "INFO") -> PipelineLogger:
    """Get or create the global pipeline logger."""
    global _logger_instance
    if _logger_instance is None:
        _logger_instance = PipelineLogger(logs_folder, level)
    return _logger_instance


def reset_logger() -> None:
    """Reset the global logger instance (useful for testing)."""
    global _logger_instance
    _logger_instance = None
