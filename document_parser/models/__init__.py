"""Data models and type definitions for the document parser library."""

from .document import (
    DocumentFormat, VisualElementType, SemanticRole, BoundingBox,
    DocumentMetadata, TextFormatting, TextContent, VisualElement,
    DocumentStructure, ParsedDocument
)
from .config import FieldType, FallbackStrategy, FieldDefinition, ExtractionConfig
from .analysis import (
    ImageAnalysisType, ErrorType, DetectedElement, ElementRelationship,
    OCRResult, ImageAnalysis, ChartAnalysis, FlowchartAnalysis, TableAnalysis,
    ElementReference, ParameterInfo, SemanticInfo, ElementCorrelation,
    ConfidenceScore, ProcessingMetadata, DocumentInfo, FormattedOutput,
    ErrorDetails, ErrorResponse, ValidationResult
)

__all__ = [
    # Document models
    "DocumentFormat", "VisualElementType", "SemanticRole", "BoundingBox",
    "DocumentMetadata", "TextFormatting", "TextContent", "VisualElement", 
    "DocumentStructure", "ParsedDocument",
    
    # Config models
    "FieldType", "FallbackStrategy", "FieldDefinition", "ExtractionConfig",
    
    # Analysis models
    "ImageAnalysisType", "ErrorType", "DetectedElement", "ElementRelationship",
    "OCRResult", "ImageAnalysis", "ChartAnalysis", "FlowchartAnalysis", "TableAnalysis",
    "ElementReference", "ParameterInfo", "SemanticInfo", "ElementCorrelation",
    "ConfidenceScore", "ProcessingMetadata", "DocumentInfo", "FormattedOutput",
    "ErrorDetails", "ErrorResponse", "ValidationResult"
]