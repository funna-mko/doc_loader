"""Unit tests for data models."""

import pytest
from datetime import datetime
from pydantic import ValidationError

from document_parser.models.document import (
    DocumentFormat, VisualElementType, SemanticRole, BoundingBox,
    DocumentMetadata, TextFormatting, TextContent, VisualElement,
    DocumentStructure, ParsedDocument
)
from document_parser.models.config import (
    FieldType, FallbackStrategy, FieldDefinition, ExtractionConfig
)
from document_parser.models.analysis import (
    ImageAnalysisType, ErrorType, DetectedElement, ElementRelationship,
    OCRResult, ImageAnalysis, ChartAnalysis, FlowchartAnalysis, TableAnalysis,
    ElementReference, ParameterInfo, SemanticInfo, ElementCorrelation,
    ConfidenceScore, ProcessingMetadata, DocumentInfo, FormattedOutput,
    ErrorDetails, ErrorResponse, ValidationResult
)


class TestDocumentModels:
    """Test cases for document data models."""
    
    def test_document_format_enum(self):
        """Test DocumentFormat enum values."""
        assert DocumentFormat.EXCEL.value == "excel"
        assert DocumentFormat.WORD.value == "word"
        assert DocumentFormat.PDF.value == "pdf"
    
    def test_visual_element_type_enum(self):
        """Test VisualElementType enum values."""
        assert VisualElementType.IMAGE.value == "image"
        assert VisualElementType.CHART.value == "chart"
        assert VisualElementType.TABLE.value == "table"
        assert VisualElementType.SHAPE.value == "shape"
        assert VisualElementType.TEXTBOX.value == "textbox"
    
    def test_semantic_role_enum(self):
        """Test SemanticRole enum values."""
        assert SemanticRole.TITLE.value == "title"
        assert SemanticRole.HEADING.value == "heading"
        assert SemanticRole.BODY.value == "body"
        assert SemanticRole.CAPTION.value == "caption"
        assert SemanticRole.LABEL.value == "label"
    
    def test_bounding_box_creation(self):
        """Test BoundingBox dataclass creation."""
        bbox = BoundingBox(x=10.0, y=20.0, width=100.0, height=50.0)
        assert bbox.x == 10.0
        assert bbox.y == 20.0
        assert bbox.width == 100.0
        assert bbox.height == 50.0
    
    def test_document_metadata_creation(self):
        """Test DocumentMetadata creation with required fields."""
        metadata = DocumentMetadata(
            file_name="test.pdf",
            format=DocumentFormat.PDF,
            file_size=1024
        )
        assert metadata.file_name == "test.pdf"
        assert metadata.format == DocumentFormat.PDF
        assert metadata.file_size == 1024
        assert metadata.created_date is None
        assert metadata.modified_date is None
        assert metadata.author is None
        assert metadata.version is None
    
    def test_document_metadata_with_optional_fields(self):
        """Test DocumentMetadata with all fields."""
        created = datetime.now()
        modified = datetime.now()
        
        metadata = DocumentMetadata(
            file_name="test.docx",
            format=DocumentFormat.WORD,
            file_size=2048,
            created_date=created,
            modified_date=modified,
            author="Test Author",
            version="1.0"
        )
        
        assert metadata.created_date == created
        assert metadata.modified_date == modified
        assert metadata.author == "Test Author"
        assert metadata.version == "1.0"
    
    def test_text_formatting_defaults(self):
        """Test TextFormatting default values."""
        formatting = TextFormatting()
        assert formatting.font_name is None
        assert formatting.font_size is None
        assert formatting.is_bold is False
        assert formatting.is_italic is False
        assert formatting.color is None
    
    def test_text_formatting_with_values(self):
        """Test TextFormatting with custom values."""
        formatting = TextFormatting(
            font_name="Arial",
            font_size=12.0,
            is_bold=True,
            is_italic=True,
            color="#000000"
        )
        assert formatting.font_name == "Arial"
        assert formatting.font_size == 12.0
        assert formatting.is_bold is True
        assert formatting.is_italic is True
        assert formatting.color == "#000000"
    
    def test_text_content_creation(self):
        """Test TextContent creation."""
        bbox = BoundingBox(0, 0, 100, 20)
        formatting = TextFormatting(font_name="Arial", font_size=12.0)
        
        text_content = TextContent(
            id="text_1",
            text="Sample text",
            formatting=formatting,
            position=bbox,
            semantic_role=SemanticRole.BODY
        )
        
        assert text_content.id == "text_1"
        assert text_content.text == "Sample text"
        assert text_content.formatting == formatting
        assert text_content.position == bbox
        assert text_content.semantic_role == SemanticRole.BODY
    
    def test_visual_element_creation(self):
        """Test VisualElement creation."""
        bbox = BoundingBox(10, 10, 200, 150)
        
        visual_element = VisualElement(
            id="img_1",
            type=VisualElementType.IMAGE,
            position=bbox,
            content={"image_data": "base64_encoded_data"},
            relationships=["text_1", "text_2"]
        )
        
        assert visual_element.id == "img_1"
        assert visual_element.type == VisualElementType.IMAGE
        assert visual_element.position == bbox
        assert visual_element.content == {"image_data": "base64_encoded_data"}
        assert visual_element.relationships == ["text_1", "text_2"]
    
    def test_document_structure_creation(self):
        """Test DocumentStructure creation."""
        structure = DocumentStructure(
            sections=[{"title": "Introduction", "level": 1}],
            hierarchy={"root": ["section1", "section2"]},
            page_count=5
        )
        
        assert len(structure.sections) == 1
        assert structure.sections[0]["title"] == "Introduction"
        assert structure.hierarchy["root"] == ["section1", "section2"]
        assert structure.page_count == 5
    
    def test_parsed_document_creation(self):
        """Test ParsedDocument creation."""
        metadata = DocumentMetadata("test.pdf", DocumentFormat.PDF, 1024)
        bbox = BoundingBox(0, 0, 100, 20)
        formatting = TextFormatting()
        text_content = TextContent("text_1", "Sample", formatting, bbox, SemanticRole.BODY)
        visual_element = VisualElement("img_1", VisualElementType.IMAGE, bbox, {}, [])
        structure = DocumentStructure([], {}, 1)
        
        parsed_doc = ParsedDocument(
            metadata=metadata,
            text_content=[text_content],
            visual_elements=[visual_element],
            structure=structure
        )
        
        assert parsed_doc.metadata == metadata
        assert len(parsed_doc.text_content) == 1
        assert len(parsed_doc.visual_elements) == 1
        assert parsed_doc.structure == structure


