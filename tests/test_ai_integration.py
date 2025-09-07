"""Integration tests for AI processing modules."""

import pytest
from datetime import datetime

from document_parser.ai.nlp_pipeline import NLPPipeline
from document_parser.ai.text_analyzer import TextAnalyzer
from document_parser.ai.semantic_extractor import SemanticExtractor
from document_parser.models.document import (
    ParsedDocument, DocumentMetadata, DocumentFormat, DocumentStructure,
    TextContent, TextFormatting, BoundingBox, SemanticRole
)
from document_parser.models.config import ExtractionConfig, FieldDefinition, FieldType, FallbackStrategy


class TestAIIntegration:
    """Integration tests for AI processing components."""
    
    @pytest.fixture
    def sample_document(self):
        """Create a sample document for testing."""
        metadata = DocumentMetadata(
            file_name="test_spec.pdf",
            format=DocumentFormat.PDF,
            file_size=2048
        )
        
        text_content = [
            TextContent(
                id="text_1",
                text="API Design Specification",
                formatting=TextFormatting(font_size=18, is_bold=True),
                position=BoundingBox(0, 0, 200, 25),
                semantic_role=SemanticRole.BODY
            ),
            TextContent(
                id="text_2",
                text="Purpose: This document defines the API design specifications for the system.",
                formatting=TextFormatting(font_size=12),
                position=BoundingBox(0, 30, 400, 15),
                semantic_role=SemanticRole.BODY
            ),
            TextContent(
                id="text_3",
                text="Functions:\n- User authentication\n- Data retrieval\n- File upload",
                formatting=TextFormatting(font_size=12),
                position=BoundingBox(0, 50, 300, 60),
                semantic_role=SemanticRole.BODY
            )
        ]
        
        structure = DocumentStructure(
            sections=[],
            hierarchy={},
            page_count=1
        )
        
        return ParsedDocument(
            metadata=metadata,
            text_content=text_content,
            visual_elements=[],
            structure=structure
        )
    
    @pytest.fixture
    def extraction_config(self):
        """Create extraction configuration."""
        return ExtractionConfig(
            target_fields=[
                FieldDefinition(
                    name="document_title",
                    type=FieldType.STRING,
                    required=True,
                    description="Document title",
                    extraction_hints=["title", "specification"]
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
                    description="List of functions",
                    extraction_hints=["functions", "features"]
                )
            ],
            confidence_threshold=0.6,
            fallback_strategy=FallbackStrategy.PARTIAL
        )
    
    def test_nlp_pipeline_basic_functionality(self, sample_document):
        """Test basic NLP pipeline functionality."""
        pipeline = NLPPipeline()
        
        # Process the text content
        results = pipeline.process_document_text(sample_document.text_content)
        
        # Verify results structure
        assert "structured_content" in results
        assert "keywords" in results
        assert "semantic_classification" in results
        assert "processing_stats" in results
        
        # Check that text elements are classified
        structured = results["structured_content"]
        total_classified = sum(len(elements) for elements in structured.values())
        assert total_classified > 0  # Should classify some elements
        assert len(structured["titles"]) > 0  # Should find at least one title
        
        # Check keywords are extracted (may be empty with blank model)
        assert "keywords" in results
        assert isinstance(results["keywords"], list)
        
        # Check processing stats
        stats = results["processing_stats"]
        assert stats["total_elements"] == len(sample_document.text_content)
    
    def test_text_analyzer_semantic_extraction(self, sample_document):
        """Test text analyzer semantic information extraction."""
        analyzer = TextAnalyzer()
        
        # Extract semantic information
        semantic_info = analyzer.extract_semantic_information(sample_document.text_content)
        
        # Verify extracted information
        assert semantic_info.document_title is not None
        assert "API Design Specification" in semantic_info.document_title
        
        assert semantic_info.document_purpose is not None
        assert "API design specifications" in semantic_info.document_purpose
        
        assert semantic_info.functional_overview is not None
        assert len(semantic_info.functional_overview) > 0
        
        # Check that functions are extracted
        overview_text = " ".join(semantic_info.functional_overview)
        assert any(func in overview_text for func in ["authentication", "retrieval", "upload"])
    
    def test_semantic_extractor_end_to_end(self, sample_document, extraction_config):
        """Test complete semantic extraction process."""
        extractor = SemanticExtractor()
        
        # Extract semantic information
        result = extractor.extract_semantic_info(sample_document, extraction_config)
        
        # Verify the result structure
        assert result.document_title is not None
        assert result.document_purpose is not None
        assert result.functional_overview is not None
        
        # Check that processing metadata is included
        assert "processing_metadata" in result.custom_fields
        metadata = result.custom_fields["processing_metadata"]
        assert "nlp_enabled" in metadata
        assert "confidence_threshold" in metadata
    
    def test_parameter_extraction(self):
        """Test parameter extraction from structured text."""
        analyzer = TextAnalyzer()
        
        # Create text content with parameter information
        param_content = [
            TextContent(
                id="param_1",
                text="Parameters:\napi_key | string | API authentication key\ntimeout | number | Request timeout in seconds",
                formatting=TextFormatting(font_size=12),
                position=BoundingBox(0, 0, 400, 40),
                semantic_role=SemanticRole.BODY
            )
        ]
        
        # Extract parameters
        parameters = analyzer.extract_parameters(param_content)
        
        # Verify parameters are extracted
        assert len(parameters) >= 2
        
        param_names = [p.name for p in parameters]
        assert "api_key" in param_names
        assert "timeout" in param_names
        
        # Check parameter details
        api_key_param = next(p for p in parameters if p.name == "api_key")
        assert api_key_param.type == "string"
        assert "authentication" in api_key_param.description.lower()
    
    def test_document_complexity_analysis(self, sample_document):
        """Test document complexity analysis."""
        extractor = SemanticExtractor()
        
        # Analyze document complexity
        complexity = extractor.analyze_document_complexity(sample_document)
        
        # Verify complexity analysis structure
        assert "structure" in complexity
        assert "visual" in complexity
        assert "overall_complexity_score" in complexity
        
        # Check structure analysis
        structure_analysis = complexity["structure"]
        assert "total_elements" in structure_analysis
        assert "complexity_score" in structure_analysis
        assert "readability_score" in structure_analysis
        
        # Check visual analysis
        visual_analysis = complexity["visual"]
        assert "total_visual_elements" in visual_analysis
        assert "text_to_visual_ratio" in visual_analysis
        
        # Check overall score is valid
        overall_score = complexity["overall_complexity_score"]
        assert 0.0 <= overall_score <= 1.0
    
    def test_multilingual_content_handling(self):
        """Test handling of mixed language content."""
        pipeline = NLPPipeline()
        
        # Create mixed language content
        mixed_content = [
            TextContent(
                id="mixed_1",
                text="システム仕様書 - System Specification",
                formatting=TextFormatting(font_size=16, is_bold=True),
                position=BoundingBox(0, 0, 300, 20),
                semantic_role=SemanticRole.BODY
            ),
            TextContent(
                id="mixed_2",
                text="This document describes the システム architecture and API design.",
                formatting=TextFormatting(font_size=12),
                position=BoundingBox(0, 25, 400, 15),
                semantic_role=SemanticRole.BODY
            )
        ]
        
        # Process mixed content
        results = pipeline.process_document_text(mixed_content)
        
        # Should handle mixed content gracefully
        assert "structured_content" in results
        assert "keywords" in results
        
        # Should classify the title correctly
        structured = results["structured_content"]
        assert len(structured["titles"]) > 0
    
    def test_error_handling_empty_content(self):
        """Test error handling with empty content."""
        analyzer = TextAnalyzer()
        
        # Test with empty content
        empty_content = []
        semantic_info = analyzer.extract_semantic_information(empty_content)
        
        # Should handle gracefully
        assert semantic_info.document_title is None
        assert semantic_info.document_purpose is None
        assert semantic_info.functional_overview is not None
        assert len(semantic_info.functional_overview) == 0
    
    def test_confidence_scoring(self, sample_document, extraction_config):
        """Test confidence scoring in extraction results."""
        extractor = SemanticExtractor()
        
        # Extract with confidence scoring
        result = extractor.extract_semantic_info(sample_document, extraction_config)
        
        # Check that processing metadata includes confidence information
        assert "processing_metadata" in result.custom_fields
        metadata = result.custom_fields["processing_metadata"]
        assert "confidence_threshold" in metadata
        assert metadata["confidence_threshold"] == extraction_config.confidence_threshold