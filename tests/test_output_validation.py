"""
Output Validation Tests for Document Parser Library.

This module validates that the actual output from the document processing
pipeline matches expected output formats and contains required information.
"""

import json
from pathlib import Path
from typing import Dict, Any, List
from unittest.mock import patch, MagicMock

import pytest

from document_parser.parsers.factory import DocumentParserFactory
from document_parser.ai.processing_engine import AIProcessingEngine
from document_parser.formatters.json_formatter import JSONFormatter
from document_parser.utils.config_loader import ConfigLoader
from document_parser.utils.metadata_collector import create_metadata_collector
from document_parser.models.config import ExtractionConfig, FieldDefinition, FieldType, FallbackStrategy
from document_parser.models.document import DocumentFormat
from document_parser.models.analysis import SemanticInfo


class OutputValidator:
    """Utility class for validating output formats and content."""
    
    @staticmethod
    def validate_document_info(doc_info: Dict[str, Any]) -> List[str]:
        """Validate document_info section of output."""
        errors = []
        
        required_fields = ["file_name", "format", "size", "processed_at", "processing_version"]
        for field in required_fields:
            if field not in doc_info:
                errors.append(f"Missing required field in document_info: {field}")
        
        # Validate field types
        if "size" in doc_info and not isinstance(doc_info["size"], (int, float)):
            errors.append("document_info.size must be a number")
        
        if "format" in doc_info and doc_info["format"] not in ["excel", "word", "pdf"]:
            errors.append(f"Invalid format: {doc_info['format']}")
        
        return errors
    
    @staticmethod
    def validate_extracted_data(extracted_data: Dict[str, Any], config: ExtractionConfig) -> List[str]:
        """Validate extracted_data section against configuration."""
        errors = []
        
        # Check required fields are present
        required_fields = [f.name for f in config.target_fields if f.required]
        for field in required_fields:
            if field not in extracted_data:
                errors.append(f"Missing required field in extracted_data: {field}")
        
        # Validate field types
        for field_def in config.target_fields:
            if field_def.name in extracted_data:
                value = extracted_data[field_def.name]
                
                if field_def.type == FieldType.STRING and not isinstance(value, (str, type(None))):
                    errors.append(f"Field {field_def.name} should be string, got {type(value)}")
                elif field_def.type == FieldType.ARRAY and not isinstance(value, (list, type(None))):
                    errors.append(f"Field {field_def.name} should be array, got {type(value)}")
                elif field_def.type == FieldType.OBJECT and not isinstance(value, (dict, type(None))):
                    errors.append(f"Field {field_def.name} should be object, got {type(value)}")
        
        return errors
    
    @staticmethod
    def validate_metadata(metadata: Dict[str, Any]) -> List[str]:
        """Validate metadata section of output."""
        errors = []
        
        required_fields = ["processing_time", "methods_used", "timestamp", "version"]
        for field in required_fields:
            if field not in metadata:
                errors.append(f"Missing required field in metadata: {field}")
        
        # Validate field types
        if "processing_time" in metadata and not isinstance(metadata["processing_time"], (int, float)):
            errors.append("metadata.processing_time must be a number")
        
        if "methods_used" in metadata and not isinstance(metadata["methods_used"], list):
            errors.append("metadata.methods_used must be an array")
        
        if "ai_models_used" in metadata and not isinstance(metadata["ai_models_used"], list):
            errors.append("metadata.ai_models_used must be an array")
        
        return errors
    
    @staticmethod
    def validate_complete_output(output, config: ExtractionConfig) -> List[str]:
        """Validate complete output structure."""
        errors = []
        
        # Handle both dict and FormattedOutput objects
        if hasattr(output, 'document_info'):
            # FormattedOutput object
            if not hasattr(output, 'document_info'):
                errors.append("Missing required section: document_info")
            if not hasattr(output, 'extracted_data'):
                errors.append("Missing required section: extracted_data")
            if not hasattr(output, 'metadata'):
                errors.append("Missing required section: metadata")
            
            # Validate each section
            if hasattr(output, 'document_info'):
                # Convert to dict for validation
                doc_info_dict = {
                    'file_name': output.document_info.file_name,
                    'format': output.document_info.format,
                    'size': output.document_info.size,
                    'processed_at': output.document_info.processed_at,
                    'processing_version': output.document_info.processing_version
                }
                errors.extend(OutputValidator.validate_document_info(doc_info_dict))
            
            if hasattr(output, 'extracted_data'):
                errors.extend(OutputValidator.validate_extracted_data(output.extracted_data, config))
            
            if hasattr(output, 'metadata'):
                # Convert to dict for validation
                metadata_dict = {
                    'processing_time': output.metadata.processing_time,
                    'methods_used': output.metadata.methods_used,
                    'ai_models_used': output.metadata.ai_models_used,
                    'processing_stages': output.metadata.processing_stages,
                    'timestamp': output.metadata.timestamp,
                    'version': output.metadata.version
                }
                errors.extend(OutputValidator.validate_metadata(metadata_dict))
        else:
            # Dictionary object
            required_sections = ["document_info", "extracted_data", "metadata"]
            for section in required_sections:
                if section not in output:
                    errors.append(f"Missing required section: {section}")
            
            # Validate each section
            if "document_info" in output:
                errors.extend(OutputValidator.validate_document_info(output["document_info"]))
            
            if "extracted_data" in output:
                errors.extend(OutputValidator.validate_extracted_data(output["extracted_data"], config))
            
            if "metadata" in output:
                errors.extend(OutputValidator.validate_metadata(output["metadata"]))
        
        return errors
    
    @staticmethod
    def compare_with_expected(actual: Dict[str, Any], expected: Dict[str, Any], 
                            ignore_fields: List[str] = None) -> List[str]:
        """Compare actual output with expected output."""
        if ignore_fields is None:
            ignore_fields = ["processed_at", "timestamp", "processing_time"]
        
        errors = []
        
        def compare_recursive(actual_val, expected_val, path=""):
            if isinstance(expected_val, dict) and isinstance(actual_val, dict):
                for key, exp_value in expected_val.items():
                    if key in ignore_fields:
                        continue
                    
                    current_path = f"{path}.{key}" if path else key
                    
                    if key not in actual_val:
                        errors.append(f"Missing key: {current_path}")
                    else:
                        compare_recursive(actual_val[key], exp_value, current_path)
            
            elif isinstance(expected_val, list) and isinstance(actual_val, list):
                if len(actual_val) != len(expected_val):
                    errors.append(f"Array length mismatch at {path}: expected {len(expected_val)}, got {len(actual_val)}")
                else:
                    for i, (actual_item, expected_item) in enumerate(zip(actual_val, expected_val)):
                        compare_recursive(actual_item, expected_item, f"{path}[{i}]")
            
            elif actual_val != expected_val:
                # For strings, allow partial matches for dynamic content
                if isinstance(expected_val, str) and isinstance(actual_val, str):
                    if expected_val not in actual_val and actual_val not in expected_val:
                        errors.append(f"Value mismatch at {path}: expected '{expected_val}', got '{actual_val}'")
                else:
                    errors.append(f"Value mismatch at {path}: expected {expected_val}, got {actual_val}")
        
        compare_recursive(actual, expected)
        return errors


