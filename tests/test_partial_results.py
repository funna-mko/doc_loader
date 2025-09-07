"""Tests for partial results and fallback functionality."""

import pytest
from datetime import datetime
from unittest.mock import Mock, patch

from document_parser.utils.partial_results import (
    PartialResultsManager, ProcessingContext, ProcessingStage, 
    FallbackMethod, PartialResult
)
from document_parser.models.config import ExtractionConfig, FieldDefinition, FieldType, FallbackStrategy
from document_parser.models.analysis import ErrorType, FormattedOutput
from document_parser.utils.exceptions import ProcessingError, ExtractionError


class TestPartialResultsManager:
    """Test cases for PartialResultsManager."""
    
    @pytest.fixture
    def manager(self):
        """Create a PartialResultsManager instance."""
        return PartialResultsManager(min_confidence_threshold=0.3)
    
    @pytest.fixture
    def config(self):
        """Create a test extraction configuration."""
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
                    required=False,
                    description="Document purpose",
                    extraction_hints=["purpose", "目的"]
                )
            ],
            confidence_threshold=0.7,
            fallback_strategy=FallbackStrategy.PARTIAL
        )
    
    @pytest.fixture
    def context(self, config):
        """Create a test processing context."""
        return ProcessingContext(
            file_path="test_document.pdf",
            config=config,
            current_stage=ProcessingStage.PARSING
        )
    
    def test_preserve_partial_result(self, manager, context):
        """Test preserving partial results."""
        data = {"title": "Test Document", "confidence_score": 0.8}
        
        result = manager.preserve_partial_result(
            context=context,
            stage=ProcessingStage.TEXT_ANALYSIS,
            data=data,
            confidence=0.8,
            method_used="nlp_extraction"
        )
        
        assert isinstance(result, PartialResult)
        assert result.stage == ProcessingStage.TEXT_ANALYSIS
        assert result.data == data
        assert result.confidence == 0.8
        assert result.method_used == "nlp_extraction"
        assert not result.fallback_applied
        assert len(context.partial_results) == 1
    
    def test_apply_fallback_simple_text_extraction(self, manager, context):
        """Test fallback with simple text extraction."""
        error = ProcessingError("AI processing failed")
        input_data = {
            "text_content": [
                {"text": "Document Title: Test Document"},
                {"text": "This is the main content of the document."}
            ]
        }
        
        result = manager.apply_fallback(
            context=context,
            stage=ProcessingStage.TEXT_ANALYSIS,
            error=error,
            input_data=input_data
        )
        
        assert result is not None
        assert result.fallback_applied
        assert result.fallback_method == FallbackMethod.RULE_BASED_EXTRACTION
        assert "extracted_text" in result.data or any(field in result.data for field in ["title", "purpose"])
        assert result.confidence > 0
    
    def test_apply_fallback_basic_ocr(self, manager, context):
        """Test fallback with basic OCR."""
        error = ProcessingError("Image analysis failed")
        input_data = {
            "visual_elements": [
                {"id": "img1", "type": "image", "content": "mock_image_data"},
                {"id": "img2", "type": "image", "content": "mock_image_data"}
            ]
        }
        
        result = manager.apply_fallback(
            context=context,
            stage=ProcessingStage.VISUAL_ANALYSIS,
            error=error,
            input_data=input_data
        )
        
        assert result is not None
        assert result.fallback_applied
        assert result.fallback_method == FallbackMethod.BASIC_OCR
        assert "ocr_results" in result.data
        assert len(result.data["ocr_results"]) == 2
    
    def test_rule_based_extraction(self, manager, context):
        """Test rule-based extraction fallback."""
        input_data = {
            "text_content": "Title: Test Document\nPurpose: This document is for testing\nContent follows..."
        }
        
        result = manager._rule_based_extraction(input_data, context.config)
        
        assert result is not None
        assert "title" in result or "purpose" in result
        assert result["quality_score"] > 0
    
    def test_filter_by_confidence(self, manager):
        """Test confidence-based filtering."""
        partial_results = [
            PartialResult(
                stage=ProcessingStage.TEXT_ANALYSIS,
                data={"field1": "value1"},
                confidence=0.8,
                timestamp=datetime.now(),
                method_used="method1"
            ),
            PartialResult(
                stage=ProcessingStage.VISUAL_ANALYSIS,
                data={"field2": "value2"},
                confidence=0.2,
                timestamp=datetime.now(),
                method_used="method2"
            ),
            PartialResult(
                stage=ProcessingStage.AI_PROCESSING,
                data={"field3": "value3"},
                confidence=0.5,
                timestamp=datetime.now(),
                method_used="method3"
            )
        ]
        
        filtered = manager.filter_by_confidence(partial_results, min_confidence=0.4)
        
        assert len(filtered) == 2
        assert all(result.confidence >= 0.4 for result in filtered)
    
    def test_merge_partial_results(self, manager, context, config):
        """Test merging partial results into formatted output."""
        import time
        
        # Add some partial results
        manager.preserve_partial_result(
            context, ProcessingStage.TEXT_ANALYSIS,
            {"title": "Test Document"}, 0.8, "nlp_extraction"
        )
        
        # Add a small delay to ensure processing time > 0
        time.sleep(0.01)
        
        manager.preserve_partial_result(
            context, ProcessingStage.AI_PROCESSING,
            {"purpose": "Testing purposes"}, 0.6, "semantic_extraction"
        )
        
        output = manager.merge_partial_results(context, config)
        
        assert isinstance(output, FormattedOutput)
        assert "title" in output.extracted_data
        assert "purpose" in output.extracted_data
        assert len(output.confidence) >= 2
        assert output.document_info.file_name == "test_document.pdf"
        assert output.metadata.processing_time >= 0
    
    def test_should_continue_processing_error_strategy(self, manager, context):
        """Test processing continuation with ERROR strategy."""
        context.config.fallback_strategy = FallbackStrategy.ERROR
        error = ProcessingError("Test error")
        
        should_continue = manager.should_continue_processing(
            context, ProcessingStage.TEXT_ANALYSIS, error
        )
        
        assert not should_continue
    
    def test_should_continue_processing_partial_strategy(self, manager, context):
        """Test processing continuation with PARTIAL strategy."""
        context.config.fallback_strategy = FallbackStrategy.PARTIAL
        error = ProcessingError("Test error")
        
        should_continue = manager.should_continue_processing(
            context, ProcessingStage.TEXT_ANALYSIS, error
        )
        
        assert should_continue  # Should continue because fallback methods are available
    
    def test_should_continue_processing_skip_strategy(self, manager, context):
        """Test processing continuation with SKIP strategy."""
        context.config.fallback_strategy = FallbackStrategy.SKIP
        error = ProcessingError("Test error")
        
        should_continue = manager.should_continue_processing(
            context, ProcessingStage.TEXT_ANALYSIS, error
        )
        
        assert should_continue
    
    def test_create_partial_error_response(self, manager, context):
        """Test creating error response with partial results."""
        # Add some partial results
        manager.preserve_partial_result(
            context, ProcessingStage.TEXT_ANALYSIS,
            {"title": "Partial Title"}, 0.5, "fallback_extraction"
        )
        
        error = ExtractionError("Final processing failed")
        error_response = manager.create_partial_error_response(
            context, error, ErrorType.PROCESSING, "4001", ["Try different approach"]
        )
        
        assert error_response.error_type == ErrorType.PROCESSING
        assert error_response.error_code == "4001"
        assert error_response.partial_results is not None
        assert "title" in error_response.partial_results.extracted_data
        assert error_response.details.diagnostic_info["partial_results_count"] == 1
    
    def test_fallback_method_execution(self, manager):
        """Test individual fallback method execution."""
        # Test simple text extraction
        input_data = {"text_content": "Sample text content"}
        result = manager._simple_text_extraction(input_data)
        assert result is not None
        assert "extracted_text" in result
        
        # Test basic OCR fallback
        input_data = {"visual_elements": [{"id": "img1", "type": "image"}]}
        result = manager._basic_ocr_fallback(input_data)
        assert result is not None
        assert "ocr_results" in result
        
        # Test statistical analysis
        input_data = {"text_content": "This is a sample text with multiple words and sentences."}
        result = manager._statistical_analysis_fallback(input_data)
        assert result is not None
        assert "word_count" in result
        assert "sentence_count" in result
    
    def test_extract_with_rules(self, manager, config):
        """Test rule-based field extraction."""
        text = "Title: Document Title\nPurpose: This is for testing\nSummary: Brief overview"
        
        # Test title extraction
        title_field = config.target_fields[0]  # title field
        title_value = manager._extract_with_rules(text, title_field)
        assert title_value is not None
        assert "Document Title" in title_value
        
        # Test purpose extraction
        purpose_field = config.target_fields[1]  # purpose field
        purpose_value = manager._extract_with_rules(text, purpose_field)
        assert purpose_value is not None
        assert "testing" in purpose_value
    
    def test_max_fallback_attempts(self, manager, context):
        """Test maximum fallback attempts limit."""
        error = ProcessingError("Persistent error")
        input_data = {"text_content": "sample text"}
        
        # Simulate multiple fallback attempts
        for i in range(5):  # Try more than max attempts (3)
            result = manager.apply_fallback(
                context, ProcessingStage.TEXT_ANALYSIS, error, input_data
            )
            if i < 3:  # First 3 attempts should work
                assert result is not None or i >= len(manager.fallback_methods[ProcessingStage.TEXT_ANALYSIS])
            else:  # After max attempts, should return None
                assert result is None
    
    def test_confidence_threshold_filtering(self, manager):
        """Test confidence threshold filtering with different thresholds."""
        partial_results = [
            PartialResult(
                stage=ProcessingStage.TEXT_ANALYSIS,
                data={"field1": "value1"},
                confidence=0.9,
                timestamp=datetime.now(),
                method_used="high_confidence_method"
            ),
            PartialResult(
                stage=ProcessingStage.VISUAL_ANALYSIS,
                data={"field2": "value2"},
                confidence=0.1,
                timestamp=datetime.now(),
                method_used="low_confidence_method"
            )
        ]
        
        # Test with high threshold
        high_threshold_results = manager.filter_by_confidence(partial_results, 0.8)
        assert len(high_threshold_results) == 1
        assert high_threshold_results[0].confidence == 0.9
        
        # Test with low threshold
        low_threshold_results = manager.filter_by_confidence(partial_results, 0.05)
        assert len(low_threshold_results) == 2
        
        # Test with medium threshold
        medium_threshold_results = manager.filter_by_confidence(partial_results, 0.5)
        assert len(medium_threshold_results) == 1


