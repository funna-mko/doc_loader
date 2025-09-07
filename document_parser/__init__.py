"""
Document Parser Library

A library for extracting structured information from Excel, Word, and PDF documents,
including text, images, charts, and semantic content.
"""

__version__ = "0.1.0"
__author__ = "Document Parser Team"

# Main library class
from .document_parser_library import DocumentParserLibrary, parse_document, create_sample_config

# Core interfaces and factories
from .parsers.factory import DocumentParserFactory, create_default_factory
from .parsers.interface import IDocumentParser, BaseDocumentParser

# Data models
from .models.document import (
    ParsedDocument, DocumentMetadata, TextContent, VisualElement,
    DocumentFormat, VisualElementType, SemanticRole
)
from .models.config import ExtractionConfig, FieldDefinition, FieldType, FallbackStrategy
from .models.analysis import (
    SemanticInfo, FormattedOutput, ErrorResponse, ValidationResult,
    ImageAnalysis, ChartAnalysis, FlowchartAnalysis, TableAnalysis
)

# Analysis interfaces
from .analyzers.interfaces import IVisualAnalyzer, IAIProcessor, BaseVisualAnalyzer, BaseAIProcessor
from .formatters.interfaces import IJSONFormatter, BaseJSONFormatter

# Utilities
from .utils.exceptions import (
    DocumentParserError, UnsupportedFormatError, ParseError,
    ConfigurationError, ExtractionError, ValidationError
)

__all__ = [
    # Main library class
    "DocumentParserLibrary",
    "parse_document",
    "create_sample_config",
    
    # Core interfaces
    "DocumentParserFactory",
    "create_default_factory", 
    "IDocumentParser",
    "BaseDocumentParser",
    
    # Data models
    "ParsedDocument",
    "DocumentMetadata",
    "TextContent", 
    "VisualElement",
    "DocumentFormat",
    "VisualElementType",
    "SemanticRole",
    "ExtractionConfig",
    "FieldDefinition",
    "FieldType",
    "FallbackStrategy",
    "SemanticInfo",
    "FormattedOutput",
    "ErrorResponse",
    "ValidationResult",
    "ImageAnalysis",
    "ChartAnalysis", 
    "FlowchartAnalysis",
    "TableAnalysis",
    
    # Analysis interfaces
    "IVisualAnalyzer",
    "IAIProcessor", 
    "BaseVisualAnalyzer",
    "BaseAIProcessor",
    "IJSONFormatter",
    "BaseJSONFormatter",
    
    # Exceptions
    "DocumentParserError",
    "UnsupportedFormatError",
    "ParseError",
    "ConfigurationError", 
    "ExtractionError",
    "ValidationError",
]