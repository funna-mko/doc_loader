"""Tests for the error handling system."""

import pytest
import tempfile
import json
from pathlib import Path
from unittest.mock import Mock, patch
from datetime import datetime

from document_parser.utils.error_handler import (
    ErrorClassifier, DiagnosticCollector, ErrorHandler,
    handle_format_error, handle_config_error, handle_processing_error
)
from document_parser.utils.exceptions import (
    UnsupportedFormatError, ConfigurationError, ExtractionError,
    ValidationError, OCRError, AIModelError, CorruptedFileError,
    InsufficientContentError, JSONSerializationError
)
from document_parser.models.analysis import ErrorType, ErrorResponse, FormattedOutput
from document_parser.models.config import ExtractionConfig, FieldDefinition, FieldType


class TestErrorClassifier:
    """Test the ErrorClassifier class."""
    
    def test_classify_unsupported_format_error(self):
        """Test classification of unsupported format errors."""
        error = UnsupportedFormatError("File format .xyz is not supported")
        error_type, error_code = ErrorClassifier.classify_error(error)
        
        assert error_type == ErrorType.FORMAT
        assert error_code == "1001"
    
    def test_classify_configuration_error(self):
        """Test classification of configuration errors."""
        error = ConfigurationError("Missing required field 'target_fields'")
        error_type, error_code = ErrorClassifier.classify_error(error)
        
        assert error_type == ErrorType.CONFIG
        assert error_code == "2002"  # missing_required_field
    
    def test_classify_extraction_error(self):
        """Test classification of extraction errors."""
        error = ExtractionError("Insufficient content for extraction")
        error_type, error_code = ErrorClassifier.classify_error(error)
        
        assert error_type == ErrorType.CONTENT
        assert error_code == "3001"  # insufficient_content
    
    def test_classify_validation_error(self):
        """Test classification of validation errors."""
        error = ValidationError("Output validation failed")
        error_type, error_code = ErrorClassifier.classify_error(error)
        
        assert error_type == ErrorType.OUTPUT
        assert error_code == "5002"  # validation_failure
    
    def test_classify_ocr_error(self):
        """Test classification of OCR errors."""
        error = OCRError("OCR processing failed")
        error_type, error_code = ErrorClassifier.classify_error(error)
        
        assert error_type == ErrorType.PROCESSING
        assert error_code == "4001"  # ocr_failure
    
    def test_classify_file_not_found_error(self):
        """Test classification of file not found errors."""
        error = FileNotFoundError("File not found: test.xlsx")
        error_type, error_code = ErrorClassifier.classify_error(error)
        
        assert error_type == ErrorType.FORMAT
        assert error_code == "1005"  # file_not_found
    
    def test_classify_memory_error(self):
        """Test classification of memory errors."""
        error = MemoryError("Out of memory")
        error_type, error_code = ErrorClassifier.classify_error(error)
        
        assert error_type == ErrorType.PROCESSING
        assert error_code == "4006"  # memory_error
    
    def test_classify_by_message_ocr(self):
        """Test classification by error message for OCR-related errors."""
        error = Exception("tesseract failed to process image")
        error_type, error_code = ErrorClassifier.classify_error(error)
        
        assert error_type == ErrorType.PROCESSING
        assert error_code == "4001"  # ocr_failure
    
    def test_classify_by_message_json(self):
        """Test classification by error message for JSON-related errors."""
        error = Exception("JSON serialization failed")
        error_type, error_code = ErrorClassifier.classify_error(error)
        
        assert error_type == ErrorType.OUTPUT
        assert error_code == "5001"  # json_serialization_error
    
    def test_get_solutions(self):
        """Test getting solution suggestions for error codes."""
        solutions = ErrorClassifier.get_solutions("1001")
        
        assert isinstance(solutions, list)
        assert len(solutions) > 0
        assert any("supported extension" in solution.lower() for solution in solutions)
    
    def test_get_solutions_unknown_code(self):
        """Test getting solutions for unknown error codes."""
        solutions = ErrorClassifier.get_solutions("9999")
        
        assert isinstance(solutions, list)
        assert len(solutions) > 0
        assert any("documentation" in solution.lower() for solution in solutions)