class TestProcessingContext:
    """Test cases for ProcessingContext."""
    
    def test_processing_context_creation(self):
        """Test creating a processing context."""
        config = ExtractionConfig(
            target_fields=[
                FieldDefinition(
                    name="test_field",
                    type=FieldType.STRING,
                    description="Test field"
                )
            ]
        )
        
        context = ProcessingContext(
            file_path="test.pdf",
            config=config,
            current_stage=ProcessingStage.PARSING
        )
        
        assert context.file_path == "test.pdf"
        assert context.config == config
        assert context.current_stage == ProcessingStage.PARSING
        assert len(context.partial_results) == 0
        assert len(context.fallback_attempts) == 0
        assert isinstance(context.processing_start_time, datetime)


class TestPartialResult:
    """Test cases for PartialResult."""
    
    def test_partial_result_creation(self):
        """Test creating a partial result."""
        data = {"extracted_field": "value"}
        timestamp = datetime.now()
        
        result = PartialResult(
            stage=ProcessingStage.AI_PROCESSING,
            data=data,
            confidence=0.75,
            timestamp=timestamp,
            method_used="test_method"
        )
        
        assert result.stage == ProcessingStage.AI_PROCESSING
        assert result.data == data
        assert result.confidence == 0.75
        assert result.timestamp == timestamp
        assert result.method_used == "test_method"
        assert result.error_encountered is None
        assert not result.fallback_applied
        assert result.fallback_method is None
    
    def test_partial_result_with_fallback(self):
        """Test creating a partial result with fallback information."""
        error = ProcessingError("Original method failed")
        
        result = PartialResult(
            stage=ProcessingStage.TEXT_ANALYSIS,
            data={"fallback_data": "value"},
            confidence=0.4,
            timestamp=datetime.now(),
            method_used="fallback_method",
            error_encountered=error,
            fallback_applied=True,
            fallback_method=FallbackMethod.RULE_BASED_EXTRACTION
        )
        
        assert result.error_encountered == error
        assert result.fallback_applied
        assert result.fallback_method == FallbackMethod.RULE_BASED_EXTRACTION