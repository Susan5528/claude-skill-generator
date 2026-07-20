"""Command-line interface for the document processing pipeline."""

import argparse
import sys
from pathlib import Path

from config import PipelineConfig
from logger import get_pipeline_logger
from converter import DocumentConverter
from cleaner import MarkdownCleaner
from structurer import MarkdownStructurer
from indexer import KnowledgeIndexer
from skill_builder import SkillBuilder


def parse_arguments() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Convert and process documents for Claude Skills",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py --all
  python main.py --convert --clean
  python main.py --structure --force
  python main.py --all --force --log-level DEBUG
        """
    )
    
    # Configuration options
    parser.add_argument(
        "--input",
        type=Path,
        default="knowledge",
        help="Input folder with documents (default: knowledge)"
    )
    
    parser.add_argument(
        "--output",
        type=Path,
        default=".",
        help="Output base folder (default: current directory)"
    )
    
    parser.add_argument(
        "--config",
        type=Path,
        help="Load configuration from JSON file"
    )
    
    # Processing stages
    parser.add_argument(
        "--convert",
        action="store_true",
        help="Convert documents to Markdown"
    )
    
    parser.add_argument(
        "--clean",
        action="store_true",
        help="Clean Markdown files"
    )
    
    parser.add_argument(
        "--structure",
        action="store_true",
        help="Structure Markdown for LLM consumption"
    )
    
    parser.add_argument(
        "--index",
        action="store_true",
        help="Generate knowledge index"
    )
    
    parser.add_argument(
        "--skill",
        action="store_true",
        help="Build Claude Skill folder"
    )
    
    parser.add_argument(
        "--all",
        action="store_true",
        help="Run all processing steps"
    )
    
    # Behavior options
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force overwrite existing files"
    )
    
    parser.add_argument(
        "--skip-existing",
        action="store_true",
        default=True,
        help="Skip files that already exist (default)"
    )
    
    parser.add_argument(
        "--no-skip",
        action="store_false",
        dest="skip_existing",
        help="Don't skip existing files (check modification times)"
    )
    
    # Logging
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="Logging level (default: INFO)"
    )
    
    return parser.parse_args()


def print_banner() -> None:
    """Print welcome banner."""
    print("\n" + "="*60)
    print("  Document Processing Pipeline for Claude Skills")
    print("="*60 + "\n")


def print_summary(
    conversions: tuple[int, int],
    cleaning: tuple[int, int],
    structuring: tuple[int, int],
    indexing: bool,
    skill: bool
) -> None:
    """Print summary of processing."""
    print("\n" + "="*60)
    print("  PROCESSING SUMMARY")
    print("="*60)
    
    if conversions[0] > 0 or conversions[1] > 0:
        print(f"Conversion:  {conversions[0]} succeeded, {conversions[1]} failed")
    
    if cleaning[0] > 0 or cleaning[1] > 0:
        print(f"Cleaning:    {cleaning[0]} succeeded, {cleaning[1]} failed")
    
    if structuring[0] > 0 or structuring[1] > 0:
        print(f"Structuring: {structuring[0]} succeeded, {structuring[1]} failed")
    
    if indexing:
        print("Indexing:    [OK] Complete")
    
    if skill:
        print("Skill:       [OK] Built")
    
    print("="*60 + "\n")


def main() -> int:
    """Main entry point."""
    print_banner()
    
    args = parse_arguments()
    
    try:
        # Load or create configuration
        if args.config:
            print(f"Loading configuration from: {args.config}")
            config = PipelineConfig.load_from_file(args.config)
        else:
            config = PipelineConfig(
                input_folder=args.input,
                output_base=args.output,
                force_overwrite=args.force,
                skip_existing=args.skip_existing,
                log_level=args.log_level
            )
        
        # Create output directories
        print("Creating output directories...")
        config.create_output_directories()
        
        # Get logger
        logger = get_pipeline_logger(config.logs_folder, config.log_level)
        logger.log_info("Pipeline started")
        logger.log_info(f"Configuration: {config.to_dict()}")
        
        # Determine what to run
        stages_to_run = []
        if args.all:
            stages_to_run = ["convert", "clean", "structure", "index", "skill"]
        else:
            if args.convert:
                stages_to_run.append("convert")
            if args.clean:
                stages_to_run.append("clean")
            if args.structure:
                stages_to_run.append("structure")
            if args.index:
                stages_to_run.append("index")
            if args.skill:
                stages_to_run.append("skill")
        
        # If no stages specified, run all
        if not stages_to_run:
            print("No stages specified. Use --all or specify stages.")
            print("Run 'python main.py --help' for options.\n")
            stages_to_run = ["convert", "clean", "structure", "index", "skill"]
            print(f"Running all stages by default...\n")
        
        # Track results
        conversions = (0, 0)
        cleaning = (0, 0)
        structuring = (0, 0)
        indexing_done = False
        skill_done = False
        
        # Execute stages
        if "convert" in stages_to_run:
            print("\n--- Step 1: Document Conversion ---\n")
            converter = DocumentConverter(config)
            conversions = converter.convert_recursive()
            print()
        
        if "clean" in stages_to_run:
            print("\n--- Step 2: Markdown Cleaning ---\n")
            cleaner = MarkdownCleaner(config)
            cleaning = cleaner.clean_recursive()
            print()
        
        if "structure" in stages_to_run:
            print("\n--- Step 3: Document Structuring ---\n")
            structurer = MarkdownStructurer(config)
            structuring = structurer.structure_recursive()
            print()
        
        if "index" in stages_to_run:
            print("\n--- Step 4: Generating Index ---\n")
            indexer = KnowledgeIndexer(config)
            index_path = indexer.generate_index()
            print(f"  Index generated: {index_path.relative_to(config.output_base)}\n")
            indexing_done = True
        
        if "skill" in stages_to_run:
            print("\n--- Step 5: Building Claude Skill ---\n")
            skill_builder = SkillBuilder(config)
            skill_path = skill_builder.build_skill()
            print(f"  Skill built: {skill_path.relative_to(config.output_base)}\n")
            skill_done = True
        
        # Print summary
        print_summary(conversions, cleaning, structuring, indexing_done, skill_done)
        
        logger.log_info("Pipeline completed successfully")
        
        return 0
    
    except FileNotFoundError as e:
        print(f"Error: {e}\n", file=sys.stderr)
        return 1
    
    except Exception as e:
        print(f"Error: {e}\n", file=sys.stderr)
        logger.log_error(f"Pipeline failed: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
