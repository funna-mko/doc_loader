"""Tests for JSON formatter implementation."""

import pytest
import json
from datetime import datetime
from document_parser.formatters.json_formatter import JSONFormatter
from document_parser.models.analysis import (
    SemanticInfo, ParameterInfo, ElementReference, ConfidenceScore,
    ProcessingMetadata, DocumentInfo, FormattedOutput
)
from document_parser.models.config import (
    ExtractionConfig, FieldDefinition, FieldType, FallbackStrategy
)
from document_parser.models.document import BoundingBox


class TestJSONFormatter:
    """Test cases for JSONFormatter."""
    
    @pytest.fixture
    def formatter(self):
        """Create a JSONFormatter instance."""
        return JSONFormatter(version="1.0.0")
    
    @pytest.fixture
    def sample_semantic_info(self):
        """Create sample semantic information."""
        return SemanticInfo(
            document_title="Test Document",
            document_purpose="This is a test document for validation",
            document_summary="A comprehensive test document with various elements",
            functional_overview=["Feature 1", "Feature 2", "Feature 3"],
            parameters=[
                ParameterInfo(
                    name="param1",
                    type="string",
                    description="First parameter",
                    default_value="default1",
                    constraints=["length > 0"]
                ),
                ParameterInfo(
                    name="param2", 
                    type="number",
                    description="Second parameter",
                    default_value=42
                )
            ],
            custom_fields={
                "custom_field1": "Custom value 1",
                "custom_field2": ["Item 1", "Item 2"],
                "custom_object": {"key": "value"}
            }
        )
    
    @pytest.fixture
    def sample_config(self):
        """Create sample extraction configuration."""
        return ExtractionConfig(
            target_fields=[
                FieldDefinition(
                    name="title",
                    type=FieldType.STRING,
                    required=True,
                    description="Document title",
                    extraction_hints=["title", "タイトル"]
                ),
                FieldDefinition(
                    name="purpose",
                    type=FieldType.STRING,
                    required=True,
                    description="Document purpose",
                    extraction_hints=["purpose", "目的"]
                ),
                FieldDefinition(
                    name="functions",
                    type=FieldType.ARRAY,
                    required=False,
                    description="Functional overview",
                    extraction_hints=["function", "機能"]
                ),
                FieldDefinition(
                    name="parameters",
                    type=FieldType.ARRAY,
                    required=False,
                    description="Parameter list",
                    extraction_hints=["parameter", "パラメータ"]
                )
            ],
            confidence_threshold=0.7,
            fallback_strategy=FallbackStrategy.PARTIAL
        )
    
    def test_format_basic_extraction(self, formatter, sample_semantic_info, sample_config):
        """Test basic formatting functionality."""
        result = formatter.format(sample_semantic_info, sample_config)
        
        assert isinstance(result, FormattedOutput)
        assert result.extracted_data is not None
        assert "title" in result.extracted_data
        assert "purpose" in result.extracted_data
        assert result.extracted_data["title"] == "Test Document"
        assert result.extracted_data["purpose"] == "This is a test document for validation"
    
    def test_format_array_fields(self, formatter, sample_semantic_info, sample_config):
        """Test formatting of array fields."""
        result = formatter.format(sample_semantic_info, sample_config)
        
        assert "functions" in result.extracted_data
        assert isinstance(result.extracted_data["functions"], list)
        assert result.extracted_data["functions"] == ["Feature 1", "Feature 2", "Feature 3"]
    
    def test_format_parameter_extraction(self, formatter, sample_semantic_info, sample_config):
        """Test parameter extraction and formatting."""
        result = formatter.format(sample_semantic_info, sample_config)
        
        assert "parameters" in result.extracted_data
        parameters = result.extracted_data["parameters"]
        assert isinstance(parameters, list)
        assert len(parameters) == 2
        
        param1 = parameters[0]
        assert param1["name"] == "param1"
        assert param1["type"] == "string"
        assert param1["description"] == "First parameter"
        assert param1["default_value"] == "default1"
        assert param1["constraints"] == ["length > 0"]    

    def test_confidence_scores_generation(self, formatter, sample_semantic_info, sample_config):
        """Test confidence score generation."""
        result = formatter.format(sample_semantic_info, sample_config)
        
        assert result.confidence is not None
        assert len(result.confidence) == len(sample_config.target_fields)
        
        # Check that all fields have confidence scores
        field_names = {score.field_name for score in result.confidence}
        expected_fields = {field.name for field in sample_config.target_fields}
        assert field_names == expected_fields
        
        # Check confidence score properties
        for score in result.confidence:
            assert isinstance(score, ConfidenceScore)
            assert 0.0 <= score.score <= 1.0
            assert score.method is not None
            assert score.details is not None
    
    def test_type_conversion_string(self, formatter):
        """Test string type conversion."""
        # Test list to string conversion
        result = formatter._convert_field_type(["item1", "item2"], FieldType.STRING)
        assert result == "item1, item2"
        
        # Test number to string conversion
        result = formatter._convert_field_type(42, FieldType.STRING)
        assert result == "42"
    
    def test_type_conversion_number(self, formatter):
        """Test number type conversion."""
        # Test string to number conversion
        result = formatter._convert_field_type("42.5", FieldType.NUMBER)
        assert result == 42.5
        
        # Test integer string to number
        result = formatter._convert_field_type("42", FieldType.NUMBER)
        assert result == 42
        
        # Test invalid string
        result = formatter._convert_field_type("not_a_number", FieldType.NUMBER)
        assert result == "not_a_number"  # Should return original value
    
    def test_type_conversion_array(self, formatter):
        """Test array type conversion."""
        # Test string with commas to array
        result = formatter._convert_field_type("item1, item2, item3", FieldType.ARRAY)
        assert result == ["item1", "item2", "item3"]
        
        # Test string with newlines to array
        result = formatter._convert_field_type("item1\nitem2\nitem3", FieldType.ARRAY)
        assert result == ["item1", "item2", "item3"]
        
        # Test single string to array
        result = formatter._convert_field_type("single_item", FieldType.ARRAY)
        assert result == ["single_item"]
    
    def test_type_conversion_object(self, formatter):
        """Test object type conversion."""
        # Test dict remains dict
        test_dict = {"key": "value"}
        result = formatter._convert_field_type(test_dict, FieldType.OBJECT)
        assert result == test_dict
        
        # Test list of dicts returns first dict
        test_list = [{"key1": "value1"}, {"key2": "value2"}]
        result = formatter._convert_field_type(test_list, FieldType.OBJECT)
        assert result == {"key1": "value1"}
        
        # Test other types wrapped in object
        result = formatter._convert_field_type("test_value", FieldType.OBJECT)
        assert result == {"value": "test_value"}
    
    def test_validation_success(self, formatter, sample_semantic_info, sample_config):
        """Test successful validation."""
        formatted_output = formatter.format(sample_semantic_info, sample_config)
        
        # Fill in required document info for validation
        formatted_output.document_info.file_name = "test.docx"
        formatted_output.document_info.format = "word"
        formatted_output.document_info.size = 1024
        
        validation_result = formatter.validate(formatted_output)
        
        assert validation_result.is_valid
        assert len(validation_result.errors) == 0
    
    def test_validation_missing_document_info(self, formatter, sample_semantic_info, sample_config):
        """Test validation with missing document info."""
        formatted_output = formatter.format(sample_semantic_info, sample_config)
        # Don't fill in document info
        
        validation_result = formatter.validate(formatted_output)
        
        assert not validation_result.is_valid
        assert "Document file name is missing" in validation_result.errors
        assert "Document format is missing" in validation_result.errors
    
    def test_validation_invalid_confidence_scores(self, formatter, sample_semantic_info, sample_config):
        """Test validation with invalid confidence scores."""
        formatted_output = formatter.format(sample_semantic_info, sample_config)
        formatted_output.document_info.file_name = "test.docx"
        formatted_output.document_info.format = "word"
        
        # Add invalid confidence score
        formatted_output.confidence.append(
            ConfidenceScore(
                field_name="invalid_field",
                score=1.5,  # Invalid score > 1.0
                method="test",
                details={}
            )
        )
        
        validation_result = formatter.validate(formatted_output)
        
        assert not validation_result.is_valid
        assert any("Invalid confidence score" in error for error in validation_result.errors)
    
    def test_validation_low_confidence_warning(self, formatter, sample_semantic_info, sample_config):
        """Test validation warning for low confidence scores."""
        formatted_output = formatter.format(sample_semantic_info, sample_config)
        formatted_output.document_info.file_name = "test.docx"
        formatted_output.document_info.format = "word"
        
        # Add low confidence score
        formatted_output.confidence.append(
            ConfidenceScore(
                field_name="low_confidence_field",
                score=0.3,  # Low confidence
                method="test",
                details={}
            )
        )
        
        validation_result = formatter.validate(formatted_output)
        
        assert validation_result.is_valid  # Still valid, just warning
        assert any("Low confidence scores" in warning for warning in validation_result.warnings) 
   
    def test_custom_field_extraction(self, formatter):
        """Test extraction of custom fields."""
        semantic_info = SemanticInfo(
            custom_fields={
                "custom_title": "Custom Title Value",
                "special_data": {"nested": "value"},
                "list_data": ["item1", "item2"]
            }
        )
        
        config = ExtractionConfig(
            target_fields=[
                FieldDefinition(
                    name="custom_title",
                    type=FieldType.STRING,
                    required=False,
                    description="Custom title field",
                    extraction_hints=["custom"]
                ),
                FieldDefinition(
                    name="special_data",
                    type=FieldType.OBJECT,
                    required=False,
                    description="Special data object",
                    extraction_hints=["special"]
                )
            ]
        )
        
        result = formatter.format(semantic_info, config)
        
        assert "custom_title" in result.extracted_data
        assert result.extracted_data["custom_title"] == "Custom Title Value"
        assert "special_data" in result.extracted_data
        assert result.extracted_data["special_data"] == {"nested": "value"}
    
    def test_missing_required_fields(self, formatter):
        """Test handling of missing required fields."""
        semantic_info = SemanticInfo()  # Empty semantic info
        
        config = ExtractionConfig(
            target_fields=[
                FieldDefinition(
                    name="required_title",
                    type=FieldType.STRING,
                    required=True,
                    description="Required title field",
                    extraction_hints=["title"]
                )
            ]
        )
        
        result = formatter.format(semantic_info, config)
        
        # Required field should be present but with None value
        assert "required_title" in result.extracted_data
        assert result.extracted_data["required_title"] is None
        
        # Confidence score should be 0.0 for missing field
        title_confidence = next(
            score for score in result.confidence 
            if score.field_name == "required_title"
        )
        assert title_confidence.score == 0.0
        assert title_confidence.method == "not_found"
    
    def test_to_json_serialization(self, formatter, sample_semantic_info, sample_config):
        """Test JSON serialization."""
        formatted_output = formatter.format(sample_semantic_info, sample_config)
        formatted_output.document_info.file_name = "test.docx"
        formatted_output.document_info.format = "word"
        formatted_output.document_info.size = 1024
        
        json_string = formatter.to_json(formatted_output)
        
        # Should be valid JSON
        parsed = json.loads(json_string)
        
        assert "document_info" in parsed
        assert "extracted_data" in parsed
        assert "metadata" in parsed
        assert "confidence" in parsed
        
        # Check document info
        assert parsed["document_info"]["file_name"] == "test.docx"
        assert parsed["document_info"]["format"] == "word"
        assert parsed["document_info"]["size"] == 1024
        
        # Check extracted data
        assert parsed["extracted_data"]["title"] == "Test Document"
        assert parsed["extracted_data"]["purpose"] == "This is a test document for validation"
    
    def test_to_json_compact_format(self, formatter, sample_semantic_info, sample_config):
        """Test compact JSON serialization."""
        formatted_output = formatter.format(sample_semantic_info, sample_config)
        formatted_output.document_info.file_name = "test.docx"
        formatted_output.document_info.format = "word"
        
        json_string = formatter.to_json(formatted_output, indent=None)
        
        # Compact format should not contain newlines (except in data)
        lines = json_string.split('\n')
        assert len(lines) == 1  # Should be single line
    
    def test_confidence_calculation_quality_factors(self, formatter):
        """Test confidence calculation based on content quality."""
        field_def = FieldDefinition(
            name="test_field",
            type=FieldType.STRING,
            required=False,
            description="Test field",
            extraction_hints=["test", "hint"]
        )
        
        semantic_info = SemanticInfo()
        
        # Test short content (low confidence boost)
        short_confidence = formatter._calculate_field_confidence("short", field_def, semantic_info)
        
        # Test long content (higher confidence boost)
        long_content = "This is a much longer piece of content that should receive a higher confidence score"
        long_confidence = formatter._calculate_field_confidence(long_content, field_def, semantic_info)
        
        assert long_confidence > short_confidence
        
        # Test very rich content
        very_long_content = "This is an extremely long and detailed piece of content " * 10
        very_long_confidence = formatter._calculate_field_confidence(very_long_content, field_def, semantic_info)
        
        assert very_long_confidence >= long_confidence
    
    def test_type_consistency_check(self, formatter):
        """Test type consistency checking."""
        # String type
        assert formatter._check_type_consistency("test", FieldType.STRING)
        assert not formatter._check_type_consistency(123, FieldType.STRING)
        
        # Number type
        assert formatter._check_type_consistency(123, FieldType.NUMBER)
        assert formatter._check_type_consistency(123.45, FieldType.NUMBER)
        assert not formatter._check_type_consistency("test", FieldType.NUMBER)
        
        # Array type
        assert formatter._check_type_consistency(["item1", "item2"], FieldType.ARRAY)
        assert not formatter._check_type_consistency("test", FieldType.ARRAY)
        
        # Object type
        assert formatter._check_type_consistency({"key": "value"}, FieldType.OBJECT)
        assert not formatter._check_type_consistency("test", FieldType.OBJECT)
    
    def test_extraction_method_determination(self, formatter):
        """Test extraction method determination."""
        # Title field
        title_field = FieldDefinition(
            name="document_title", type=FieldType.STRING, required=True,
            description="Title", extraction_hints=[]
        )
        assert formatter._determine_extraction_method(title_field) == "semantic_title_extraction"
        
        # Purpose field
        purpose_field = FieldDefinition(
            name="purpose", type=FieldType.STRING, required=True,
            description="Purpose", extraction_hints=[]
        )
        assert formatter._determine_extraction_method(purpose_field) == "semantic_purpose_extraction"
        
        # Custom field
        custom_field = FieldDefinition(
            name="custom_field", type=FieldType.STRING, required=False,
            description="Custom", extraction_hints=[]
        )
        assert formatter._determine_extraction_method(custom_field) == "custom_field_extraction"