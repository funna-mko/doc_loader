"""
Main Document Parser Library class providing a unified API for document processing.

This module provides the primary interface for the Document Parser Library,
integrating all components into a simple, easy-to-use API.
"""

import logging
import time
from pathlib import Path
from typing import Dict, Any, Optional, Union, List

from .models.document import ParsedDocument
from .models.config import ExtractionConfig
from .models.analysis import FormattedOutput, ErrorResponse
from .parsers.factory import DocumentParserFactory, create_default_factory
from .ai.processing_engine import AIProcessingEngine, AIProcessingConfig
from .formatters.json_formatter import JSONFormatter
from .utils.config_loader import ConfigLoader
from .utils.error_handler import ErrorHandler
from .utils.exceptions import DocumentParserError, ConfigurationError


logger = logging.getLogger(__name__)


class DocumentParserLibrary:
    """
    Main library class providing a unified API for document processing.
    
    This class integrates all components of the document parser library:
    - Document parsing (Excel, Word, PDF)
    - AI-powered semantic extraction
    - Visual element analysis
    - JSON output formatting
    - Error handling and recovery
    
    Example usage:
        # Basic usage with default configuration
        library = DocumentParserLibrary()
        result = library.parse_document("document.xlsx")
        
        # Usage with custom configuration
        library = DocumentParserLibrary()
        result = library.parse_document("document.xlsx", config_path="config.json")
        
        # Usage with configuration dictionary
        config = {
            "target_fields": [
                {"name": "title", "type": "string", "required": True, "description": "Document title"}
            ]
        }
        result = library.parse_document("document.xlsx", config=config)
    """
    
    def __init__(
        self,
        parser_factory: Optional[DocumentParserFactory] = None,
        ai_config: Optional[AIProcessingConfig] = None,
        enable_logging: bool = True
    ):
        """
        Initialize the Document Parser Library.
        
        Args:
            parser_factory: Custom parser factory (uses default if None)
            ai_config: AI processing configuration (uses default if None)
            enable_logging: Whether to enable logging output
        """
        # Configure logging
        if enable_logging:
            self._setup_logging()
        
        # Initialize components
        self.parser_factory = parser_factory or create_default_factory()
        self.ai_engine = AIProcessingEngine(ai_config)
        self.json_formatter = JSONFormatter()
        self.error_handler = ErrorHandler()
        
        logger.info("Document Parser Library initialized successfully")
    
    def parse_document(
        self,
        file_path: str,
        config_path: Optional[str] = None,
        config: Optional[Union[Dict[str, Any], ExtractionConfig]] = None,
        output_path: Optional[str] = None
    ) -> Union[FormattedOutput, ErrorResponse]:
        """
        Parse a document and extract structured information.
        
        This is the main entry point for document processing. It handles the complete
        workflow from document parsing to structured output generation.
        
        Args:
            file_path: Path to the document file to process
            config_path: Path to JSON configuration file (optional)
            config: Configuration dictionary or ExtractionConfig object (optional)
            output_path: Path to save the output JSON file (optional)
            
        Returns:
            FormattedOutput with extracted data or ErrorResponse if processing failed
            
        Raises:
            DocumentParserError: If document processing fails completely
            ConfigurationError: If configuration is invalid
        """
        start_time = time.time()
        
        try:
            logger.info(f"Starting document processing: {file_path}")
            
            # Step 1: Load and validate configuration
            extraction_config = self._load_configuration(config_path, config)
            logger.info(f"Configuration loaded: {len(extraction_config.target_fields)} target fields")
            
            # Step 2: Parse the document
            parsed_document = self._parse_document(file_path)
            logger.info(f"Document parsed: {parsed_document.metadata.format.value} format")
            
            # Step 3: Extract semantic information using AI
            semantic_info = self.ai_engine.extract_semantic_info(parsed_document, extraction_config)
            logger.info("Semantic information extracted")
            
            # Step 4: Format output as JSON
            formatted_output = self.json_formatter.format(semantic_info, extraction_config)
            logger.info("Output formatted successfully")
            
            # Step 5: Add processing metadata
            processing_time = time.time() - start_time
            formatted_output.metadata.processing_time = processing_time
            formatted_output.metadata.library_version = self._get_library_version()
            
            # Step 6: Save output file if requested
            if output_path:
                self._save_output(formatted_output, output_path)
                logger.info(f"Output saved to: {output_path}")
            
            logger.info(f"Document processing completed successfully in {processing_time:.2f} seconds")
            return formatted_output
            
        except Exception as e:
            processing_time = time.time() - start_time
            logger.error(f"Document processing failed after {processing_time:.2f} seconds: {str(e)}")
            
            # Generate error response
            error_response = self.error_handler.handle_error(
                error=e,
                file_name=Path(file_path).name,
                processing_stage="document_processing",
                context={
                    "file_path": file_path,
                    "processing_time": processing_time
                }
            )
            
            # Save error response if output path was specified
            if output_path:
                try:
                    error_output_path = output_path.replace('.json', '_error.json')
                    self._save_error_response(error_response, error_output_path)
                    logger.info(f"Error response saved to: {error_output_path}")
                except Exception as save_error:
                    logger.error(f"Failed to save error response: {save_error}")
            
            return error_response
    
    def parse_multiple_documents(
        self,
        file_paths: List[str],
        config_path: Optional[str] = None,
        config: Optional[Union[Dict[str, Any], ExtractionConfig]] = None,
        output_directory: Optional[str] = None
    ) -> Dict[str, Union[FormattedOutput, ErrorResponse]]:
        """
        Parse multiple documents with the same configuration.
        
        Args:
            file_paths: List of document file paths to process
            config_path: Path to JSON configuration file (optional)
            config: Configuration dictionary or ExtractionConfig object (optional)
            output_directory: Directory to save output files (optional)
            
        Returns:
            Dictionary mapping file paths to processing results
        """
        logger.info(f"Starting batch processing of {len(file_paths)} documents")
        
        results = {}
        
        for file_path in file_paths:
            try:
                # Determine output path if directory specified
                output_path = None
                if output_directory:
                    file_name = Path(file_path).stem
                    output_path = str(Path(output_directory) / f"{file_name}_extracted.json")
                
                # Process document
                result = self.parse_document(file_path, config_path, config, output_path)
                results[file_path] = result
                
                logger.info(f"Processed: {file_path} - {'Success' if isinstance(result, FormattedOutput) else 'Error'}")
                
            except Exception as e:
                logger.error(f"Failed to process {file_path}: {str(e)}")
                error_response = self.error_handler.handle_error(
                    error=e,
                    file_name=Path(file_path).name,
                    processing_stage="batch_processing",
                    context={"file_path": file_path}
                )
                results[file_path] = error_response
        
        success_count = sum(1 for result in results.values() if isinstance(result, FormattedOutput))
        logger.info(f"Batch processing completed: {success_count}/{len(file_paths)} successful")
        
        return results
    
    def validate_configuration(
        self,
        config_path: Optional[str] = None,
        config: Optional[Union[Dict[str, Any], ExtractionConfig]] = None
    ) -> tuple[bool, Optional[str]]:
        """
        Validate extraction configuration without processing documents.
        
        Args:
            config_path: Path to JSON configuration file (optional)
            config: Configuration dictionary or ExtractionConfig object (optional)
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        try:
            self._load_configuration(config_path, config)
            return True, None
        except Exception as e:
            return False, str(e)
    
    def get_supported_formats(self) -> Dict[str, List[str]]:
        """
        Get information about supported document formats.
        
        Returns:
            Dictionary mapping format names to supported file extensions
        """
        supported = self.parser_factory.get_supported_formats()
        return {format_type.value: extensions for format_type, extensions in supported.items()}
    
    def get_processing_capabilities(self) -> Dict[str, Any]:
        """
        Get information about the library's processing capabilities.
        
        Returns:
            Dictionary describing available features and configurations
        """
        return {
            "library_version": self._get_library_version(),
            "supported_formats": self.get_supported_formats(),
            "ai_capabilities": self.ai_engine.get_processing_capabilities(),
            "features": {
                "semantic_extraction": True,
                "visual_element_analysis": True,
                "element_correlation": True,
                "multilingual_support": True,
                "batch_processing": True,
                "error_recovery": True,
                "confidence_scoring": True
            }
        }
    
    def create_sample_configuration(self, output_path: str) -> None:
        """
        Create a sample configuration file for reference.
        
        Args:
            output_path: Path where to save the sample configuration
            
        Raises:
            ConfigurationError: If file cannot be written
        """
        ConfigLoader.create_sample_config(output_path)
        logger.info(f"Sample configuration created: {output_path}")
    
    def _load_configuration(
        self,
        config_path: Optional[str],
        config: Optional[Union[Dict[str, Any], ExtractionConfig]]
    ) -> ExtractionConfig:
        """Load and validate extraction configuration from various sources."""
        if config_path:
            return ConfigLoader.load_from_file(config_path)
        elif config:
            if isinstance(config, ExtractionConfig):
                return config
            elif isinstance(config, dict):
                return ConfigLoader.load_from_dict(config)
            else:
                raise ConfigurationError(f"Invalid configuration type: {type(config)}")
        else:
            # Return default configuration
            return self._get_default_configuration()
    
    def _get_default_configuration(self) -> ExtractionConfig:
        """Get default extraction configuration."""
        default_config = {
            "target_fields": [
                {
                    "name": "document_title",
                    "type": "string",
                    "required": False,
                    "description": "The main title of the document",
                    "extraction_hints": ["title", "heading", "タイトル"]
                },
                {
                    "name": "document_purpose",
                    "type": "string",
                    "required": False,
                    "description": "The purpose or objective of the document",
                    "extraction_hints": ["purpose", "objective", "目的"]
                },
                {
                    "name": "functional_overview",
                    "type": "array",
                    "required": False,
                    "description": "List of main functions or features",
                    "extraction_hints": ["function", "feature", "機能"]
                }
            ],
            "confidence_threshold": 0.5,
            "fallback_strategy": "partial"
        }
        return ConfigLoader.load_from_dict(default_config, "default_configuration")
    
    def _parse_document(self, file_path: str) -> ParsedDocument:
        """Parse document using appropriate parser."""
        if not Path(file_path).exists():
            raise DocumentParserError(f"File not found: {file_path}")
        
        parser = self.parser_factory.create_parser(file_path)
        return parser.parse(file_path)
    
    def _save_output(self, output: FormattedOutput, output_path: str) -> None:
        """Save formatted output to JSON file."""
        import json
        
        # Ensure output directory exists
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        
        # Convert to dictionary and save
        output_dict = output.model_dump()
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(output_dict, f, indent=2, ensure_ascii=False, default=str)
    
    def _save_error_response(self, error_response: ErrorResponse, output_path: str) -> None:
        """Save error response to JSON file."""
        import json
        from dataclasses import asdict
        
        # Ensure output directory exists
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        
        # Convert to dictionary and save
        error_dict = asdict(error_response)
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(error_dict, f, indent=2, ensure_ascii=False, default=str)
    
    def _get_library_version(self) -> str:
        """Get library version."""
        try:
            from . import __version__
            return __version__
        except ImportError:
            return "unknown"
    
    def _setup_logging(self) -> None:
        """Setup logging configuration."""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.StreamHandler()
            ]
        )


# Convenience functions for simple usage
def parse_document(
    file_path: str,
    config_path: Optional[str] = None,
    config: Optional[Union[Dict[str, Any], ExtractionConfig]] = None,
    output_path: Optional[str] = None
) -> Union[FormattedOutput, ErrorResponse]:
    """
    Convenience function to parse a single document.
    
    Args:
        file_path: Path to the document file to process
        config_path: Path to JSON configuration file (optional)
        config: Configuration dictionary or ExtractionConfig object (optional)
        output_path: Path to save the output JSON file (optional)
        
    Returns:
        FormattedOutput with extracted data or ErrorResponse if processing failed
    """
    library = DocumentParserLibrary()
    return library.parse_document(file_path, config_path, config, output_path)


def create_sample_config(output_path: str) -> None:
    """
    Convenience function to create a sample configuration file.
    
    Args:
        output_path: Path where to save the sample configuration
    """
    library = DocumentParserLibrary()
    library.create_sample_configuration(output_path)