class TestConfigModels:
    """Test cases for configuration models."""
    
    def test_field_type_enum(self):
        """Test FieldType enum values."""
        assert FieldType.STRING.value == "string"
        assert FieldType.NUMBER.value == "number"
        assert FieldType.ARRAY.value == "array"
        assert FieldType.OBJECT.value == "object"
    
    def test_fallback_strategy_enum(self):
        """Test FallbackStrategy enum values."""
        assert FallbackStrategy.ERROR.value == "error"
        assert FallbackStrategy.PARTIAL.value == "partial"
        assert FallbackStrategy.SKIP.value == "skip"
    
    def test_field_definition_creation(self):
        """Test FieldDefinition creation with valid data."""
        field_def = FieldDefinition(
            name="document_title",
            type=FieldType.STRING,
            required=True,
            description="The main title of the document",
            extraction_hints=["title", "heading", "h1"]
        )
        
        assert field_def.name == "document_title"
        assert field_def.type == FieldType.STRING
        assert field_def.required is True
        assert field_def.description == "The main title of the document"
        assert field_def.extraction_hints == ["title", "heading", "h1"]
    
    def test_field_definition_defaults(self):
        """Test FieldDefinition default values."""
        field_def = FieldDefinition(
            name="test_field",
            type=FieldType.STRING,
            description="Test field"
        )
        
        assert field_def.required is False
        assert field_def.extraction_hints == []
    
    def test_field_definition_name_validation(self):
        """Test FieldDefinition name validation."""
        # Valid names
        FieldDefinition(name="valid_name", type=FieldType.STRING, description="Test")
        FieldDefinition(name="valid-name", type=FieldType.STRING, description="Test")
        FieldDefinition(name="validname123", type=FieldType.STRING, description="Test")
        
        # Invalid names
        with pytest.raises(ValidationError):
            FieldDefinition(name="invalid name", type=FieldType.STRING, description="Test")
        
        with pytest.raises(ValidationError):
            FieldDefinition(name="invalid@name", type=FieldType.STRING, description="Test")
        
        with pytest.raises(ValidationError):
            FieldDefinition(name="", type=FieldType.STRING, description="Test")
    
    def test_field_definition_extraction_hints_validation(self):
        """Test extraction hints validation."""
        field_def = FieldDefinition(
            name="test_field",
            type=FieldType.STRING,
            description="Test",
            extraction_hints=["  hint1  ", "", "hint2", "   "]
        )
        
        # Should strip whitespace and remove empty strings
        assert field_def.extraction_hints == ["hint1", "hint2"]
    
    def test_extraction_config_creation(self):
        """Test ExtractionConfig creation."""
        field_def = FieldDefinition(
            name="title",
            type=FieldType.STRING,
            description="Document title"
        )
        
        config = ExtractionConfig(
            target_fields=[field_def],
            document_type="technical_spec",
            confidence_threshold=0.8,
            fallback_strategy=FallbackStrategy.PARTIAL
        )
        
        assert len(config.target_fields) == 1
        assert config.document_type == "technical_spec"
        assert config.confidence_threshold == 0.8
        assert config.fallback_strategy == FallbackStrategy.PARTIAL
    
    def test_extraction_config_defaults(self):
        """Test ExtractionConfig default values."""
        field_def = FieldDefinition(
            name="title",
            type=FieldType.STRING,
            description="Document title"
        )
        
        config = ExtractionConfig(target_fields=[field_def])
        
        assert config.document_type is None
        assert config.confidence_threshold == 0.7
        assert config.fallback_strategy == FallbackStrategy.PARTIAL
    
    def test_extraction_config_confidence_validation(self):
        """Test confidence threshold validation."""
        field_def = FieldDefinition(
            name="title",
            type=FieldType.STRING,
            description="Document title"
        )
        
        # Valid confidence values
        ExtractionConfig(target_fields=[field_def], confidence_threshold=0.0)
        ExtractionConfig(target_fields=[field_def], confidence_threshold=0.5)
        ExtractionConfig(target_fields=[field_def], confidence_threshold=1.0)
        
        # Invalid confidence values
        with pytest.raises(ValidationError):
            ExtractionConfig(target_fields=[field_def], confidence_threshold=-0.1)
        
        with pytest.raises(ValidationError):
            ExtractionConfig(target_fields=[field_def], confidence_threshold=1.1)
    
    def test_extraction_config_unique_field_names(self):
        """Test unique field names validation."""
        field1 = FieldDefinition(name="title", type=FieldType.STRING, description="Title")
        field2 = FieldDefinition(name="summary", type=FieldType.STRING, description="Summary")
        field3 = FieldDefinition(name="title", type=FieldType.STRING, description="Duplicate")
        
        # Valid - unique names
        ExtractionConfig(target_fields=[field1, field2])
        
        # Invalid - duplicate names
        with pytest.raises(ValidationError):
            ExtractionConfig(target_fields=[field1, field3])
    
    def test_extraction_config_error_strategy_validation(self):
        """Test validation for ERROR fallback strategy."""
        required_field = FieldDefinition(
            name="title",
            type=FieldType.STRING,
            description="Title",
            required=True
        )
        optional_field = FieldDefinition(
            name="summary",
            type=FieldType.STRING,
            description="Summary",
            required=False
        )
        
        # Valid - ERROR strategy with required field
        ExtractionConfig(
            target_fields=[required_field],
            fallback_strategy=FallbackStrategy.ERROR
        )
        
        # Invalid - ERROR strategy without required fields
        with pytest.raises(ValidationError):
            ExtractionConfig(
                target_fields=[optional_field],
                fallback_strategy=FallbackStrategy.ERROR
            )


