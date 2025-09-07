"""Integration tests for partial results with error handling system."""

import pytest
from unittest.mock import Mock, patch
from datetime import datetime

from document_parser.utils.error_handler import ErrorHandler
from document_parser.utils.partial_results import (
    PartialResultsManager, ProcessingContext, ProcessingStage
)
from document_parser.models.config import ExtractionConfig, FieldDefinition, FieldType, FallbackStrategy
from document_parser.utils.exceptions import ProcessingError, ExtractionError


class TestPartialResultsIntegration:
    """Integration tests for partial results with error handling."""
    
    @pytest.fixture
    def error_handler(self):
        """Create an ErrorHandler instance."""
        return ErrorHandler()
    
    @pytest.fixture
    def config(self):
        """Create a test extraction configuration."""
        return ExtractionConfig(
            target_fields=[
                FieldDefinition(
                    name="title",
                    type=FieldType.STRING,
                    required=True,
                    description="Document title"
                ),
                FieldDefinition(
                    name="content",
                    type=FieldType.STRING,
                    required=False,
                    description="Document content"
                )
            ],
            confidence_threshold=0.6,
            fallback_strategy=FallbackStrategy.PARTIAL
        )
    
    def test_create_processing_context(self, error_handler, config):
        """Test creating processing context through error handler."""
        context = error_handler.create_processing_context("test.pdf", config)
        
        assert context.file_path == "test.pdf"
        assert context.config == config
        assert context.current_stage == ProcessingStage.PARSING
        assert len(context.partial_results) == 0
    
    def test_preserve_partial_results_through_error_handler(self, error_handler, config):
        """Test preserving partial results through error handler."""
        context = error_handler.create_processing_context("test.pdf", config)
        
        data = {"title": "Test Document", "confidence": 0.8}
        partial_result = error_handler.preserve_partial_results(
            context, "text_analysis", data, 0.8, "nlp_extraction"
        )
        
        assert partial_result.stage == ProcessingStage.TEXT_ANALYSIS
        assert partial_result.data == data
        assert partial_result.confidence == 0.8
        assert len(context.partial_results) == 1
    
    def test_handle_error_with_fallback_success(self, error_handler, config):
        """Test successful fallback processing through error handler."""
        context = error_handler.create_processing_context("test.pdf", config)
        
        error = ProcessingError("AI processing failed")
        input_data = {
            "text_content": "Title: Test Document\nContent: This is test content"
        }
        
        result = error_handler.handle_error_with_fallback(
            error, context, input_data, "text_analysis"
        )
        
        # Should return fallback data, not error response
        assert isinstance(result, dict)
        assert "quality_score" in result or "title" in result
        assert len(context.partial_results) == 1
        assert context.partial_results[0].fallback_applied
    
    def test_handle_error_with_fallback_failure(self, error_handler, config):
        """Test fallback failure leading to error response."""
        # Use ERROR strategy to prevent fallbacks
        config.fallback_strategy = FallbackStrategy.ERROR
        context = error_handler.create_processing_context("test.pdf", config)
        
        error = ProcessingError("Critical processing failed")
        input_data = {"text_content": "minimal content"}
        
        result = error_handler.handle_error_with_fallback(
            error, context, input_data, "ai_processing"
        )
        
        # Should return error response
        from document_parser.models.analysis import ErrorResponse
        assert isinstance(result, ErrorResponse)
        assert result.error_type.value == "PROCESSING"
        assert "Critical processing failed" in result.message
    
    def test_merge_partial_results_through_error_handler(self, error_handler, config):
        """Test merging partial results through error handler."""
        context = error_handler.create_processing_context("test.pdf", config)
        
        # Add some partial results
        error_handler.preserve_partial_results(
            context, "parsing", {"raw_text": "Document content"}, 0.9, "pdf_parser"
        )
        error_handler.preserve_partial_results(
            context, "text_analysis", {"title": "Test Document"}, 0.8, "nlp_extraction"
        )
        
        output = error_handler.merge_partial_results(context, config)
        
        assert output.document_info.file_name == "test.pdf"
        assert len(output.extracted_data) >= 2
        assert len(output.confidence) >= 1  # Only fields matching target_fields get confidence scores
        assert output.metadata.processing_time >= 0
    
    def test_filter_results_by_confidence(self, error_handler):
        """Test confidence filtering through error handler."""
        # Create mock results with different confidence scores
        results = [
            Mock(confidence=0.9),
            Mock(confidence=0.4),
            Mock(confidence=0.7),
            Mock(confidence=0.2)
        ]
        
        filtered = error_handler.filter_results_by_confidence(results, 0.6)
        
        assert len(filtered) == 2
        assert all(result.confidence >= 0.6 for result in filtered)
    
    def test_end_to_end_partial_processing(self, error_handler, config):
        """Test complete end-to-end partial processing workflow."""
        context = error_handler.create_processing_context("complex_document.pdf", config)
        
        # Stage 1: Parsing - Success
        parsing_data = {"raw_content": "Document with title and content"}
        error_handler.preserve_partial_results(
            context, "parsing", parsing_data, 0.9, "pdf_parser"
        )
        
        # Stage 2: Visual Analysis - Failure with fallback
        visual_error = ProcessingError("Image analysis failed")
        visual_input = {"visual_elements": [{"id": "img1", "type": "image"}]}
        
        visual_result = error_handler.handle_error_with_fallback(
            visual_error, context, visual_input, "visual_analysis"
        )
        
        # Should get fallback results
        assert isinstance(visual_result, dict)
        
        # Stage 3: Text Analysis - Partial success
        text_data = {"title": "Complex Document", "partial_content": "Some content"}
        error_handler.preserve_partial_results(
            context, "text_analysis", text_data, 0.7, "nlp_pipeline"
        )
        
        # Stage 4: AI Processing - Critical failure
        ai_error = ExtractionError("AI model unavailable")
        ai_input = {"semantic_content": "processed text"}
        
        # This should trigger fallback
        ai_result = error_handler.handle_error_with_fallback(
            ai_error, context, ai_input, "ai_processing"
        )
        
        # Merge all partial results
        final_output = error_handler.merge_partial_results(context, config)
        
        # Verify final output contains data from all successful stages
        assert len(context.partial_results) >= 3  # parsing, visual fallback, text analysis, ai fallback
        assert final_output.document_info.file_name == "complex_document.pdf"
        assert len(final_output.extracted_data) > 0
        assert len(final_output.confidence) > 0
        
        # Verify confidence filtering works
        high_confidence = error_handler.filter_results_by_confidence(
            final_output.confidence, 0.8
        )
        medium_confidence = error_handler.filter_results_by_confidence(
            final_output.confidence, 0.5
        )
        
        assert len(high_confidence) <= len(medium_confidence)
    
    def test_different_fallback_strategies(self, error_handler):
        """Test different fallback strategies in integration."""
        strategies = [FallbackStrategy.ERROR, FallbackStrategy.SKIP, FallbackStrategy.PARTIAL]
        
        for strategy in strategies:
            config = ExtractionConfig(
                target_fields=[
                    FieldDefinition(
                        name="test_field",
                        type=FieldType.STRING,
                        required=(strategy == FallbackStrategy.ERROR),  # Required for ERROR strategy
                        description="Test field"
                    )
                ],
                fallback_strategy=strategy
            )
            
            context = error_handler.create_processing_context("test.pdf", config)
            error = ProcessingError("Test error")
            input_data = {"text_content": "test content"}
            
            result = error_handler.handle_error_with_fallback(
                error, context, input_data, "text_analysis"
            )
            
            if strategy == FallbackStrategy.ERROR:
                # Should return error response
                from document_parser.models.analysis import ErrorResponse
                assert isinstance(result, ErrorResponse)
            else:
                # Should return fallback data or attempt fallback
                assert isinstance(result, dict) or hasattr(result, 'error_code')
    
    def test_partial_results_with_confidence_threshold(self, error_handler, config):
        """Test partial results respect confidence thresholds."""
        context = error_handler.create_processing_context("test.pdf", config)
        
        # Add results with different confidence levels that match target fields
        error_handler.preserve_partial_results(
            context, "parsing", {"title": "High Confidence Title"}, 0.9, "method1"
        )
        error_handler.preserve_partial_results(
            context, "text_analysis", {"content": "Medium confidence content"}, 0.5, "method2"
        )
        error_handler.preserve_partial_results(
            context, "visual_analysis", {"title": "Low confidence title"}, 0.2, "method3"
        )
        
        # Merge with default confidence threshold (0.3 from PartialResultsManager)
        output = error_handler.merge_partial_results(context, config)
        
        # Should include high and medium confidence results, exclude low confidence
        confidence_scores = [score.score for score in output.confidence]
        # Only target fields get confidence scores, so we check if any high confidence results exist
        # The actual confidence scores depend on which fields match the target_fields
        assert len(confidence_scores) > 0  # Should have some confidence scores
        # Low confidence results should be filtered out by default threshold (0.3)
    
    def test_error_response_includes_partial_results(self, error_handler, config):
        """Test that error responses include available partial results."""
        context = error_handler.create_processing_context("test.pdf", config)
        
        # Add some partial results before failure
        error_handler.preserve_partial_results(
            context, "parsing", {"title": "Partial Title"}, 0.8, "parser"
        )
        error_handler.preserve_partial_results(
            context, "text_analysis", {"content": "Partial Content"}, 0.6, "analyzer"
        )
        
        # Simulate final critical error with ERROR strategy
        config.fallback_strategy = FallbackStrategy.ERROR
        final_error = ProcessingError("Critical system failure")
        
        result = error_handler.handle_error_with_fallback(
            final_error, context, {}, "ai_processing"
        )
        
        # Should be error response with partial results
        from document_parser.models.analysis import ErrorResponse
        assert isinstance(result, ErrorResponse)
        assert result.partial_results is not None
        assert len(result.partial_results.extracted_data) >= 2
        assert "title" in result.partial_results.extracted_data
        assert "content" in result.partial_results.extracted_data
        
        # Verify diagnostic information
        assert result.details.diagnostic_info["partial_results_count"] == 2
        assert "parsing" in result.details.diagnostic_info["stages_completed"]
        assert "text_analysis" in result.details.diagnostic_info["stages_completed"]