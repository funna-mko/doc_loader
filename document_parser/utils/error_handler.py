"""
Comprehensive error handling system for document parser library.

This module provides error classification, diagnostic information collection,
and solution suggestions for various types of processing errors.
"""

import traceback
import sys
from datetime import datetime
from typing import Dict, List, Optional, Any, Union, Type
from pathlib import Path
import logging

from ..models.analysis import ErrorType, ErrorDetails, ErrorResponse, FormattedOutput
from .exceptions import (
    DocumentParserError, UnsupportedFormatError, ParseError,
    ConfigurationError, ExtractionError, ValidationError
)


class ErrorClassifier:
    """Classifies errors into predefined categories and provides diagnostic information."""
    
    # Error code mappings
    ERROR_CODES = {
        # Format errors (1000-1999)
        ErrorType.FORMAT: {
            "unsupported_format": "1001",
            "corrupted_file": "1002", 
            "invalid_structure": "1003",
            "encoding_error": "1004",
            "file_not_found": "1005",
            "permission_denied": "1006",
            "file_too_large": "1007",
            "empty_file": "1008"
        },
        
        # Configuration errors (2000-2999)
        ErrorType.CONFIG: {
            "invalid_config_format": "2001",
            "missing_required_field": "2002",
            "invalid_field_type": "2003",
            "invalid_threshold": "2004",
            "conflicting_settings": "2005",
            "unsupported_extraction_type": "2006",
            "invalid_fallback_strategy": "2007"
        },
        
        # Content errors (3000-3999)
        ErrorType.CONTENT: {
            "insufficient_content": "3001",
            "no_extractable_text": "3002",
            "missing_target_fields": "3003",
            "ambiguous_content": "3004",
            "low_quality_images": "3005",
            "unreadable_text": "3006",
            "missing_semantic_info": "3007"
        },
        
        # Processing errors (4000-4999)
        ErrorType.PROCESSING: {
            "ocr_failure": "4001",
            "ai_model_error": "4002",
            "image_analysis_failure": "4003",
            "text_analysis_failure": "4004",
            "correlation_failure": "4005",
            "memory_error": "4006",
            "timeout_error": "4007",
            "dependency_error": "4008"
        },
        
        # Output errors (5000-5999)
        ErrorType.OUTPUT: {
            "json_serialization_error": "5001",
            "validation_failure": "5002",
            "formatting_error": "5003",
            "encoding_output_error": "5004",
            "file_write_error": "5005",
            "schema_mismatch": "5006"
        }
    }
    
    # Solution suggestions for each error type
    SOLUTIONS = {
        # Format error solutions
        "1001": [
            "Ensure the file has a supported extension (.xlsx, .docx, .pdf)",
            "Check if the file is actually in the expected format",
            "Try converting the file to a supported format"
        ],
        "1002": [
            "Verify the file is not corrupted by opening it in the original application",
            "Try re-downloading or re-creating the file",
            "Check if the file was properly transferred or copied"
        ],
        "1003": [
            "Ensure the document follows standard format conventions",
            "Check for unusual formatting or embedded objects",
            "Try saving the document in a newer format version"
        ],
        "1004": [
            "Check the file encoding (UTF-8 is recommended)",
            "Try opening the file with different encoding settings",
            "Ensure special characters are properly encoded"
        ],
        "1005": [
            "Verify the file path is correct",
            "Check if the file exists at the specified location",
            "Ensure the file has not been moved or deleted"
        ],
        "1006": [
            "Check file permissions and ensure read access",
            "Run the application with appropriate privileges",
            "Verify the file is not locked by another application"
        ],
        "1007": [
            "Consider splitting large documents into smaller parts",
            "Increase memory allocation if possible",
            "Use a more powerful processing environment"
        ],
        "1008": [
            "Verify the file contains actual content",
            "Check if the file was properly created or saved",
            "Ensure the file is not a placeholder or template"
        ],
        
        # Configuration error solutions
        "2001": [
            "Validate the JSON configuration file syntax",
            "Check for missing commas, brackets, or quotes",
            "Use a JSON validator to identify formatting issues"
        ],
        "2002": [
            "Add the missing required fields to the configuration",
            "Check the configuration schema documentation",
            "Ensure all mandatory parameters are specified"
        ],
        "2003": [
            "Verify field types match expected values (string, number, array, object)",
            "Check the configuration documentation for valid field types",
            "Ensure data types are consistent throughout the configuration"
        ],
        "2004": [
            "Set confidence threshold between 0.0 and 1.0",
            "Consider using a lower threshold for more results",
            "Use a higher threshold for more precise results"
        ],
        "2005": [
            "Review configuration settings for conflicts",
            "Ensure fallback strategy matches field requirements",
            "Check for contradictory extraction parameters"
        ],
        "2006": [
            "Use supported extraction types from the documentation",
            "Check available extraction methods for your document type",
            "Consider using a more general extraction approach"
        ],
        "2007": [
            "Use valid fallback strategies: 'error', 'partial', or 'skip'",
            "Choose 'partial' for best results with incomplete data",
            "Use 'error' for strict validation requirements"
        ],
        
        # Content error solutions
        "3001": [
            "Ensure the document contains sufficient text and visual content",
            "Check if the document is complete and not a draft",
            "Consider using a different document with more content"
        ],
        "3002": [
            "Verify the document contains readable text",
            "Check if text is embedded as images (may need OCR)",
            "Ensure the document is not password-protected"
        ],
        "3003": [
            "Review the extraction configuration to match document content",
            "Check if the target fields exist in the document",
            "Consider using more general field definitions"
        ],
        "3004": [
            "Provide more specific extraction hints in the configuration",
            "Use additional context or keywords to clarify requirements",
            "Consider manual review of ambiguous content"
        ],
        "3005": [
            "Use higher resolution images if possible",
            "Improve image quality through preprocessing",
            "Consider manual transcription for critical content"
        ],
        "3006": [
            "Check image quality and resolution",
            "Try different OCR engines or settings",
            "Consider preprocessing images to improve readability"
        ],
        "3007": [
            "Ensure the document contains meaningful semantic content",
            "Add more descriptive text or context to the document",
            "Consider using a different document type or format"
        ],
        
        # Processing error solutions
        "4001": [
            "Check OCR engine installation and configuration",
            "Try different OCR settings or engines",
            "Improve image quality before OCR processing"
        ],
        "4002": [
            "Verify AI model dependencies are installed",
            "Check internet connection for cloud-based models",
            "Try using alternative AI processing methods"
        ],
        "4003": [
            "Check image format compatibility",
            "Verify image analysis dependencies are installed",
            "Try preprocessing images before analysis"
        ],
        "4004": [
            "Check text analysis model availability",
            "Verify natural language processing dependencies",
            "Try using simpler text analysis methods"
        ],
        "4005": [
            "Review element correlation algorithms",
            "Check if text and visual elements are properly extracted",
            "Consider manual correlation for complex documents"
        ],
        "4006": [
            "Increase available memory for processing",
            "Process smaller documents or sections",
            "Optimize processing parameters to reduce memory usage"
        ],
        "4007": [
            "Increase processing timeout limits",
            "Process documents in smaller chunks",
            "Use more efficient processing algorithms"
        ],
        "4008": [
            "Install missing dependencies",
            "Check dependency versions for compatibility",
            "Update or reinstall required packages"
        ],
        
        # Output error solutions
        "5001": [
            "Check for non-serializable objects in the output",
            "Ensure all data types are JSON-compatible",
            "Review custom field definitions for serialization issues"
        ],
        "5002": [
            "Review output validation rules",
            "Check if all required fields are present",
            "Verify data types match expected schema"
        ],
        "5003": [
            "Check output formatting configuration",
            "Verify template or format specifications",
            "Ensure formatting rules are consistent"
        ],
        "5004": [
            "Check output encoding settings",
            "Use UTF-8 encoding for international characters",
            "Verify character encoding compatibility"
        ],
        "5005": [
            "Check output file path and permissions",
            "Ensure output directory exists and is writable",
            "Verify disk space availability"
        ],
        "5006": [
            "Review output schema requirements",
            "Check if output structure matches expected format",
            "Validate schema definitions and constraints"
        ]
    }
    
    @classmethod
    def classify_error(cls, error: Exception, context: Dict[str, Any] = None) -> tuple[ErrorType, str]:
        """
        Classify an error and return its type and specific error code.
        
        Args:
            error: The exception that occurred
            context: Additional context information
            
        Returns:
            Tuple of (ErrorType, error_code)
        """
        context = context or {}
        
        # Import here to avoid circular imports
        from .exceptions import (
            UnsupportedFormatError, CorruptedFileError, InvalidStructureError,
            EncodingError, FileTooLargeError, EmptyFileError,
            ConfigurationError, InvalidConfigFormatError, MissingRequiredFieldError,
            InvalidFieldTypeError, InvalidThresholdError, ConflictingSettingsError,
            ExtractionError, InsufficientContentError, NoExtractableTextError,
            MissingTargetFieldsError, AmbiguousContentError, LowQualityImageError,
            UnreadableTextError, MissingSemanticInfoError,
            ProcessingError, OCRError, AIModelError, ImageAnalysisError,
            TextAnalysisError, CorrelationError, DependencyError,
            OutputError, ValidationError, JSONSerializationError, FormattingError,
            EncodingOutputError, FileWriteError, SchemaMismatchError
        )
        
        # Classify based on exception type - most specific first
        
        # Format errors
        if isinstance(error, UnsupportedFormatError):
            return ErrorType.FORMAT, cls.ERROR_CODES[ErrorType.FORMAT]["unsupported_format"]
        elif isinstance(error, CorruptedFileError):
            return ErrorType.FORMAT, cls.ERROR_CODES[ErrorType.FORMAT]["corrupted_file"]
        elif isinstance(error, InvalidStructureError):
            return ErrorType.FORMAT, cls.ERROR_CODES[ErrorType.FORMAT]["invalid_structure"]
        elif isinstance(error, EncodingError):
            return ErrorType.FORMAT, cls.ERROR_CODES[ErrorType.FORMAT]["encoding_error"]
        elif isinstance(error, FileTooLargeError):
            return ErrorType.FORMAT, cls.ERROR_CODES[ErrorType.FORMAT]["file_too_large"]
        elif isinstance(error, EmptyFileError):
            return ErrorType.FORMAT, cls.ERROR_CODES[ErrorType.FORMAT]["empty_file"]
        
        # Configuration errors
        elif isinstance(error, InvalidConfigFormatError):
            return ErrorType.CONFIG, cls.ERROR_CODES[ErrorType.CONFIG]["invalid_config_format"]
        elif isinstance(error, MissingRequiredFieldError):
            return ErrorType.CONFIG, cls.ERROR_CODES[ErrorType.CONFIG]["missing_required_field"]
        elif isinstance(error, InvalidFieldTypeError):
            return ErrorType.CONFIG, cls.ERROR_CODES[ErrorType.CONFIG]["invalid_field_type"]
        elif isinstance(error, InvalidThresholdError):
            return ErrorType.CONFIG, cls.ERROR_CODES[ErrorType.CONFIG]["invalid_threshold"]
        elif isinstance(error, ConflictingSettingsError):
            return ErrorType.CONFIG, cls.ERROR_CODES[ErrorType.CONFIG]["conflicting_settings"]
        elif isinstance(error, ConfigurationError):
            return ErrorType.CONFIG, cls._classify_config_error(error, context)
        
        # Content errors
        elif isinstance(error, InsufficientContentError):
            return ErrorType.CONTENT, cls.ERROR_CODES[ErrorType.CONTENT]["insufficient_content"]
        elif isinstance(error, NoExtractableTextError):
            return ErrorType.CONTENT, cls.ERROR_CODES[ErrorType.CONTENT]["no_extractable_text"]
        elif isinstance(error, MissingTargetFieldsError):
            return ErrorType.CONTENT, cls.ERROR_CODES[ErrorType.CONTENT]["missing_target_fields"]
        elif isinstance(error, AmbiguousContentError):
            return ErrorType.CONTENT, cls.ERROR_CODES[ErrorType.CONTENT]["ambiguous_content"]
        elif isinstance(error, LowQualityImageError):
            return ErrorType.CONTENT, cls.ERROR_CODES[ErrorType.CONTENT]["low_quality_images"]
        elif isinstance(error, UnreadableTextError):
            return ErrorType.CONTENT, cls.ERROR_CODES[ErrorType.CONTENT]["unreadable_text"]
        elif isinstance(error, MissingSemanticInfoError):
            return ErrorType.CONTENT, cls.ERROR_CODES[ErrorType.CONTENT]["missing_semantic_info"]
        elif isinstance(error, ExtractionError):
            return ErrorType.CONTENT, cls._classify_content_error(error, context)
        
        # Processing errors
        elif isinstance(error, OCRError):
            return ErrorType.PROCESSING, cls.ERROR_CODES[ErrorType.PROCESSING]["ocr_failure"]
        elif isinstance(error, AIModelError):
            return ErrorType.PROCESSING, cls.ERROR_CODES[ErrorType.PROCESSING]["ai_model_error"]
        elif isinstance(error, ImageAnalysisError):
            return ErrorType.PROCESSING, cls.ERROR_CODES[ErrorType.PROCESSING]["image_analysis_failure"]
        elif isinstance(error, TextAnalysisError):
            return ErrorType.PROCESSING, cls.ERROR_CODES[ErrorType.PROCESSING]["text_analysis_failure"]
        elif isinstance(error, CorrelationError):
            return ErrorType.PROCESSING, cls.ERROR_CODES[ErrorType.PROCESSING]["correlation_failure"]
        elif isinstance(error, DependencyError):
            return ErrorType.PROCESSING, cls.ERROR_CODES[ErrorType.PROCESSING]["dependency_error"]
        elif isinstance(error, ProcessingError):
            return ErrorType.PROCESSING, cls.ERROR_CODES[ErrorType.PROCESSING]["dependency_error"]
        
        # Output errors
        elif isinstance(error, JSONSerializationError):
            return ErrorType.OUTPUT, cls.ERROR_CODES[ErrorType.OUTPUT]["json_serialization_error"]
        elif isinstance(error, FormattingError):
            return ErrorType.OUTPUT, cls.ERROR_CODES[ErrorType.OUTPUT]["formatting_error"]
        elif isinstance(error, EncodingOutputError):
            return ErrorType.OUTPUT, cls.ERROR_CODES[ErrorType.OUTPUT]["encoding_output_error"]
        elif isinstance(error, FileWriteError):
            return ErrorType.OUTPUT, cls.ERROR_CODES[ErrorType.OUTPUT]["file_write_error"]
        elif isinstance(error, SchemaMismatchError):
            return ErrorType.OUTPUT, cls.ERROR_CODES[ErrorType.OUTPUT]["schema_mismatch"]
        elif isinstance(error, ValidationError):
            return ErrorType.OUTPUT, cls.ERROR_CODES[ErrorType.OUTPUT]["validation_failure"]
        
        # System errors
        elif isinstance(error, FileNotFoundError):
            return ErrorType.FORMAT, cls.ERROR_CODES[ErrorType.FORMAT]["file_not_found"]
        elif isinstance(error, PermissionError):
            return ErrorType.FORMAT, cls.ERROR_CODES[ErrorType.FORMAT]["permission_denied"]
        elif isinstance(error, MemoryError):
            return ErrorType.PROCESSING, cls.ERROR_CODES[ErrorType.PROCESSING]["memory_error"]
        elif isinstance(error, TimeoutError):
            return ErrorType.PROCESSING, cls.ERROR_CODES[ErrorType.PROCESSING]["timeout_error"]
        else:
            # Default classification based on error message
            return cls._classify_by_message(error, context)
    
    @classmethod
    def _classify_config_error(cls, error: Exception, context: Dict[str, Any]) -> str:
        """Classify configuration-specific errors."""
        error_msg = str(error).lower()
        
        if "required" in error_msg or "missing" in error_msg:
            return cls.ERROR_CODES[ErrorType.CONFIG]["missing_required_field"]
        elif "type" in error_msg or "invalid" in error_msg:
            return cls.ERROR_CODES[ErrorType.CONFIG]["invalid_field_type"]
        elif "threshold" in error_msg:
            return cls.ERROR_CODES[ErrorType.CONFIG]["invalid_threshold"]
        elif "conflict" in error_msg:
            return cls.ERROR_CODES[ErrorType.CONFIG]["conflicting_settings"]
        else:
            return cls.ERROR_CODES[ErrorType.CONFIG]["invalid_config_format"]
    
    @classmethod
    def _classify_content_error(cls, error: Exception, context: Dict[str, Any]) -> str:
        """Classify content-specific errors."""
        error_msg = str(error).lower()
        
        if "insufficient" in error_msg or "not enough" in error_msg:
            return cls.ERROR_CODES[ErrorType.CONTENT]["insufficient_content"]
        elif "text" in error_msg and ("extract" in error_msg or "read" in error_msg):
            return cls.ERROR_CODES[ErrorType.CONTENT]["no_extractable_text"]
        elif "field" in error_msg and ("missing" in error_msg or "not found" in error_msg):
            return cls.ERROR_CODES[ErrorType.CONTENT]["missing_target_fields"]
        elif "ambiguous" in error_msg or "unclear" in error_msg:
            return cls.ERROR_CODES[ErrorType.CONTENT]["ambiguous_content"]
        elif "image" in error_msg and "quality" in error_msg:
            return cls.ERROR_CODES[ErrorType.CONTENT]["low_quality_images"]
        else:
            return cls.ERROR_CODES[ErrorType.CONTENT]["insufficient_content"]
    
    @classmethod
    def _classify_format_error(cls, error: Exception, context: Dict[str, Any]) -> str:
        """Classify format-specific errors."""
        error_msg = str(error).lower()
        
        if "corrupt" in error_msg or "damaged" in error_msg:
            return cls.ERROR_CODES[ErrorType.FORMAT]["corrupted_file"]
        elif "encoding" in error_msg:
            return cls.ERROR_CODES[ErrorType.FORMAT]["encoding_error"]
        elif "structure" in error_msg or "format" in error_msg:
            return cls.ERROR_CODES[ErrorType.FORMAT]["invalid_structure"]
        elif "empty" in error_msg:
            return cls.ERROR_CODES[ErrorType.FORMAT]["empty_file"]
        elif "size" in error_msg or "large" in error_msg:
            return cls.ERROR_CODES[ErrorType.FORMAT]["file_too_large"]
        else:
            return cls.ERROR_CODES[ErrorType.FORMAT]["invalid_structure"]
    
    @classmethod
    def _classify_by_message(cls, error: Exception, context: Dict[str, Any]) -> tuple[ErrorType, str]:
        """Classify error based on error message when type is unclear."""
        error_msg = str(error).lower()
        
        # Output-related keywords (check first as they're more specific)
        if any(keyword in error_msg for keyword in ["json", "serialize", "serialization", "dump"]):
            return ErrorType.OUTPUT, cls.ERROR_CODES[ErrorType.OUTPUT]["json_serialization_error"]
        elif any(keyword in error_msg for keyword in ["validation", "validate", "schema"]):
            return ErrorType.OUTPUT, cls.ERROR_CODES[ErrorType.OUTPUT]["validation_failure"]
        elif any(keyword in error_msg for keyword in ["format", "formatting"]):
            return ErrorType.OUTPUT, cls.ERROR_CODES[ErrorType.OUTPUT]["formatting_error"]
        
        # Processing-related keywords
        elif any(keyword in error_msg for keyword in ["ocr", "tesseract", "easyocr"]):
            return ErrorType.PROCESSING, cls.ERROR_CODES[ErrorType.PROCESSING]["ocr_failure"]
        elif any(keyword in error_msg for keyword in ["model", "ai", "ml", "neural"]):
            return ErrorType.PROCESSING, cls.ERROR_CODES[ErrorType.PROCESSING]["ai_model_error"]
        elif any(keyword in error_msg for keyword in ["timeout", "time out"]):
            return ErrorType.PROCESSING, cls.ERROR_CODES[ErrorType.PROCESSING]["timeout_error"]
        elif any(keyword in error_msg for keyword in ["memory", "ram", "allocation"]):
            return ErrorType.PROCESSING, cls.ERROR_CODES[ErrorType.PROCESSING]["memory_error"]
        
        # Content-related keywords
        elif any(keyword in error_msg for keyword in ["insufficient", "not enough", "missing content"]):
            return ErrorType.CONTENT, cls.ERROR_CODES[ErrorType.CONTENT]["insufficient_content"]
        elif any(keyword in error_msg for keyword in ["no text", "unreadable", "extract"]):
            return ErrorType.CONTENT, cls.ERROR_CODES[ErrorType.CONTENT]["no_extractable_text"]
        
        # Format-related keywords
        elif any(keyword in error_msg for keyword in ["corrupt", "damaged", "invalid format"]):
            return ErrorType.FORMAT, cls.ERROR_CODES[ErrorType.FORMAT]["corrupted_file"]
        elif any(keyword in error_msg for keyword in ["encoding", "decode"]):
            return ErrorType.FORMAT, cls.ERROR_CODES[ErrorType.FORMAT]["encoding_error"]
        
        # Configuration-related keywords
        elif any(keyword in error_msg for keyword in ["config", "configuration", "setting"]):
            return ErrorType.CONFIG, cls.ERROR_CODES[ErrorType.CONFIG]["invalid_config_format"]
        
        else:
            # Default to processing error for unknown issues
            return ErrorType.PROCESSING, cls.ERROR_CODES[ErrorType.PROCESSING]["dependency_error"]
    
    @classmethod
    def get_solutions(cls, error_code: str) -> List[str]:
        """Get solution suggestions for a specific error code."""
        return cls.SOLUTIONS.get(error_code, [
            "Check the error details for more specific information",
            "Consult the documentation for troubleshooting guidance",
            "Contact support if the issue persists"
        ])