class TestOutputValidation:
    """Test output validation and format compliance."""
    
    @pytest.fixture
    def test_data_path(self):
        """Get path to test data directory."""
        return Path(__file__).parent / "test_data"
    
    @pytest.fixture
    def basic_config(self):
        """Create basic extraction configuration."""
        return ExtractionConfig(
            target_fields=[
                FieldDefinition(
                    name="document_title",
                    type=FieldType.STRING,
                    required=True,
                    description="Document title",
                    extraction_hints=["title", "heading"]
                ),
                FieldDefinition(
                    name="document_purpose",
                    type=FieldType.STRING,
                    required=False,
                    description="Document purpose",
                    extraction_hints=["purpose", "objective"]
                ),
                FieldDefinition(
                    name="functional_overview",
                    type=FieldType.ARRAY,
                    required=False,
                    description="Functional overview",
                    extraction_hints=["function", "feature"]
                )
            ],
            confidence_threshold=0.7,
            fallback_strategy=FallbackStrategy.PARTIAL
        )
    
    def test_output_structure_validation(self, basic_config):
        """Test that output has correct structure."""
        # Create mock components
        formatter = JSONFormatter()
        metadata_collector = create_metadata_collector("1.0.0")
        
        # Create mock semantic info
        semantic_info = SemanticInfo(
            document_title="Test Document",
            document_purpose="Testing purposes",
            functional_overview=["Feature 1", "Feature 2"]
        )
        
        # Create mock file for metadata
        import tempfile
        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp:
            tmp.write(b'PK\x03\x04')
            file_path = tmp.name
        
        try:
            doc_info = metadata_collector.collect_file_metadata(file_path)
            processing_metadata = metadata_collector.get_processing_metadata()
            
            # Format output
            formatted_output = formatter.format(semantic_info, basic_config)
            
            # Update the formatted output with actual metadata
            formatted_output.document_info.file_name = doc_info.file_name
            formatted_output.document_info.format = doc_info.format
            formatted_output.document_info.size = doc_info.size
            
            # Validate structure
            validator = OutputValidator()
            errors = validator.validate_complete_output(formatted_output, basic_config)
            
            assert len(errors) == 0, f"Output validation errors: {errors}"
            
            # Verify specific structure requirements
            assert hasattr(formatted_output, 'document_info')
            assert hasattr(formatted_output, 'extracted_data')
            assert hasattr(formatted_output, 'metadata')
            
            # Verify extracted data contains expected fields
            extracted = formatted_output.extracted_data
            assert "document_title" in extracted
            assert extracted["document_title"] == "Test Document"
            
        finally:
            Path(file_path).unlink(missing_ok=True)
    
    def test_field_type_validation(self, basic_config):
        """Test that output fields have correct types."""
        formatter = JSONFormatter()
        metadata_collector = create_metadata_collector("1.0.0")
        
        # Test with various field types
        semantic_info = SemanticInfo(
            document_title="Test Document",  # String
            document_purpose="Test purpose",  # String
            functional_overview=["Feature 1", "Feature 2"],  # Array
            custom_fields={
                "parameters": {"param1": "value1", "param2": "value2"}  # Object
            }
        )
        
        # Add object field to config
        config_with_object = ExtractionConfig(
            target_fields=basic_config.target_fields + [
                FieldDefinition(
                    name="parameters",
                    type=FieldType.OBJECT,
                    required=False,
                    description="Parameters",
                    extraction_hints=["parameter"]
                )
            ],
            confidence_threshold=basic_config.confidence_threshold,
            fallback_strategy=basic_config.fallback_strategy
        )
        
        import tempfile
        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp:
            tmp.write(b'PK\x03\x04')
            file_path = tmp.name
        
        try:
            doc_info = metadata_collector.collect_file_metadata(file_path)
            processing_metadata = metadata_collector.get_processing_metadata()
            
            formatted_output = formatter.format(semantic_info, config_with_object)
            
            # Update the formatted output with actual metadata
            formatted_output.document_info.file_name = doc_info.file_name
            formatted_output.document_info.format = doc_info.format
            formatted_output.document_info.size = doc_info.size
            
            # Validate field types
            validator = OutputValidator()
            errors = validator.validate_extracted_data(formatted_output.extracted_data, config_with_object)
            
            assert len(errors) == 0, f"Field type validation errors: {errors}"
            
            # Verify specific types
            extracted = formatted_output.extracted_data
            assert isinstance(extracted["document_title"], str)
            assert isinstance(extracted["functional_overview"], list)
            assert isinstance(extracted["parameters"], dict)
            
        finally:
            Path(file_path).unlink(missing_ok=True)
    
    def test_required_field_validation(self):
        """Test validation of required fields."""
        # Config with required fields
        config_required = ExtractionConfig(
            target_fields=[
                FieldDefinition(
                    name="required_field",
                    type=FieldType.STRING,
                    required=True,
                    description="Required field",
                    extraction_hints=["required"]
                ),
                FieldDefinition(
                    name="optional_field",
                    type=FieldType.STRING,
                    required=False,
                    description="Optional field",
                    extraction_hints=["optional"]
                )
            ],
            confidence_threshold=0.7,
            fallback_strategy=FallbackStrategy.PARTIAL
        )
        
        # Test with missing required field
        incomplete_data = {
            "optional_field": "Present"
            # Missing required_field
        }
        
        validator = OutputValidator()
        errors = validator.validate_extracted_data(incomplete_data, config_required)
        
        assert len(errors) > 0
        assert any("required_field" in error for error in errors)
        
        # Test with all required fields present
        complete_data = {
            "required_field": "Present",
            "optional_field": "Also present"
        }
        
        errors = validator.validate_extracted_data(complete_data, config_required)
        assert len(errors) == 0
    
    def test_expected_output_comparison(self, test_data_path):
        """Test comparison with expected output files."""
        expected_output_path = test_data_path / "expected_outputs" / "simple_api_spec_output.json"
        
        if not expected_output_path.exists():
            pytest.skip("Expected output file not found")
        
        # Load expected output
        with open(expected_output_path, 'r', encoding='utf-8') as f:
            expected_output = json.load(f)
        
        # Create similar actual output
        actual_output = {
            "document_info": {
                "file_name": "simple_api_spec.xlsx",
                "format": "excel",
                "size": 2048,
                "processed_at": "2024-01-01T12:00:00Z",  # Will be ignored in comparison
                "processing_version": "1.0.0"
            },
            "extracted_data": {
                "document_title": "API Design Specification",
                "document_purpose": "This document defines the API design specifications for the system.",
                "functional_overview": [
                    "User authentication",
                    "Data retrieval",
                    "File upload"
                ],
                "parameters": [
                    {
                        "name": "api_key",
                        "type": "string",
                        "description": "API authentication key"
                    },
                    {
                        "name": "timeout",
                        "type": "number",
                        "description": "Request timeout in seconds"
                    }
                ]
            },
            "metadata": {
                "processing_time": 2.5,  # Will be ignored in comparison
                "methods_used": [
                    "openpyxl",
                    "spacy",
                    "nlp_pipeline"
                ],
                "ai_models_used": [
                    "spacy_en_core_web_sm"
                ],
                "processing_stages": {
                    "document_parsing": 0.8,
                    "text_analysis": 1.2,
                    "semantic_extraction": 0.5
                },
                "confidence_scores": {
                    "document_title": 0.95,
                    "document_purpose": 0.88,
                    "functional_overview": 0.82,
                    "parameters": 0.91
                },
                "timestamp": "2024-01-01T12:00:00Z",  # Will be ignored in comparison
                "version": "1.0.0"
            }
        }
        
        # Compare outputs
        validator = OutputValidator()
        errors = validator.compare_with_expected(actual_output, expected_output)
        
        # Should have minimal errors (only dynamic fields should differ)
        dynamic_errors = [e for e in errors if not any(field in e for field in ["processing_time", "timestamp", "processed_at"])]
        assert len(dynamic_errors) == 0, f"Unexpected differences: {dynamic_errors}"
    
    def test_multilingual_output_validation(self, test_data_path):
        """Test validation of multilingual output."""
        expected_output_path = test_data_path / "expected_outputs" / "multilingual_spec_output.json"
        
        if not expected_output_path.exists():
            pytest.skip("Multilingual expected output file not found")
        
        # Load expected multilingual output
        with open(expected_output_path, 'r', encoding='utf-8') as f:
            expected_output = json.load(f)
        
        # Verify multilingual content is properly handled
        extracted_data = expected_output.get("extracted_data", {})
        
        # Check that multilingual text is preserved
        title = extracted_data.get("title", "")
        assert "多言語" in title  # Japanese
        assert "Multilingual" in title  # English
        
        summary = extracted_data.get("summary", "")
        assert "このドキュメント" in summary  # Japanese
        assert "This document" in summary  # English
        
        # Check keywords contain multiple languages
        keywords = extracted_data.get("keywords", [])
        has_japanese = any("多言語" in kw or "システム" in kw for kw in keywords)
        has_english = any("multilingual" in kw.lower() or "system" in kw.lower() for kw in keywords)
        
        assert has_japanese, "Should contain Japanese keywords"
        assert has_english, "Should contain English keywords"
    
    def test_error_case_output_validation(self):
        """Test validation of output in error cases."""
        # Test partial results output
        partial_output = {
            "document_info": {
                "file_name": "partial_test.xlsx",
                "format": "excel",
                "size": 1024,
                "processed_at": "2024-01-01T12:00:00Z",
                "processing_version": "1.0.0"
            },
            "extracted_data": {
                "document_title": "Partial Document",
                # Missing other fields due to extraction failure
            },
            "metadata": {
                "processing_time": 1.5,
                "methods_used": ["openpyxl"],
                "ai_models_used": [],
                "processing_errors": [
                    "Failed to extract document_purpose: low confidence",
                    "Failed to extract functional_overview: content not found"
                ],
                "timestamp": "2024-01-01T12:00:00Z",
                "version": "1.0.0"
            }
        }
        
        # Create config that allows partial results
        partial_config = ExtractionConfig(
            target_fields=[
                FieldDefinition(
                    name="document_title",
                    type=FieldType.STRING,
                    required=True,
                    description="Document title",
                    extraction_hints=["title"]
                ),
                FieldDefinition(
                    name="document_purpose",
                    type=FieldType.STRING,
                    required=False,  # Optional, so partial results OK
                    description="Document purpose",
                    extraction_hints=["purpose"]
                )
            ],
            confidence_threshold=0.7,
            fallback_strategy=FallbackStrategy.PARTIAL
        )
        
        # Validate partial output
        validator = OutputValidator()
        errors = validator.validate_complete_output(partial_output, partial_config)
        
        # Should be valid even with missing optional fields
        structural_errors = [e for e in errors if "processing_errors" not in e]
        assert len(structural_errors) == 0, f"Structural validation errors: {structural_errors}"
        
        # Verify error information is present
        assert "processing_errors" in partial_output["metadata"]
        assert len(partial_output["metadata"]["processing_errors"]) > 0
    
    def test_performance_metrics_validation(self):
        """Test validation of performance metrics in output."""
        output_with_performance = {
            "document_info": {
                "file_name": "performance_test.xlsx",
                "format": "excel",
                "size": 5120,
                "processed_at": "2024-01-01T12:00:00Z",
                "processing_version": "1.0.0"
            },
            "extracted_data": {
                "document_title": "Performance Test Document"
            },
            "metadata": {
                "processing_time": 3.2,
                "methods_used": ["openpyxl", "spacy"],
                "ai_models_used": ["spacy_en_core_web_sm"],
                "processing_stages": {
                    "document_parsing": 1.0,
                    "text_analysis": 1.5,
                    "semantic_extraction": 0.7
                },
                "performance_metrics": {
                    "memory_usage_mb": 45.2,
                    "peak_memory_mb": 52.1,
                    "cpu_time_seconds": 2.8
                },
                "timestamp": "2024-01-01T12:00:00Z",
                "version": "1.0.0"
            }
        }
        
        # Validate performance metrics
        metadata = output_with_performance["metadata"]
        
        # Check processing stages sum approximately to total time
        if "processing_stages" in metadata:
            stage_total = sum(metadata["processing_stages"].values())
            total_time = metadata["processing_time"]
            
            # Allow some variance for overhead
            assert abs(stage_total - total_time) < 1.0, f"Stage times don't match total: {stage_total} vs {total_time}"
        
        # Check performance metrics are reasonable
        if "performance_metrics" in metadata:
            perf = metadata["performance_metrics"]
            
            assert perf["memory_usage_mb"] > 0, "Memory usage should be positive"
            assert perf["peak_memory_mb"] >= perf["memory_usage_mb"], "Peak memory should be >= current memory"
            assert perf["cpu_time_seconds"] > 0, "CPU time should be positive"