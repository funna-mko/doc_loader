"""Common utilities and helper functions."""

from .config_loader import ConfigLoader, load_extraction_config
from .exceptions import (
    DocumentParserError,
    UnsupportedFormatError,
    ParseError,
    ConfigurationError,
    ExtractionError,
    ValidationError,
    # Format errors
    CorruptedFileError,
    InvalidStructureError,
    EncodingError,
    FileTooLargeError,
    EmptyFileError,
    # Config errors
    InvalidConfigFormatError,
    MissingRequiredFieldError,
    InvalidFieldTypeError,
    InvalidThresholdError,
    ConflictingSettingsError,
    # Content errors
    InsufficientContentError,
    NoExtractableTextError,
    MissingTargetFieldsError,
    AmbiguousContentError,
    LowQualityImageError,
    UnreadableTextError,
    MissingSemanticInfoError,
    # Processing errors
    ProcessingError,
    OCRError,
    AIModelError,
    ImageAnalysisError,
    TextAnalysisError,
    CorrelationError,
    TimeoutError,
    DependencyError,
    # Output errors
    OutputError,
    JSONSerializationError,
    FormattingError,
    EncodingOutputError,
    FileWriteError,
    SchemaMismatchError
)
from .file_utils import (
    get_file_info,
    detect_mime_type,
    validate_file_access,
    get_file_extension,
    ensure_directory
)
from .metadata_collector import (
    MetadataCollector,
    ProcessingStage,
    TraceabilityInfo,
    create_metadata_collector
)
from .error_handler import (
    ErrorClassifier,
    DiagnosticCollector,
    ErrorHandler,
    handle_format_error,
    handle_config_error,
    handle_processing_error
)
from .partial_results import (
    PartialResultsManager,
    ProcessingContext,
    ProcessingStage as PartialProcessingStage,
    FallbackMethod,
    PartialResult
)

__all__ = [
    # Config and loading
    'ConfigLoader',
    'load_extraction_config',
    
    # Base exceptions
    'DocumentParserError',
    'UnsupportedFormatError',
    'ParseError',
    'ConfigurationError',
    'ExtractionError',
    'ValidationError',
    
    # Format errors
    'CorruptedFileError',
    'InvalidStructureError',
    'EncodingError',
    'FileTooLargeError',
    'EmptyFileError',
    
    # Config errors
    'InvalidConfigFormatError',
    'MissingRequiredFieldError',
    'InvalidFieldTypeError',
    'InvalidThresholdError',
    'ConflictingSettingsError',
    
    # Content errors
    'InsufficientContentError',
    'NoExtractableTextError',
    'MissingTargetFieldsError',
    'AmbiguousContentError',
    'LowQualityImageError',
    'UnreadableTextError',
    'MissingSemanticInfoError',
    
    # Processing errors
    'ProcessingError',
    'OCRError',
    'AIModelError',
    'ImageAnalysisError',
    'TextAnalysisError',
    'CorrelationError',
    'TimeoutError',
    'DependencyError',
    
    # Output errors
    'OutputError',
    'JSONSerializationError',
    'FormattingError',
    'EncodingOutputError',
    'FileWriteError',
    'SchemaMismatchError',
    
    # File utilities
    'get_file_info',
    'detect_mime_type',
    'validate_file_access',
    'get_file_extension',
    'ensure_directory',
    
    # Metadata collection
    'MetadataCollector',
    'ProcessingStage',
    'TraceabilityInfo',
    'create_metadata_collector',
    
    # Error handling
    'ErrorClassifier',
    'DiagnosticCollector',
    'ErrorHandler',
    'handle_format_error',
    'handle_config_error',
    'handle_processing_error',
    
    # Partial results and fallback
    'PartialResultsManager',
    'ProcessingContext',
    'PartialProcessingStage',
    'FallbackMethod',
    'PartialResult'
]