class DiagnosticCollector:
    """Collects detailed diagnostic information for error analysis."""
    
    @staticmethod
    def collect_system_info() -> Dict[str, Any]:
        """Collect system-level diagnostic information."""
        return {
            "python_version": sys.version,
            "platform": sys.platform,
            "timestamp": datetime.now().isoformat(),
            "memory_usage": DiagnosticCollector._get_memory_usage(),
            "available_space": DiagnosticCollector._get_disk_space()
        }
    
    @staticmethod
    def collect_file_info(file_path: Union[str, Path]) -> Dict[str, Any]:
        """Collect file-specific diagnostic information."""
        try:
            path = Path(file_path)
            if not path.exists():
                return {"error": "File does not exist", "path": str(path)}
            
            stat = path.stat()
            return {
                "file_path": str(path.absolute()),
                "file_size": stat.st_size,
                "file_extension": path.suffix.lower(),
                "is_readable": path.is_file() and path.stat().st_mode & 0o444,
                "modified_time": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                "created_time": datetime.fromtimestamp(stat.st_ctime).isoformat()
            }
        except Exception as e:
            return {"error": f"Failed to collect file info: {str(e)}"}
    
    @staticmethod
    def collect_processing_context(stage: str, **kwargs) -> Dict[str, Any]:
        """Collect context information about the processing stage."""
        return {
            "processing_stage": stage,
            "stage_timestamp": datetime.now().isoformat(),
            "context_data": kwargs,
            "stack_trace": traceback.format_stack()[-5:]  # Last 5 stack frames
        }
    
    @staticmethod
    def collect_error_context(error: Exception) -> Dict[str, Any]:
        """Collect detailed error context information."""
        return {
            "error_type": type(error).__name__,
            "error_message": str(error),
            "error_args": error.args,
            "traceback": traceback.format_exception(type(error), error, error.__traceback__),
            "error_location": DiagnosticCollector._get_error_location(error)
        }
    
    @staticmethod
    def _get_memory_usage() -> Dict[str, Any]:
        """Get current memory usage information."""
        try:
            import psutil
            process = psutil.Process()
            memory_info = process.memory_info()
            return {
                "rss": memory_info.rss,  # Resident Set Size
                "vms": memory_info.vms,  # Virtual Memory Size
                "percent": process.memory_percent()
            }
        except ImportError:
            return {"error": "psutil not available for memory monitoring"}
        except Exception as e:
            return {"error": f"Failed to get memory info: {str(e)}"}
    
    @staticmethod
    def _get_disk_space() -> Dict[str, Any]:
        """Get available disk space information."""
        try:
            import shutil
            total, used, free = shutil.disk_usage(".")
            return {
                "total": total,
                "used": used,
                "free": free,
                "percent_used": (used / total) * 100
            }
        except Exception as e:
            return {"error": f"Failed to get disk space info: {str(e)}"}
    
    @staticmethod
    def _get_error_location(error: Exception) -> Dict[str, Any]:
        """Get the location where the error occurred."""
        tb = error.__traceback__
        if tb is None:
            return {"error": "No traceback available"}
        
        # Get the last frame (where error occurred)
        while tb.tb_next is not None:
            tb = tb.tb_next
        
        frame = tb.tb_frame
        return {
            "filename": frame.f_code.co_filename,
            "function": frame.f_code.co_name,
            "line_number": tb.tb_lineno,
            "local_variables": {k: str(v) for k, v in frame.f_locals.items() if not k.startswith('_')}
        }


