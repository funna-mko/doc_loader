"""Tests for the AI processing engine."""

import pytest
from unittest.mock import Mock, patch
from dataclasses import dataclass
from typing import List

from document_parser.ai.processing_engine import AIProcessingEngine, AIProcessingConfig
from document_parser.ai.interfaces import IAIProcessor
from document_parser.models.document import (
    ParsedDocument, DocumentMetadata, TextContent, VisualElement, DocumentStructure,
    BoundingBox, TextFormatting, SemanticRole, VisualElementType
)
from document_parser.models.analysis import SemanticInfo, ElementCorrelation
from document_parser.models.config import ExtractionConfig, FieldDefinition


class TestAIProcessingEngine:
    """Test cases for the AI processing engine."""
    
    @pytest.fixture
    def sample_parsed_document(self):
        """Create a sample parsed document for testing."""
        metadata = DocumentMetadata(
            file_name="test_document.docx",
            format="word",
            file_size=1024,
            created_date="2024-01-01T00:00:00Z",
            modified_date="2024-01-01T00:00:00Z"
        )
        
        text_content = [
            TextContent(
                id="text_1",
                text="Document Title: Test Specification",
                formatting=TextFormatting(font_size=18, is_bold=True),
                position=BoundingBox(x=0, y=0, width=400, height=30),
                semantic_role=SemanticRole.TITLE
            ),
            TextContent(
                id="text_2", 
                text="This document describes the test functionality and parameters.",
                formatting=TextFormatting(font_size=12, is_bold=False),
                position=BoundingBox(x=0, y=50, width=400, height=20),
                semantic_role=SemanticRole.BODY
            ),
            TextContent(
                id="text_3",
                text="See Figure 1 for the system overview.",
                formatting=TextFormatting(font_size=12, is_bold=False),
                position=BoundingBox(x=0, y=100, width=400, height=20),
                semantic_role=SemanticRole.BODY
            )
        ]
        
        visual_elements = [
            VisualElement(
                id="visual_1",
                type=VisualElementType.IMAGE,
                position=BoundingBox(x=0, y=150, width=300, height=200),
                content={"description": "System overview diagram"},
                relationships=[]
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
            visual_elements=visual_elements,
            structure=structure
        )
    
    @pytest.fixture
    def sample_extraction_config(self):
        """Create a sample extraction configuration."""
        return ExtractionConfig(
            target_fields=[
                FieldDefinition(
                    name="document_title",
                    type="string",
                    required=True,
                    description="The title of the document",
                    extraction_hints=["title", "タイトル"]
                ),
                FieldDefinition(
                    name="document_purpose",
                    type="string", 
                    required=False,
                    description="The purpose of the document",
                    extraction_hints=["purpose", "目的"]
                )
            ],
            confidence_threshold=0.7,
            fallback_strategy="partial"
        )
    
    def test_ai_processing_engine_initialization(self):
        """Test AI processing engine initialization."""
        # Test default initialization
        engine = AIProcessingEngine()
        assert engine.config is not None
        assert engine.nlp_pipeline is not None
        assert engine.semantic_extractor is not None
        assert engine.element_correlator is not None
        
        # Test custom configuration
        custom_config = AIProcessingConfig(
            enable_element_correlation=False,
            enable_advanced_nlp=False,
            confidence_threshold=0.8
        )
        engine_custom = AIProcessingEngine(custom_config)
        assert engine_custom.config.enable_element_correlation is False
        assert engine_custom.config.enable_advanced_nlp is False
        assert engine_custom.config.confidence_threshold == 0.8
    
    def test_extract_semantic_info_basic(self, sample_parsed_document, sample_extraction_config):
        """Test basic semantic information extraction."""
        engine = AIProcessingEngine()
        
        # Mock the semantic extractor to return predictable results
        mock_semantic_info = SemanticInfo(
            document_title="Test Specification",
            document_purpose="Test functionality description"
        )
        
        with patch.object(engine.semantic_extractor, 'extract_semantic_info', return_value=mock_semantic_info):
            result = engine.extract_semantic_info(sample_parsed_document, sample_extraction_config)
            
            assert result is not None
            assert result.document_title == "Test Specification"
            assert result.document_purpose == "Test functionality description"
            assert "ai_processing_metadata" in result.custom_fields
            assert "processing_time_seconds" in result.custom_fields["ai_processing_metadata"]
    
    def test_extract_semantic_info_with_nlp(self, sample_parsed_document, sample_extraction_config):
        """Test semantic extraction with NLP enabled."""
        config = AIProcessingConfig(enable_advanced_nlp=True)
        engine = AIProcessingEngine(config)
        
        # Mock NLP results
        mock_nlp_results = {
            "structured_content": {
                "titles": [sample_parsed_document.text_content[0]]
            },
            "semantic_classification": {
                "document_type": "specification",
                "main_topics": ["test", "functionality"],
                "technical_terms": ["API", "parameter"]
            },
            "keywords": [{"text": "test", "confidence": 0.8}],
            "processing_stats": {"total_elements": 3}
        }
        
        mock_semantic_info = SemanticInfo(document_title="Test Specification")
        
        with patch.object(engine.nlp_pipeline, 'process_document_text', return_value=mock_nlp_results), \
             patch.object(engine.semantic_extractor, 'extract_semantic_info', return_value=mock_semantic_info):
            
            result = engine.extract_semantic_info(sample_parsed_document, sample_extraction_config)
            
            assert result is not None
            assert "nlp_insights" in result.custom_fields
            assert result.custom_fields["nlp_insights"]["document_type"] == "specification"
            assert "test" in result.custom_fields["nlp_insights"]["main_topics"]
    
    def test_extract_semantic_info_with_element_correlation(self, sample_parsed_document, sample_extraction_config):
        """Test semantic extraction with element correlation."""
        config = AIProcessingConfig(enable_element_correlation=True)
        engine = AIProcessingEngine(config)
        
        # Mock correlation results
        mock_correlations = [
            ElementCorrelation(
                text_element_id="text_3",
                visual_element_id="visual_1",
                correlation_type="explicit_reference",
                confidence=0.9,
                description="Figure 1 reference"
            )
        ]
        
        mock_semantic_info = SemanticInfo(document_title="Test Specification")
        
        with patch.object(engine.element_correlator, 'correlate_elements', return_value=mock_correlations), \
             patch.object(engine.semantic_extractor, 'extract_semantic_info', return_value=mock_semantic_info):
            
            result = engine.extract_semantic_info(sample_parsed_document, sample_extraction_config)
            
            assert result is not None
            assert "element_correlations" in result.custom_fields
            assert len(result.custom_fields["element_correlations"]) == 1
            assert result.custom_fields["element_correlations"][0].confidence == 0.9
    
    def test_correlate_elements(self, sample_parsed_document):
        """Test element correlation functionality."""
        engine = AIProcessingEngine()
        
        # Mock correlation results
        mock_correlations = [
            ElementCorrelation(
                text_element_id="text_3",
                visual_element_id="visual_1", 
                correlation_type="explicit_reference",
                confidence=0.9,
                description="Figure 1 reference"
            ),
            ElementCorrelation(
                text_element_id="text_2",
                visual_element_id="visual_1",
                correlation_type="spatial_proximity", 
                confidence=0.4,  # Below default threshold
                description="Spatial proximity"
            )
        ]
        
        with patch.object(engine.element_correlator, 'correlate_elements', return_value=mock_correlations):
            result = engine.correlate_elements(
                sample_parsed_document.text_content,
                sample_parsed_document.visual_elements
            )
            
            # Should filter out low confidence correlations
            assert len(result) == 1
            assert result[0].confidence == 0.9
            assert result[0].correlation_type == "explicit_reference"
    
    def test_analyze_document_comprehensively(self, sample_parsed_document, sample_extraction_config):
        """Test comprehensive document analysis."""
        config = AIProcessingConfig(enable_advanced_nlp=True, enable_element_correlation=True)
        engine = AIProcessingEngine(config)
        
        # Mock all components
        mock_semantic_info = SemanticInfo(document_title="Test Specification")
        mock_complexity = {"overall_complexity_score": 0.6}
        mock_nlp_results = {"semantic_classification": {"document_type": "specification"}}
        mock_correlations = [
            ElementCorrelation(
                text_element_id="text_3",
                visual_element_id="visual_1",
                correlation_type="explicit_reference",
                confidence=0.9,
                description="Figure 1 reference"
            )
        ]
        mock_correlation_patterns = {"total_correlations": 1}
        
        with patch.object(engine, 'extract_semantic_info', return_value=mock_semantic_info), \
             patch.object(engine.semantic_extractor, 'analyze_document_complexity', return_value=mock_complexity), \
             patch.object(engine.nlp_pipeline, 'process_document_text', return_value=mock_nlp_results), \
             patch.object(engine, 'correlate_elements', return_value=mock_correlations), \
             patch.object(engine.element_correlator, 'analyze_correlation_patterns', return_value=mock_correlation_patterns):
            
            result = engine.analyze_document_comprehensively(sample_parsed_document, sample_extraction_config)
            
            assert "semantic_info" in result
            assert "complexity_analysis" in result
            assert "nlp_analysis" in result
            assert "element_correlations" in result
            assert "correlation_patterns" in result
            assert "processing_summary" in result
            assert result["processing_summary"]["success"] is True
    
    def test_error_handling(self, sample_parsed_document, sample_extraction_config):
        """Test error handling in AI processing."""
        engine = AIProcessingEngine()
        
        # Mock semantic extractor to raise an exception
        with patch.object(engine.semantic_extractor, 'extract_semantic_info', side_effect=Exception("Test error")):
            with pytest.raises(Exception, match="Test error"):
                engine.extract_semantic_info(sample_parsed_document, sample_extraction_config)
    
    def test_get_processing_capabilities(self):
        """Test getting processing capabilities information."""
        config = AIProcessingConfig(
            enable_advanced_nlp=True,
            enable_element_correlation=True,
            confidence_threshold=0.8
        )
        engine = AIProcessingEngine(config)
        
        capabilities = engine.get_processing_capabilities()
        
        assert "engine_version" in capabilities
        assert "components" in capabilities
        assert "configuration" in capabilities
        assert "supported_languages" in capabilities
        assert "supported_document_types" in capabilities
        
        # Check component information
        assert capabilities["components"]["nlp_pipeline"]["enabled"] is True
        assert capabilities["components"]["semantic_extractor"]["enabled"] is True
        assert capabilities["components"]["element_correlator"]["enabled"] is True
        
        # Check configuration
        assert capabilities["configuration"]["confidence_threshold"] == 0.8
        assert capabilities["configuration"]["enable_advanced_nlp"] is True
        assert capabilities["configuration"]["enable_element_correlation"] is True
    
    def test_interface_compliance(self):
        """Test that AIProcessingEngine implements IAIProcessor interface."""
        engine = AIProcessingEngine()
        
        # Check that engine implements the required methods
        assert hasattr(engine, 'extract_semantic_info')
        assert hasattr(engine, 'correlate_elements')
        assert callable(getattr(engine, 'extract_semantic_info'))
        assert callable(getattr(engine, 'correlate_elements'))
    
    def test_confidence_threshold_filtering(self, sample_parsed_document):
        """Test that correlations are filtered by confidence threshold."""
        config = AIProcessingConfig(confidence_threshold=0.8)
        engine = AIProcessingEngine(config)
        
        mock_correlations = [
            ElementCorrelation(
                text_element_id="text_1",
                visual_element_id="visual_1",
                correlation_type="high_confidence",
                confidence=0.9,
                description="High confidence correlation"
            ),
            ElementCorrelation(
                text_element_id="text_2", 
                visual_element_id="visual_1",
                correlation_type="low_confidence",
                confidence=0.6,
                description="Low confidence correlation"
            )
        ]
        
        with patch.object(engine.element_correlator, 'correlate_elements', return_value=mock_correlations):
            result = engine.correlate_elements(
                sample_parsed_document.text_content,
                sample_parsed_document.visual_elements
            )
            
            # Only high confidence correlation should remain
            assert len(result) == 1
            assert result[0].confidence == 0.9
            assert result[0].correlation_type == "high_confidence"


if __name__ == "__main__":
    pytest.main([__file__])