"""Custom exceptions for the document parser library."""


class DocumentParserError(Exception):
    """Base exception for document parser errors."""
    
    def __init__(self, message: str, error_code: str = None, context: dict = None):
        super().__init__(message)
        self.error_code = error_code
        self.context = context or {}


# Format-related exceptions
class UnsupportedFormatError(DocumentParserError):
    """Raised when a file format is not supported."""
    pass


class CorruptedFileError(DocumentParserError):
    """Raised when a file is corrupted or damaged."""
    pass


class InvalidStructureError(DocumentParserError):
    """Raised when document structure is invalid."""
    pass


class EncodingError(DocumentParserError):
    """Raised when file encoding issues occur."""
    pass


class FileTooLargeError(DocumentParserError):
    """Raised when file is too large to process."""
    pass


class EmptyFileError(DocumentParserError):
    """Raised when file is empty or contains no content."""
    pass


# Configuration-related exceptions
class ConfigurationError(DocumentParserError):
    """Raised when configuration is invalid."""
    pass


class InvalidConfigFormatError(ConfigurationError):
    """Raised when configuration format is invalid."""
    pass


class MissingRequiredFieldError(ConfigurationError):
    """Raised when required configuration field is missing."""
    pass


class InvalidFieldTypeError(ConfigurationError):
    """Raised when field type is invalid."""
    pass


class InvalidThresholdError(ConfigurationError):
    """Raised when threshold value is invalid."""
    pass


class ConflictingSettingsError(ConfigurationError):
    """Raised when configuration settings conflict."""
    pass


# Content-related exceptions
class ExtractionError(DocumentParserError):
    """Raised when information extraction fails."""
    pass


class InsufficientContentError(ExtractionError):
    """Raised when document doesn't contain sufficient content."""
    pass


class NoExtractableTextError(ExtractionError):
    """Raised when no extractable text is found."""
    pass


class MissingTargetFieldsError(ExtractionError):
    """Raised when target fields are not found in document."""
    pass


class AmbiguousContentError(ExtractionError):
    """Raised when content is ambiguous and cannot be clearly extracted."""
    pass


class LowQualityImageError(ExtractionError):
    """Raised when image quality is too low for processing."""
    pass


class UnreadableTextError(ExtractionError):
    """Raised when text cannot be read or processed."""
    pass


class MissingSemanticInfoError(ExtractionError):
    """Raised when semantic information is missing."""
    pass


# Processing-related exceptions
class ProcessingError(DocumentParserError):
    """Base class for processing-related errors."""
    pass


class OCRError(ProcessingError):
    """Raised when OCR processing fails."""
    pass


class AIModelError(ProcessingError):
    """Raised when AI model processing fails."""
    pass


class ImageAnalysisError(ProcessingError):
    """Raised when image analysis fails."""
    pass


class TextAnalysisError(ProcessingError):
    """Raised when text analysis fails."""
    pass


class CorrelationError(ProcessingError):
    """Raised when element correlation fails."""
    pass


class TimeoutError(ProcessingError):
    """Raised when processing times out."""
    pass


class DependencyError(ProcessingError):
    """Raised when required dependencies are missing or incompatible."""
    pass


# Output-related exceptions
class OutputError(DocumentParserError):
    """Base class for output-related errors."""
    pass


class ValidationError(OutputError):
    """Raised when output validation fails."""
    pass


class JSONSerializationError(OutputError):
    """Raised when JSON serialization fails."""
    pass


class FormattingError(OutputError):
    """Raised when output formatting fails."""
    pass


class EncodingOutputError(OutputError):
    """Raised when output encoding fails."""
    pass


class FileWriteError(OutputError):
    """Raised when writing output file fails."""
    pass


class SchemaMismatchError(OutputError):
    """Raised when output doesn't match expected schema."""
    pass


# Legacy alias for backward compatibility
ParseError = ProcessingError