class TestDiagnosticCollector:
    """Test the DiagnosticCollector class."""
    
    def test_collect_system_info(self):
        """Test collecting system information."""
        info = DiagnosticCollector.collect_system_info()
        
        assert "python_version" in info
        assert "platform" in info
        assert "timestamp" in info
        assert "memory_usage" in info
        assert "available_space" in info
    
    def test_collect_file_info_existing_file(self):
        """Test collecting file information for existing file."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as f:
            f.write("test content")
            temp_path = f.name
        
        try:
            info = DiagnosticCollector.collect_file_info(temp_path)
            
            assert "file_path" in info
            assert "file_size" in info
            assert "file_extension" in info
            assert info["file_extension"] == ".txt"
            assert "is_readable" in info
            assert "modified_time" in info
            assert "created_time" in info
        finally:
            Path(temp_path).unlink()
    
    def test_collect_file_info_nonexistent_file(self):
        """Test collecting file information for non-existent file."""
        info = DiagnosticCollector.collect_file_info("nonexistent_file.txt")
        
        assert "error" in info
        assert "File does not exist" in info["error"]
    
    def test_collect_processing_context(self):
        """Test collecting processing context."""
        context = DiagnosticCollector.collect_processing_context(
            "text_extraction",
            method="ocr",
            confidence=0.8
        )
        
        assert context["processing_stage"] == "text_extraction"
        assert "stage_timestamp" in context
        assert context["context_data"]["method"] == "ocr"
        assert context["context_data"]["confidence"] == 0.8
        assert "stack_trace" in context
    
    def test_collect_error_context(self):
        """Test collecting error context."""
        try:
            raise ValueError("Test error message")
        except ValueError as e:
            context = DiagnosticCollector.collect_error_context(e)
            
            assert context["error_type"] == "ValueError"
            assert context["error_message"] == "Test error message"
            assert "traceback" in context
            assert "error_location" in context


class TestErrorHandler:
    """Test the ErrorHandler class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.handler = ErrorHandler()
        self.test_config = ExtractionConfig(
            target_fields=[
                FieldDefinition(
                    name="title",
                    type=FieldType.STRING,
                    description="Document title"
                )
            ]
        )
    
    def test_handle_error_basic(self):
        """Test basic error handling."""
        error = UnsupportedFormatError("Unsupported format")
        
        response = self.handler.handle_error(
            error=error,
            file_name="test.xyz",
            processing_stage="format_detection"
        )
        
        assert isinstance(response, ErrorResponse)
        assert response.error_code == "1001"
        assert response.error_type == ErrorType.FORMAT
        assert "Unsupported format" in response.message
        assert response.details.file_name == "test.xyz"
        assert response.details.processing_stage == "format_detection"
        assert len(response.suggestions) > 0
    
    def test_handle_error_with_context(self):
        """Test error handling with additional context."""
        error = ExtractionError("Field not found")
        context = {
            "failed_fields": ["title", "summary"],
            "method": "nlp_extraction"
        }
        
        response = self.handler.handle_error(
            error=error,
            file_name="document.pdf",
            processing_stage="semantic_extraction",
            context=context
        )
        
        assert response.details.failed_fields == ["title", "summary"]
        assert "method_info" in response.details.diagnostic_info
        assert response.details.diagnostic_info["method_info"]["processing_method"] == "nlp_extraction"
    
    def test_handle_error_with_partial_results(self):
        """Test error handling with partial results."""
        error = ValidationError("Some fields failed validation")
        
        # Create mock partial results
        partial_results = Mock(spec=FormattedOutput)
        partial_results.extracted_data = {"title": "Test Document"}
        
        response = self.handler.handle_error(
            error=error,
            file_name="test.docx",
            processing_stage="output_validation",
            partial_results=partial_results
        )
        
        assert response.partial_results is not None
        assert response.partial_results.extracted_data["title"] == "Test Document"
    
    def test_validate_and_handle_config_valid(self):
        """Test configuration validation with valid config."""
        result = self.handler.validate_and_handle_config(self.test_config)
        assert result is None  # No error for valid config
    
    def test_validate_and_handle_config_invalid(self):
        """Test configuration validation with invalid config."""
        # Test with None config
        result = self.handler.validate_and_handle_config(None)
        assert isinstance(result, ErrorResponse)
        assert result.error_type == ErrorType.CONFIG
    
    def test_validate_and_handle_config_empty_fields(self):
        """Test configuration validation with empty target fields."""
        # Create a mock config object that bypasses pydantic validation
        class MockConfig:
            def __init__(self):
                self.target_fields = []
        
        invalid_config = MockConfig()
        
        result = self.handler.validate_and_handle_config(invalid_config)
        assert isinstance(result, ErrorResponse)
        assert result.error_type == ErrorType.CONFIG
    
    def test_create_partial_error_response(self):
        """Test creating error response with partial results."""
        from document_parser.utils.exceptions import ProcessingError
        
        error = ProcessingError("Processing incomplete")
        partial_results = Mock(spec=FormattedOutput)
        
        response = self.handler.create_partial_error_response(
            error=error,
            file_name="test.xlsx",
            processing_stage="ai_processing",
            partial_results=partial_results
        )
        
        assert "Partial results are available" in response.message
        assert response.partial_results is not None
    
    def test_aggregate_errors(self):
        """Test aggregating multiple errors."""
        errors = [
            OCRError("OCR failed"),
            AIModelError("AI model unavailable"),
            ValidationError("Validation failed")
        ]
        
        context = {
            "file_name": "test.pdf",
            "processing_stage": "multiple_stages"
        }
        
        response = self.handler.aggregate_errors(errors, context)
        
        assert "Multiple errors occurred" in response.message
        assert response.error_code.endswith("_MULTIPLE")
        assert "error_1" in response.details.diagnostic_info
        assert "error_2" in response.details.diagnostic_info
        assert "error_3" in response.details.diagnostic_info
    
    def test_aggregate_errors_empty_list(self):
        """Test aggregating empty error list."""
        with pytest.raises(ValueError, match="No errors provided"):
            self.handler.aggregate_errors([], {})