class TestAnalysisModels:
    """Test cases for analysis result models."""
    
    def test_image_analysis_type_enum(self):
        """Test ImageAnalysisType enum values."""
        assert ImageAnalysisType.SCREENSHOT.value == "screenshot"
        assert ImageAnalysisType.DIAGRAM.value == "diagram"
        assert ImageAnalysisType.CHART.value == "chart"
        assert ImageAnalysisType.FLOWCHART.value == "flowchart"
    
    def test_error_type_enum(self):
        """Test ErrorType enum values."""
        assert ErrorType.FORMAT.value == "FORMAT"
        assert ErrorType.CONFIG.value == "CONFIG"
        assert ErrorType.CONTENT.value == "CONTENT"
        assert ErrorType.PROCESSING.value == "PROCESSING"
        assert ErrorType.OUTPUT.value == "OUTPUT"
    
    def test_detected_element_creation(self):
        """Test DetectedElement creation."""
        bbox = BoundingBox(10, 10, 50, 30)
        element = DetectedElement(
            id="elem_1",
            type="button",
            position=bbox,
            confidence=0.95,
            properties={"text": "Click me", "enabled": True}
        )
        
        assert element.id == "elem_1"
        assert element.type == "button"
        assert element.position == bbox
        assert element.confidence == 0.95
        assert element.properties["text"] == "Click me"
    
    def test_element_relationship_creation(self):
        """Test ElementRelationship creation."""
        relationship = ElementRelationship(
            source_id="elem_1",
            target_id="elem_2",
            relationship_type="points_to",
            confidence=0.8
        )
        
        assert relationship.source_id == "elem_1"
        assert relationship.target_id == "elem_2"
        assert relationship.relationship_type == "points_to"
        assert relationship.confidence == 0.8
    
    def test_ocr_result_creation(self):
        """Test OCRResult creation."""
        bbox = BoundingBox(0, 0, 100, 20)
        ocr_result = OCRResult(
            text="Extracted text",
            position=bbox,
            confidence=0.92,
            language="en"
        )
        
        assert ocr_result.text == "Extracted text"
        assert ocr_result.position == bbox
        assert ocr_result.confidence == 0.92
        assert ocr_result.language == "en"
    
    def test_ocr_result_optional_language(self):
        """Test OCRResult with optional language."""
        bbox = BoundingBox(0, 0, 100, 20)
        ocr_result = OCRResult(
            text="Text",
            position=bbox,
            confidence=0.9
        )
        
        assert ocr_result.language is None
    
    def test_image_analysis_creation(self):
        """Test ImageAnalysis creation."""
        bbox = BoundingBox(0, 0, 100, 100)
        element = DetectedElement("elem_1", "button", bbox, 0.9, {})
        relationship = ElementRelationship("elem_1", "elem_2", "connected", 0.8)
        ocr_result = OCRResult("Text", bbox, 0.85)
        
        analysis = ImageAnalysis(
            type=ImageAnalysisType.SCREENSHOT,
            elements=[element],
            relationships=[relationship],
            extracted_text=[ocr_result],
            confidence=0.88
        )
        
        assert analysis.type == ImageAnalysisType.SCREENSHOT
        assert len(analysis.elements) == 1
        assert len(analysis.relationships) == 1
        assert len(analysis.extracted_text) == 1
        assert analysis.confidence == 0.88
    
    def test_chart_analysis_creation(self):
        """Test ChartAnalysis creation."""
        analysis = ChartAnalysis(
            chart_type="bar_chart",
            data_series=[{"name": "Series 1", "values": [1, 2, 3]}],
            axes_info={"x_axis": "Categories", "y_axis": "Values"},
            title="Sample Chart",
            confidence=0.9
        )
        
        assert analysis.chart_type == "bar_chart"
        assert len(analysis.data_series) == 1
        assert analysis.axes_info["x_axis"] == "Categories"
        assert analysis.title == "Sample Chart"
        assert analysis.confidence == 0.9
    
    def test_chart_analysis_optional_title(self):
        """Test ChartAnalysis with optional title."""
        analysis = ChartAnalysis(
            chart_type="pie_chart",
            data_series=[],
            axes_info={}
        )
        
        assert analysis.title is None
        assert analysis.confidence == 0.0
    
    def test_semantic_info_creation(self):
        """Test SemanticInfo creation."""
        param_info = ParameterInfo(
            name="timeout",
            type="number",
            description="Request timeout in seconds"
        )
        
        semantic_info = SemanticInfo(
            document_title="API Documentation",
            document_purpose="Describe REST API endpoints",
            document_summary="Complete API reference",
            functional_overview=["Authentication", "Endpoints", "Examples"],
            parameters=[param_info],
            custom_fields={"version": "1.0"}
        )
        
        assert semantic_info.document_title == "API Documentation"
        assert semantic_info.document_purpose == "Describe REST API endpoints"
        assert semantic_info.document_summary == "Complete API reference"
        assert len(semantic_info.functional_overview) == 3
        assert len(semantic_info.parameters) == 1
        assert semantic_info.custom_fields["version"] == "1.0"
    
    def test_semantic_info_defaults(self):
        """Test SemanticInfo default values."""
        semantic_info = SemanticInfo()
        
        assert semantic_info.document_title is None
        assert semantic_info.document_purpose is None
        assert semantic_info.document_summary is None
        assert semantic_info.functional_overview is None
        assert semantic_info.parameters is None
        assert semantic_info.custom_fields == {}
    
    def test_parameter_info_creation(self):
        """Test ParameterInfo creation."""
        bbox = BoundingBox(0, 0, 100, 20)
        element_ref = ElementReference(
            element_id="table_1",
            element_type="table",
            position=bbox,
            source_document="spec.docx"
        )
        
        param_info = ParameterInfo(
            name="max_retries",
            type="integer",
            description="Maximum number of retry attempts",
            default_value=3,
            constraints=["min: 0", "max: 10"],
            source=element_ref
        )
        
        assert param_info.name == "max_retries"
        assert param_info.type == "integer"
        assert param_info.description == "Maximum number of retry attempts"
        assert param_info.default_value == 3
        assert param_info.constraints == ["min: 0", "max: 10"]
        assert param_info.source == element_ref
    
    def test_parameter_info_optional_fields(self):
        """Test ParameterInfo with optional fields."""
        param_info = ParameterInfo(
            name="api_key",
            type="string",
            description="API authentication key"
        )
        
        assert param_info.default_value is None
        assert param_info.constraints is None
        assert param_info.source is None
    
    def test_error_response_creation(self):
        """Test ErrorResponse creation."""
        error_details = ErrorDetails(
            file_name="test.pdf",
            processing_stage="ocr_processing",
            failed_fields=["title", "summary"],
            diagnostic_info={"ocr_confidence": 0.3}
        )
        
        error_response = ErrorResponse(
            error_code="OCR_LOW_CONFIDENCE",
            error_type=ErrorType.PROCESSING,
            message="OCR confidence too low for reliable extraction",
            details=error_details,
            suggestions=["Try higher resolution image", "Check image quality"]
        )
        
        assert error_response.error_code == "OCR_LOW_CONFIDENCE"
        assert error_response.error_type == ErrorType.PROCESSING
        assert error_response.message == "OCR confidence too low for reliable extraction"
        assert error_response.details == error_details
        assert len(error_response.suggestions) == 2
        assert error_response.partial_results is None
    
    def test_error_details_defaults(self):
        """Test ErrorDetails default values."""
        error_details = ErrorDetails(
            file_name="test.pdf",
            processing_stage="parsing"
        )
        
        assert error_details.failed_fields is None
        assert error_details.diagnostic_info == {}
    
    def test_validation_result_creation(self):
        """Test ValidationResult creation."""
        validation_result = ValidationResult(
            is_valid=False,
            errors=["Missing required field: title"],
            warnings=["Low confidence for field: summary"],
            missing_required_fields=["title"]
        )
        
        assert validation_result.is_valid is False
        assert len(validation_result.errors) == 1
        assert len(validation_result.warnings) == 1
        assert validation_result.missing_required_fields == ["title"]
    
    def test_confidence_score_creation(self):
        """Test ConfidenceScore creation."""
        confidence_score = ConfidenceScore(
            field_name="document_title",
            score=0.92,
            method="nlp_extraction",
            details={"model": "spacy", "pattern_match": True}
        )
        
        assert confidence_score.field_name == "document_title"
        assert confidence_score.score == 0.92
        assert confidence_score.method == "nlp_extraction"
        assert confidence_score.details["model"] == "spacy"
    
    def test_processing_metadata_creation(self):
        """Test ProcessingMetadata creation."""
        timestamp = datetime.now()
        
        metadata = ProcessingMetadata(
            processing_time=2.5,
            methods_used=["ocr", "nlp", "image_analysis"],
            ai_models_used=["spacy_en", "tesseract"],
            processing_stages=["parsing", "analysis", "extraction"],
            timestamp=timestamp,
            version="1.0.0"
        )
        
        assert metadata.processing_time == 2.5
        assert len(metadata.methods_used) == 3
        assert len(metadata.ai_models_used) == 2
        assert len(metadata.processing_stages) == 3
        assert metadata.timestamp == timestamp
        assert metadata.version == "1.0.0"