class ErrorHandler:
    """
    Main error handling class that coordinates error classification,
    diagnostic collection, and response generation.
    """
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        """
        Initialize the error handler.
        
        Args:
            logger: Optional logger instance for error logging
        """
        self.logger = logger or logging.getLogger(__name__)
        self.classifier = ErrorClassifier()
        self.diagnostic_collector = DiagnosticCollector()
        
        # Import here to avoid circular imports
        from .partial_results import PartialResultsManager
        self.partial_results_manager = PartialResultsManager()
    
    def handle_error(
        self,
        error: Exception,
        file_name: str,
        processing_stage: str,
        context: Optional[Dict[str, Any]] = None,
        partial_results: Optional[FormattedOutput] = None
    ) -> ErrorResponse:
        """
        Handle an error by classifying it, collecting diagnostics, and generating a response.
        
        Args:
            error: The exception that occurred
            file_name: Name of the file being processed
            processing_stage: Current processing stage when error occurred
            context: Additional context information
            partial_results: Any partial results that were obtained before the error
            
        Returns:
            ErrorResponse with detailed error information and suggestions
        """
        context = context or {}
        
        # Classify the error
        error_type, error_code = self.classifier.classify_error(error, context)
        
        # Collect diagnostic information
        diagnostic_info = self._collect_comprehensive_diagnostics(
            error, file_name, processing_stage, context
        )
        
        # Get solution suggestions
        suggestions = self.classifier.get_solutions(error_code)
        
        # Create error details
        error_details = ErrorDetails(
            file_name=file_name,
            processing_stage=processing_stage,
            failed_fields=context.get('failed_fields'),
            diagnostic_info=diagnostic_info
        )
        
        # Generate human-readable error message
        message = self._generate_error_message(error_type, error_code, error, context)
        
        # Create error response
        error_response = ErrorResponse(
            error_code=error_code,
            error_type=error_type,
            message=message,
            details=error_details,
            suggestions=suggestions,
            partial_results=partial_results
        )
        
        # Log the error
        self._log_error(error_response, error)
        
        return error_response
    
    def _collect_comprehensive_diagnostics(
        self,
        error: Exception,
        file_name: str,
        processing_stage: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Collect comprehensive diagnostic information."""
        diagnostics = {}
        
        # System information
        diagnostics["system"] = self.diagnostic_collector.collect_system_info()
        
        # File information
        if file_name:
            diagnostics["file"] = self.diagnostic_collector.collect_file_info(file_name)
        
        # Processing context
        diagnostics["processing"] = self.diagnostic_collector.collect_processing_context(
            processing_stage, **context
        )
        
        # Error context
        diagnostics["error"] = self.diagnostic_collector.collect_error_context(error)
        
        # Additional context-specific diagnostics
        diagnostics.update(self._collect_context_specific_diagnostics(context))
        
        return diagnostics
    
    def _collect_context_specific_diagnostics(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Collect diagnostics specific to the processing context."""
        diagnostics = {}
        
        # Configuration-related diagnostics
        if "config" in context:
            diagnostics["config_info"] = {
                "config_type": type(context["config"]).__name__,
                "config_fields": list(context["config"].__dict__.keys()) if hasattr(context["config"], "__dict__") else "unknown"
            }
        
        # Document-related diagnostics
        if "document" in context:
            doc = context["document"]
            diagnostics["document_info"] = {
                "document_type": type(doc).__name__,
                "has_text_content": bool(getattr(doc, "text_content", [])),
                "has_visual_elements": bool(getattr(doc, "visual_elements", [])),
                "text_content_count": len(getattr(doc, "text_content", [])),
                "visual_elements_count": len(getattr(doc, "visual_elements", []))
            }
        
        # Processing method diagnostics
        if "method" in context:
            diagnostics["method_info"] = {
                "processing_method": context["method"],
                "method_parameters": context.get("method_params", {})
            }
        
        # AI/ML model diagnostics
        if "model_info" in context:
            diagnostics["ai_model_info"] = context["model_info"]
        
        return diagnostics
    
    def _generate_error_message(
        self,
        error_type: ErrorType,
        error_code: str,
        error: Exception,
        context: Dict[str, Any]
    ) -> str:
        """Generate a human-readable error message."""
        base_message = str(error)
        
        # Enhance message based on error type
        if error_type == ErrorType.FORMAT:
            return f"Document format error: {base_message}. Please check if the file is valid and not corrupted."
        elif error_type == ErrorType.CONFIG:
            return f"Configuration error: {base_message}. Please review your extraction configuration settings."
        elif error_type == ErrorType.CONTENT:
            return f"Content extraction error: {base_message}. The document may not contain the required information."
        elif error_type == ErrorType.PROCESSING:
            return f"Processing error: {base_message}. An error occurred during document analysis."
        elif error_type == ErrorType.OUTPUT:
            return f"Output generation error: {base_message}. Failed to generate the final output."
        else:
            return f"Unknown error: {base_message}"
    
    def _log_error(self, error_response: ErrorResponse, original_error: Exception):
        """Log the error with appropriate level and detail."""
        log_message = (
            f"Error {error_response.error_code} ({error_response.error_type.value}): "
            f"{error_response.message} | File: {error_response.details.file_name} | "
            f"Stage: {error_response.details.processing_stage}"
        )
        
        # Log with different levels based on error type
        if error_response.error_type in [ErrorType.FORMAT, ErrorType.CONFIG]:
            self.logger.warning(log_message)
        elif error_response.error_type == ErrorType.CONTENT:
            self.logger.info(log_message)  # Content issues are often expected
        else:
            self.logger.error(log_message, exc_info=original_error)
    
    def validate_and_handle_config(self, config: Any) -> Optional[ErrorResponse]:
        """
        Validate configuration and return error response if invalid.
        
        Args:
            config: Configuration object to validate
            
        Returns:
            ErrorResponse if validation fails, None if valid
        """
        try:
            # Basic validation checks
            if config is None:
                raise ConfigurationError("Configuration is None")
            
            # Check for required attributes based on config type
            if hasattr(config, 'target_fields'):
                if not config.target_fields:
                    raise ConfigurationError("No target fields specified in configuration")
                
                # Validate field definitions
                for field in config.target_fields:
                    if not hasattr(field, 'name') or not field.name:
                        raise ConfigurationError("Field definition missing name")
                    if not hasattr(field, 'type'):
                        raise ConfigurationError(f"Field '{field.name}' missing type definition")
            
            if hasattr(config, 'confidence_threshold'):
                if not (0.0 <= config.confidence_threshold <= 1.0):
                    raise ConfigurationError("Confidence threshold must be between 0.0 and 1.0")
            
            return None  # Configuration is valid
            
        except Exception as e:
            return self.handle_error(
                error=e,
                file_name="configuration",
                processing_stage="config_validation",
                context={"config": config}
            )
    
    def create_partial_error_response(
        self,
        error: Exception,
        file_name: str,
        processing_stage: str,
        partial_results: FormattedOutput,
        context: Optional[Dict[str, Any]] = None
    ) -> ErrorResponse:
        """
        Create an error response that includes partial results.
        
        This is useful when some processing succeeded but other parts failed,
        allowing users to get whatever results were obtainable.
        """
        error_response = self.handle_error(
            error=error,
            file_name=file_name,
            processing_stage=processing_stage,
            context=context,
            partial_results=partial_results
        )
        
        # Modify the message to indicate partial results are available
        error_response.message += " Partial results are available in the response."
        
        return error_response
    
    def aggregate_errors(self, errors: List[Exception], context: Dict[str, Any]) -> ErrorResponse:
        """
        Aggregate multiple errors into a single error response.
        
        This is useful when multiple processing steps fail and you want to
        report all issues together.
        """
        if not errors:
            raise ValueError("No errors provided for aggregation")
        
        # Use the first error as the primary error
        primary_error = errors[0]
        error_type, error_code = self.classifier.classify_error(primary_error, context)
        
        # Collect all error messages
        all_messages = [str(error) for error in errors]
        aggregated_message = f"Multiple errors occurred: {'; '.join(all_messages)}"
        
        # Collect diagnostics for all errors
        diagnostic_info = {}
        for i, error in enumerate(errors):
            diagnostic_info[f"error_{i+1}"] = self.diagnostic_collector.collect_error_context(error)
        
        # Add system and context diagnostics
        diagnostic_info["system"] = self.diagnostic_collector.collect_system_info()
        diagnostic_info.update(self._collect_context_specific_diagnostics(context))
        
        # Get solutions for the primary error
        suggestions = self.classifier.get_solutions(error_code)
        suggestions.append("Review all error details to address multiple issues")
        
        # Create error details
        error_details = ErrorDetails(
            file_name=context.get("file_name", "unknown"),
            processing_stage=context.get("processing_stage", "multiple_stages"),
            failed_fields=context.get("failed_fields"),
            diagnostic_info=diagnostic_info
        )
        
        return ErrorResponse(
            error_code=f"{error_code}_MULTIPLE",
            error_type=error_type,
            message=aggregated_message,
            details=error_details,
            suggestions=suggestions,
            partial_results=context.get("partial_results")
        )


    def handle_error_with_fallback(
        self,
        error: Exception,
        processing_context,  # ProcessingContext from partial_results module
        input_data: Dict[str, Any],
        current_stage: str
    ) -> Union[ErrorResponse, Dict[str, Any]]:
        """
        Handle an error with fallback processing and partial results preservation.
        
        Args:
            error: The exception that occurred
            processing_context: Processing context with partial results
            input_data: Input data for potential fallback processing
            current_stage: Current processing stage
            
        Returns:
            Either fallback results or ErrorResponse with partial results
        """
        from .partial_results import ProcessingStage
        
        # Convert string stage to ProcessingStage enum
        try:
            stage_enum = ProcessingStage(current_stage.lower())
        except ValueError:
            stage_enum = ProcessingStage.PROCESSING  # Default fallback
        
        # Check if we should continue processing with fallbacks
        should_continue = self.partial_results_manager.should_continue_processing(
            processing_context, stage_enum, error
        )
        
        if should_continue:
            # Try to apply fallback processing
            fallback_result = self.partial_results_manager.apply_fallback(
                processing_context, stage_enum, error, input_data
            )
            
            if fallback_result:
                self.logger.info(
                    f"Fallback processing successful for stage {current_stage} "
                    f"with method {fallback_result.method_used}"
                )
                return fallback_result.data
        
        # Fallback failed or not applicable, create error response with partial results
        error_type, error_code = self.classifier.classify_error(error)
        suggestions = self.classifier.get_solutions(error_code)
        
        return self.partial_results_manager.create_partial_error_response(
            processing_context, error, error_type, error_code, suggestions
        )
    
    def preserve_partial_results(
        self,
        processing_context,  # ProcessingContext from partial_results module
        stage: str,
        data: Dict[str, Any],
        confidence: float,
        method_used: str,
        error: Optional[Exception] = None
    ):
        """
        Preserve partial results from a processing stage.
        
        Args:
            processing_context: Processing context
            stage: Processing stage name
            data: Partial data to preserve
            confidence: Confidence score for the data
            method_used: Method that produced the data
            error: Error that occurred (if any)
        """
        from .partial_results import ProcessingStage
        
        try:
            stage_enum = ProcessingStage(stage.lower())
        except ValueError:
            stage_enum = ProcessingStage.PROCESSING  # Default fallback
        
        partial_result = self.partial_results_manager.preserve_partial_result(
            processing_context, stage_enum, data, confidence, method_used, error
        )
        
        self.logger.info(
            f"Preserved partial results for stage {stage} "
            f"with confidence {confidence:.2f}"
        )
        
        return partial_result
    
    def merge_partial_results(
        self,
        processing_context,  # ProcessingContext from partial_results module
        config  # ExtractionConfig
    ) -> FormattedOutput:
        """
        Merge all partial results into a final formatted output.
        
        Args:
            processing_context: Processing context with partial results
            config: Extraction configuration
            
        Returns:
            FormattedOutput with merged partial results
        """
        return self.partial_results_manager.merge_partial_results(
            processing_context, config
        )
    
    def filter_results_by_confidence(
        self,
        results: List,  # List of results with confidence scores
        min_confidence: float
    ) -> List:
        """
        Filter results based on confidence threshold.
        
        Args:
            results: List of results to filter
            min_confidence: Minimum confidence threshold
            
        Returns:
            Filtered list of results
        """
        if not results:
            return []
        
        # Handle different types of results
        filtered_results = []
        
        for result in results:
            confidence = 0.0
            
            # Extract confidence score based on result type
            if hasattr(result, 'confidence'):
                confidence = result.confidence
            elif isinstance(result, dict) and 'confidence' in result:
                confidence = result['confidence']
            elif hasattr(result, 'score'):
                confidence = result.score
            
            if confidence >= min_confidence:
                filtered_results.append(result)
        
        self.logger.info(
            f"Filtered {len(results)} results to {len(filtered_results)} "
            f"with confidence >= {min_confidence}"
        )
        
        return filtered_results
    
    def create_processing_context(
        self,
        file_path: str,
        config  # ExtractionConfig
    ):
        """
        Create a new processing context for partial results management.
        
        Args:
            file_path: Path to the file being processed
            config: Extraction configuration
            
        Returns:
            ProcessingContext instance
        """
        from .partial_results import ProcessingContext, ProcessingStage
        
        return ProcessingContext(
            file_path=file_path,
            config=config,
            current_stage=ProcessingStage.PARSING
        )


# Convenience functions for common error handling scenarios

def handle_format_error(file_path: str, error: Exception) -> ErrorResponse:
    """Convenience function for handling format-related errors."""
    handler = ErrorHandler()
    return handler.handle_error(
        error=error,
        file_name=str(file_path),
        processing_stage="format_detection",
        context={"file_path": file_path}
    )


def handle_config_error(config: Any, error: Exception) -> ErrorResponse:
    """Convenience function for handling configuration errors."""
    handler = ErrorHandler()
    return handler.handle_error(
        error=error,
        file_name="configuration",
        processing_stage="config_validation",
        context={"config": config}
    )


def handle_processing_error(
    file_name: str,
    stage: str,
    error: Exception,
    **context
) -> ErrorResponse:
    """Convenience function for handling processing errors."""
    handler = ErrorHandler()
    return handler.handle_error(
        error=error,
        file_name=file_name,
        processing_stage=stage,
        context=context
    )