class TestConvenienceFunctions:
    """Test convenience functions for error handling."""
    
    def test_handle_format_error(self):
        """Test format error convenience function."""
        error = CorruptedFileError("File is corrupted")
        
        response = handle_format_error("corrupted.xlsx", error)
        
        assert isinstance(response, ErrorResponse)
        assert response.error_type == ErrorType.FORMAT
        assert response.details.file_name == "corrupted.xlsx"
        assert response.details.processing_stage == "format_detection"
    
    def test_handle_config_error(self):
        """Test configuration error convenience function."""
        config = {"invalid": "config"}
        error = ConfigurationError("Invalid configuration")
        
        response = handle_config_error(config, error)
        
        assert isinstance(response, ErrorResponse)
        assert response.error_type == ErrorType.CONFIG
        assert response.details.file_name == "configuration"
        assert response.details.processing_stage == "config_validation"
    
    def test_handle_processing_error(self):
        """Test processing error convenience function."""
        error = AIModelError("Model failed")
        
        response = handle_processing_error(
            file_name="test.pdf",
            stage="ai_analysis",
            error=error,
            model_name="test_model",
            confidence_threshold=0.8
        )
        
        assert isinstance(response, ErrorResponse)
        assert response.error_type == ErrorType.PROCESSING
        assert response.details.file_name == "test.pdf"
        assert response.details.processing_stage == "ai_analysis"


class TestErrorHandlerIntegration:
    """Integration tests for the error handling system."""
    
    def test_end_to_end_error_handling(self):
        """Test complete error handling workflow."""
        handler = ErrorHandler()
        
        # Simulate a complex error scenario
        try:
            # This would normally be actual processing code
            raise InsufficientContentError("Document contains only numerical data")
        except Exception as e:
            response = handler.handle_error(
                error=e,
                file_name="data_only.xlsx",
                processing_stage="semantic_extraction",
                context={
                    "config": ExtractionConfig(
                        target_fields=[
                            FieldDefinition(
                                name="purpose",
                                type=FieldType.STRING,
                                description="Document purpose"
                            )
                        ]
                    ),
                    "failed_fields": ["purpose", "summary"],
                    "method": "nlp_analysis"
                }
            )
        
        # Verify comprehensive error response
        assert isinstance(response, ErrorResponse)
        assert response.error_type == ErrorType.CONTENT
        assert response.error_code == "3001"
        assert "numerical data" in response.message.lower()
        assert len(response.suggestions) > 0
        assert response.details.failed_fields == ["purpose", "summary"]
        
        # Verify diagnostic information
        diagnostics = response.details.diagnostic_info
        assert "system" in diagnostics
        assert "file" in diagnostics
        assert "processing" in diagnostics
        assert "error" in diagnostics
        assert "config_info" in diagnostics
        assert "method_info" in diagnostics
    
    def test_error_response_serialization(self):
        """Test that error responses can be serialized to JSON."""
        handler = ErrorHandler()
        error = JSONSerializationError("Failed to serialize output")
        
        response = handler.handle_error(
            error=error,
            file_name="test.docx",
            processing_stage="json_formatting"
        )
        
        # Convert to dict (simulating JSON serialization)
        response_dict = {
            "error_code": response.error_code,
            "error_type": response.error_type.value,
            "message": response.message,
            "suggestions": response.suggestions,
            "details": {
                "file_name": response.details.file_name,
                "processing_stage": response.details.processing_stage,
                "failed_fields": response.details.failed_fields
            }
        }
        
        # Verify it can be JSON serialized
        json_str = json.dumps(response_dict)
        assert isinstance(json_str, str)
        assert response.error_code in json_str
        
        # Verify it can be deserialized
        parsed = json.loads(json_str)
        assert parsed["error_code"] == response.error_code
        assert parsed["error_type"] == response.error_type.value


if __name__ == "__main__":
    pytest.main([__file__])