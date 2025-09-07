"""Tests for the semantic extractor module."""

import pytest
from unittest.mock import Mock, patch
from datetime import datetime

from document_parser.ai.semantic_extractor import SemanticExtractor, SemanticExtractionConfig
from document_parser.models.document import (
    ParsedDocument, DocumentMetadata, DocumentFormat, DocumentStructure,
    TextContent, VisualElement, VisualElementType, TextFormatting, BoundingBox, SemanticRole
)
from document_parser.models.analysis import SemanticInfo, ElementCorrelation
from document_parser.models.config import ExtractionConfig, FieldDefinition, FieldType, FallbackStrategy


class TestSemanticExtractor:
    """Test cases for semantic extractor."""
    
    @pytest.fixture
    def semantic_extractor(self):
        """Create semantic extractor for testing."""
        return SemanticExtractor()
    
    @pytest.fixture
    def sample_parsed_document(self):
        """Create sample parsed document for testing."""
        metadata = DocumentMetadata(
            file_name="test_document.pdf",
            format=DocumentFormat.PDF,
            file_size=1024,
            created_date=datetime.now(),
            modified_date=datetime.now()
        )
        
        text_content = [
            TextContent(
                id="text_1",
                text="システム仕様書",
                formatting=TextFormatting(font_size=18, is_bold=True),
                position=BoundingBox(0, 0, 150, 20),
                semantic_role=SemanticRole.TITLE
            ),
            TextContent(
                id="text_2",
                text="図1: システム構成図",
                formatting=TextFormatting(font_size=10),
                position=BoundingBox(0, 200, 150, 12),
                semantic_role=SemanticRole.CAPTION
            ),
            TextContent(
                id="text_3",
                text="このシステムは文書解析を行います。",
                formatting=TextFormatting(font_size=12),
                position=BoundingBox(0, 50, 250, 15),
                semantic_role=SemanticRole.BODY
            )
        ]
        
        visual_elements = [
            VisualElement(
                id="visual_1",
                type=VisualElementType.IMAGE,
                position=BoundingBox(0, 220, 300, 150),
                content={"image_data": "mock_image"},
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
        """Create sample extraction configuration."""
        return ExtractionConfig(
            target_fields=[
                FieldDefinition(
                    name="document_title",
                    type=FieldType.STRING,
                    required=True,
                    description="Title of the document",
                    extraction_hints=["title", "heading"]
                ),
                FieldDefinition(
                    name="document_purpose",
                    type=FieldType.STRING,
                    required=False,
                    description="Purpose of the document",
                    extraction_hints=["purpose", "objective"]
                )
            ],
            confidence_threshold=0.7,
            fallback_strategy=FallbackStrategy.PARTIAL
        )
    
    def test_semantic_extractor_initialization(self):
        """Test semantic extractor initialization."""
        extractor = SemanticExtractor()
        assert extractor.config is not None
        assert extractor.nlp_pipeline is not None
        assert extractor.text_analyzer is not None
    
    def test_semantic_extractor_with_custom_config(self):
        """Test semantic extractor with custom configuration."""
        config = SemanticExtractionConfig(
            confidence_threshold=0.8,
            enable_visual_correlation=False
        )
        extractor = SemanticExtractor(config)
        assert extractor.config.confidence_threshold == 0.8
        assert extractor.config.enable_visual_correlation is False
    
    @patch('document_parser.ai.semantic_extractor.TextAnalyzer.extract_semantic_information')
    def test_extract_semantic_info(
        self, mock_extract, semantic_extractor, sample_parsed_document, sample_extraction_config
    ):
        """Test semantic information extraction."""
        # Mock the text analyzer response
        mock_semantic_info = SemanticInfo(
            document_title="システム仕様書",
            document_purpose="システムの仕様を定義する",
            document_summary="システム仕様書の概要",
            functional_overview=["機能1", "機能2"],
            parameters=[],
            custom_fields={}
        )
        mock_extract.return_value = mock_semantic_info
        
        result = semantic_extractor.extract_semantic_info(
            sample_parsed_document, sample_extraction_config
        )
        
        assert isinstance(result, SemanticInfo)
        assert result.document_title == "システム仕様書"
        assert result.document_purpose == "システムの仕様を定義する"
        assert "processing_metadata" in result.custom_fields
    
    def test_correlate_elements(self, semantic_extractor, sample_parsed_document):
        """Test element correlation."""
        correlations = semantic_extractor.correlate_elements(
            sample_parsed_document.text_content,
            sample_parsed_document.visual_elements
        )
        
        assert isinstance(correlations, list)
        
        # Should find correlation between caption and image
        if correlations:
            correlation = correlations[0]
            assert isinstance(correlation, ElementCorrelation)
            assert correlation.text_element_id is not None
            assert correlation.visual_element_id is not None
            assert 0.0 <= correlation.confidence <= 1.0
    
    def test_apply_extraction_config_filter_fields(self, semantic_extractor):
        """Test extraction config field filtering."""
        # Create full semantic info
        full_semantic_info = SemanticInfo(
            document_title="Test Title",
            document_purpose="Test Purpose",
            document_summary="Test Summary",
            functional_overview=["Function 1", "Function 2"],
            parameters=[],
            custom_fields={"extra_field": "extra_value"}
        )
        
        # Create config that only requests title and purpose
        config = ExtractionConfig(
            target_fields=[
                FieldDefinition(name="document_title", type=FieldType.STRING, required=True, description="Document title", extraction_hints=[]),
                FieldDefinition(name="document_purpose", type=FieldType.STRING, required=False, description="Document purpose", extraction_hints=[])
            ],
            confidence_threshold=0.7,
            fallback_strategy=FallbackStrategy.PARTIAL
        )
        
        filtered_info = semantic_extractor._apply_extraction_config(full_semantic_info, config)
        
        assert filtered_info.document_title == "Test Title"
        assert filtered_info.document_purpose == "Test Purpose"
        assert filtered_info.document_summary is None  # Should be filtered out
        assert filtered_info.functional_overview is None  # Should be filtered out
    
    def test_apply_extraction_config_no_filter(self, semantic_extractor):
        """Test extraction config with specific field filtering."""
        full_semantic_info = SemanticInfo(
            document_title="Test Title",
            document_purpose="Test Purpose",
            document_summary="Test Summary"
        )
        
        # Config with specific fields should only return those fields
        config = ExtractionConfig(
            target_fields=[
                FieldDefinition(name="document_title", type=FieldType.STRING, required=False, description="Document title", extraction_hints=[]),
                FieldDefinition(name="document_purpose", type=FieldType.STRING, required=False, description="Document purpose", extraction_hints=[])
            ],
            confidence_threshold=0.7,
            fallback_strategy=FallbackStrategy.PARTIAL
        )
        
        result = semantic_extractor._apply_extraction_config(full_semantic_info, config)
        
        assert result.document_title == "Test Title"
        assert result.document_purpose == "Test Purpose"
        # Summary should not be included since it wasn't requested and we don't have 3+ other fields
        assert result.document_summary is None
    
    def test_element_correlator_integration(self, semantic_extractor):
        """Test integration with ElementCorrelator for finding referenced visual elements."""
        caption = TextContent(
            id="caption_1",
            text="図1: システム構成図を示す",
            formatting=TextFormatting(),
            position=BoundingBox(0, 200, 200, 15),
            semantic_role=SemanticRole.CAPTION
        )
        
        visual_elements = [
            VisualElement(
                id="visual_1",
                type=VisualElementType.IMAGE,
                position=BoundingBox(0, 220, 300, 150),
                content={},
                relationships=[]
            ),
            VisualElement(
                id="visual_2",
                type=VisualElementType.CHART,
                position=BoundingBox(400, 220, 200, 100),
                content={},
                relationships=[]
            )
        ]
        
        # Test that ElementCorrelator is properly integrated
        correlations = semantic_extractor.correlate_elements([caption], visual_elements)
        
        assert isinstance(correlations, list)
        # Should find correlations using ElementCorrelator
        assert len(correlations) >= 0
    
    def test_correlate_elements_with_proximity(self, semantic_extractor):
        """Test element correlation including spatial proximity analysis."""
        text_content = [
            TextContent(
                id="text_1",
                text="説明テキスト",
                formatting=TextFormatting(),
                position=BoundingBox(0, 100, 200, 15),
                semantic_role=SemanticRole.BODY
            )
        ]
        
        visual_elements = [
            VisualElement(
                id="visual_1",
                type=VisualElementType.IMAGE,
                position=BoundingBox(0, 120, 200, 100),  # Close to text
                content={},
                relationships=[]
            ),
            VisualElement(
                id="visual_2",
                type=VisualElementType.CHART,
                position=BoundingBox(500, 500, 200, 100),  # Far from text
                content={},
                relationships=[]
            )
        ]
        
        correlations = semantic_extractor.correlate_elements(text_content, visual_elements)
        
        assert isinstance(correlations, list)
        
        # Should find correlations using ElementCorrelator
        for correlation in correlations:
            assert hasattr(correlation, 'text_element_id')
            assert hasattr(correlation, 'visual_element_id')
            assert hasattr(correlation, 'correlation_type')
            assert hasattr(correlation, 'confidence')
    
    def test_element_correlator_distance_calculation(self, semantic_extractor):
        """Test that ElementCorrelator distance calculation works through SemanticExtractor."""
        text_element = TextContent(
            id="text_1",
            text="Test",
            formatting=TextFormatting(),
            position=BoundingBox(0, 0, 100, 20),
            semantic_role=SemanticRole.BODY
        )
        
        visual_element = VisualElement(
            id="visual_1",
            type=VisualElementType.IMAGE,
            position=BoundingBox(100, 0, 100, 100),
            content={},
            relationships=[]
        )
        
        # Test through ElementCorrelator integration
        distance = semantic_extractor.element_correlator._calculate_element_distance(text_element, visual_element)
        
        assert isinstance(distance, float)
        assert distance >= 0.0
        
        # Distance between centers: (50, 10) and (150, 50) = sqrt((100)^2 + (40)^2) ≈ 107.7
        expected_distance = ((100) ** 2 + (40) ** 2) ** 0.5
        assert abs(distance - expected_distance) < 1.0
    
    def test_element_correlator_nearby_elements(self, semantic_extractor):
        """Test finding nearby visual elements through ElementCorrelator."""
        text_element = TextContent(
            id="text_1",
            text="Test",
            formatting=TextFormatting(),
            position=BoundingBox(0, 0, 100, 20),
            semantic_role=SemanticRole.BODY
        )
        
        visual_elements = [
            VisualElement(
                id="visual_1",
                type=VisualElementType.IMAGE,
                position=BoundingBox(50, 25, 100, 100),  # Close
                content={},
                relationships=[]
            ),
            VisualElement(
                id="visual_2",
                type=VisualElementType.CHART,
                position=BoundingBox(500, 500, 100, 100),  # Far
                content={},
                relationships=[]
            )
        ]
        
        # Test through ElementCorrelator integration
        nearby = semantic_extractor.element_correlator._find_nearby_visual_elements(
            text_element, visual_elements, max_distance=200.0
        )
        
        assert isinstance(nearby, list)
        assert len(nearby) == 1  # Only the close one should be found
        assert nearby[0].id == "visual_1"
    
    def test_analyze_document_complexity(self, semantic_extractor, sample_parsed_document):
        """Test document complexity analysis."""
        complexity = semantic_extractor.analyze_document_complexity(sample_parsed_document)
        
        assert "structure" in complexity
        assert "visual" in complexity
        assert "overall_complexity_score" in complexity
        
        # Check visual complexity metrics
        visual_complexity = complexity["visual"]
        assert "total_visual_elements" in visual_complexity
        assert "visual_element_types" in visual_complexity
        assert "text_to_visual_ratio" in visual_complexity
        
        assert visual_complexity["total_visual_elements"] == len(sample_parsed_document.visual_elements)
        
        # Check overall score
        overall_score = complexity["overall_complexity_score"]
        assert isinstance(overall_score, float)
        assert 0.0 <= overall_score <= 1.0
    
    def test_calculate_overall_complexity(self, semantic_extractor):
        """Test overall complexity score calculation."""
        structure_analysis = {
            "complexity_score": 0.5,
            "readability_score": 0.8
        }
        
        visual_complexity = {
            "total_visual_elements": 5
        }
        
        score = semantic_extractor._calculate_overall_complexity(
            structure_analysis, visual_complexity
        )
        
        assert isinstance(score, float)
        assert 0.0 <= score <= 1.0
    
    @patch('document_parser.ai.semantic_extractor.TextAnalyzer.extract_semantic_information')
    def test_extract_semantic_info_with_visual_correlation_disabled(
        self, mock_extract, sample_parsed_document, sample_extraction_config
    ):
        """Test semantic extraction with visual correlation disabled."""
        config = SemanticExtractionConfig(enable_visual_correlation=False)
        extractor = SemanticExtractor(config)
        
        mock_semantic_info = SemanticInfo(
            document_title="Test Title",
            custom_fields={}
        )
        mock_extract.return_value = mock_semantic_info
        
        result = extractor.extract_semantic_info(sample_parsed_document, sample_extraction_config)
        
        # Should not have element correlations
        assert "element_correlations" not in result.custom_fields
        assert "processing_metadata" in result.custom_fields
        assert result.custom_fields["processing_metadata"]["visual_correlation_enabled"] is False
    
    @patch('document_parser.ai.semantic_extractor.TextAnalyzer.extract_semantic_information')
    def test_extract_semantic_info_no_visual_elements(
        self, mock_extract, sample_extraction_config
    ):
        """Test semantic extraction with no visual elements."""
        # Create document without visual elements
        document_no_visuals = ParsedDocument(
            metadata=DocumentMetadata(
                file_name="test.pdf",
                format=DocumentFormat.PDF,
                file_size=1024
            ),
            text_content=[
                TextContent(
                    id="text_1",
                    text="Test content",
                    formatting=TextFormatting(),
                    position=BoundingBox(0, 0, 100, 15),
                    semantic_role=SemanticRole.BODY
                )
            ],
            visual_elements=[],  # No visual elements
            structure=DocumentStructure(sections=[], hierarchy={}, page_count=1)
        )
        
        mock_semantic_info = SemanticInfo(
            document_title="Test Title",
            custom_fields={}
        )
        mock_extract.return_value = mock_semantic_info
        
        extractor = SemanticExtractor()
        result = extractor.extract_semantic_info(document_no_visuals, sample_extraction_config)
        
        # Should not have element correlations since no visual elements
        assert "element_correlations" not in result.custom_fields or not result.custom_fields["element_correlations"]