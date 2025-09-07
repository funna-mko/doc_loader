"""Test basic project structure and imports."""

import pytest
from document_parser import (
    DocumentParserFactory, create_default_factory,
    IDocumentParser, BaseDocumentParser,
    ParsedDocument, DocumentMetadata, ExtractionConfig,
    DocumentFormat, VisualElementType, SemanticRole,
    FieldType, FallbackStrategy,
    DocumentParserError, UnsupportedFormatError
)


def test_core_imports():
    """Test that core classes can be imported."""
    # Test factory creation
    factory = DocumentParserFactory()
    assert factory is not None
    
    # Test enum values
    assert DocumentFormat.EXCEL.value == "excel"
    assert DocumentFormat.WORD.value == "word" 
    assert DocumentFormat.PDF.value == "pdf"
    
    assert VisualElementType.IMAGE.value == "image"
    assert VisualElementType.CHART.value == "chart"
    
    assert SemanticRole.TITLE.value == "title"
    assert SemanticRole.HEADING.value == "heading"
    
    assert FieldType.STRING.value == "string"
    assert FieldType.NUMBER.value == "number"
    
    assert FallbackStrategy.ERROR.value == "error"
    assert FallbackStrategy.PARTIAL.value == "partial"


def test_factory_initialization():
    """Test factory initialization and basic methods."""
    factory = DocumentParserFactory()
    
    # Test supported formats method exists
    supported = factory.get_supported_formats()
    assert isinstance(supported, dict)
    
    # Test format detection with non-existent file
    with pytest.raises((FileNotFoundError, ValueError)):
        factory.detect_format("nonexistent.xlsx")


def test_exception_hierarchy():
    """Test custom exception hierarchy."""
    # Test that custom exceptions inherit from DocumentParserError
    assert issubclass(UnsupportedFormatError, DocumentParserError)
    
    # Test exception instantiation
    error = DocumentParserError("Test error")
    assert str(error) == "Test error"
    
    format_error = UnsupportedFormatError("Unsupported format")
    assert str(format_error) == "Unsupported format"


def test_data_model_creation():
    """Test basic data model instantiation."""
    from document_parser.models.document import BoundingBox, TextFormatting
    from document_parser.models.config import FieldDefinition
    
    # Test BoundingBox
    bbox = BoundingBox(x=0, y=0, width=100, height=50)
    assert bbox.x == 0
    assert bbox.width == 100
    
    # Test TextFormatting
    formatting = TextFormatting(font_name="Arial", font_size=12.0, is_bold=True)
    assert formatting.font_name == "Arial"
    assert formatting.is_bold is True
    
    # Test FieldDefinition
    field = FieldDefinition(
        name="title",
        type=FieldType.STRING,
        required=True,
        description="Document title",
        extraction_hints=["title", "heading"]
    )
    assert field.name == "title"
    assert field.type == FieldType.STRING
    assert field.required is True


def test_config_model():
    """Test extraction configuration model."""
    from document_parser.models.config import FieldDefinition
    
    field = FieldDefinition(
        name="summary",
        type=FieldType.STRING,
        required=False,
        description="Document summary",
        extraction_hints=["summary", "abstract", "overview"]
    )
    
    config = ExtractionConfig(
        target_fields=[field],
        document_type="technical_spec",
        confidence_threshold=0.8,
        fallback_strategy=FallbackStrategy.PARTIAL
    )
    
    assert len(config.target_fields) == 1
    assert config.document_type == "technical_spec"
    assert config.confidence_threshold == 0.8
    assert config.fallback_strategy == FallbackStrategy.PARTIAL