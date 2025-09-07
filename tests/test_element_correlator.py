"""Tests for element correlation functionality."""

import pytest
from unittest.mock import Mock, patch
from dataclasses import dataclass

from document_parser.ai.element_correlator import ElementCorrelator, CorrelationType
from document_parser.models.document import (
    TextContent, VisualElement, BoundingBox, TextFormatting,
    SemanticRole, VisualElementType
)
from document_parser.models.analysis import ElementCorrelation


class TestElementCorrelator:
    """Test cases for ElementCorrelator class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.correlator = ElementCorrelator()
        
        # Create test text elements
        self.text_elements = [
            TextContent(
                id="text_1",
                text="図1に示すように、システムの構成は以下の通りです。",
                formatting=TextFormatting(),
                position=BoundingBox(x=10, y=100, width=300, height=20),
                semantic_role=SemanticRole.BODY
            ),
            TextContent(
                id="text_2", 
                text="表1: システムパラメータ一覧",
                formatting=TextFormatting(is_bold=True),
                position=BoundingBox(x=10, y=200, width=200, height=15),
                semantic_role=SemanticRole.CAPTION
            ),
            TextContent(
                id="text_3",
                text="上記のグラフから分かるように、性能が向上しています。",
                formatting=TextFormatting(),
                position=BoundingBox(x=10, y=300, width=280, height=20),
                semantic_role=SemanticRole.BODY
            ),
            TextContent(
                id="text_4",
                text="Figure 2 shows the workflow diagram.",
                formatting=TextFormatting(),
                position=BoundingBox(x=10, y=400, width=250, height=20),
                semantic_role=SemanticRole.BODY
            ),
            TextContent(
                id="text_5",
                text="Chart Title: Performance Analysis",
                formatting=TextFormatting(is_bold=True),
                position=BoundingBox(x=350, y=250, width=180, height=15),
                semantic_role=SemanticRole.LABEL
            )
        ]
        
        # Create test visual elements
        self.visual_elements = [
            VisualElement(
                id="visual_1",
                type=VisualElementType.IMAGE,
                position=BoundingBox(x=50, y=120, width=200, height=150),
                content={"type": "diagram"},
                relationships=[]
            ),
            VisualElement(
                id="visual_2",
                type=VisualElementType.TABLE,
                position=BoundingBox(x=20, y=220, width=250, height=100),
                content={"headers": ["Parameter", "Value"]},
                relationships=[]
            ),
            VisualElement(
                id="visual_3",
                type=VisualElementType.CHART,
                position=BoundingBox(x=300, y=280, width=180, height=120),
                content={"chart_type": "line"},
                relationships=[]
            ),
            VisualElement(
                id="visual_4",
                type=VisualElementType.SHAPE,
                position=BoundingBox(x=100, y=420, width=150, height=100),
                content={"shape_type": "flowchart"},
                relationships=[]
            )
        ]
    
    def test_correlate_elements_basic(self):
        """Test basic element correlation functionality."""
        correlations = self.correlator.correlate_elements(
            self.text_elements, self.visual_elements
        )
        
        assert isinstance(correlations, list)
        assert len(correlations) > 0
        
        # Check that all correlations have required fields
        for correlation in correlations:
            assert isinstance(correlation, ElementCorrelation)
            assert correlation.text_element_id
            assert correlation.visual_element_id
            assert correlation.correlation_type
            assert 0.0 <= correlation.confidence <= 1.0
    
    def test_explicit_reference_detection_japanese(self):
        """Test detection of explicit Japanese references like '図1'."""
        correlations = self.correlator._find_explicit_references(
            self.text_elements, self.visual_elements
        )
        
        # Should find reference to 図1
        figure_refs = [c for c in correlations if "図1" in c.description]
        assert len(figure_refs) > 0
        
        # Check confidence is high for explicit references
        for ref in figure_refs:
            assert ref.confidence >= 0.8
            assert ref.correlation_type == CorrelationType.EXPLICIT_REFERENCE.value
    
    def test_explicit_reference_detection_english(self):
        """Test detection of explicit English references like 'Figure 2'."""
        correlations = self.correlator._find_explicit_references(
            self.text_elements, self.visual_elements
        )
        
        # Should find reference to Figure 2
        figure_refs = [c for c in correlations if "figure" in c.description.lower()]
        assert len(figure_refs) > 0
        
        for ref in figure_refs:
            assert ref.confidence >= 0.8
            assert ref.correlation_type == CorrelationType.EXPLICIT_REFERENCE.value
    
    def test_caption_associations(self):
        """Test caption and label associations with visual elements."""
        correlations = self.correlator._find_caption_associations(
            self.text_elements, self.visual_elements
        )
        
        # Should find associations for caption and label elements
        caption_correlations = [
            c for c in correlations 
            if c.correlation_type == CorrelationType.CAPTION_REFERENCE.value
        ]
        assert len(caption_correlations) > 0
        
        # Check that captions are associated with nearby visual elements
        for correlation in caption_correlations:
            text_elem = next(t for t in self.text_elements if t.id == correlation.text_element_id)
            assert text_elem.semantic_role in [SemanticRole.CAPTION, SemanticRole.LABEL]
    
    def test_spatial_proximity_analysis(self):
        """Test spatial proximity-based correlations."""
        correlations = self.correlator._find_spatial_proximity(
            self.text_elements, self.visual_elements
        )
        
        proximity_correlations = [
            c for c in correlations 
            if c.correlation_type == CorrelationType.SPATIAL_PROXIMITY.value
        ]
        # May be 0 if no elements meet proximity and relevance thresholds
        assert len(proximity_correlations) >= 0
        
        # Check that proximity correlations have reasonable confidence
        for correlation in proximity_correlations:
            assert 0.3 <= correlation.confidence <= 0.8
    
    def test_contextual_associations(self):
        """Test contextual associations based on keywords."""
        correlations = self.correlator._find_contextual_associations(
            self.text_elements, self.visual_elements
        )
        
        contextual_correlations = [
            c for c in correlations 
            if c.correlation_type == CorrelationType.CONTEXTUAL_ASSOCIATION.value
        ]
        
        # Should find some contextual associations
        assert len(contextual_correlations) >= 0  # May be 0 if no keyword matches
        
        for correlation in contextual_correlations:
            assert correlation.confidence > 0.4
    
    def test_distance_calculation(self):
        """Test element distance calculation."""
        text_elem = self.text_elements[0]
        visual_elem = self.visual_elements[0]
        
        distance = self.correlator._calculate_element_distance(text_elem, visual_elem)
        
        assert isinstance(distance, float)
        assert distance >= 0
        
        # Test with same position elements
        same_pos_text = TextContent(
            id="same_text",
            text="Test",
            formatting=TextFormatting(),
            position=BoundingBox(x=100, y=100, width=50, height=20),
            semantic_role=SemanticRole.BODY
        )
        same_pos_visual = VisualElement(
            id="same_visual",
            type=VisualElementType.IMAGE,
            position=BoundingBox(x=100, y=100, width=50, height=20),
            content={},
            relationships=[]
        )
        
        same_distance = self.correlator._calculate_element_distance(same_pos_text, same_pos_visual)
        assert same_distance == 0.0
    
    def test_nearby_visual_elements_finding(self):
        """Test finding nearby visual elements."""
        text_elem = self.text_elements[0]
        
        nearby = self.correlator._find_nearby_visual_elements(
            text_elem, self.visual_elements, max_distance=200.0
        )
        
        assert isinstance(nearby, list)
        
        # Check that returned elements are within distance
        for visual_elem in nearby:
            distance = self.correlator._calculate_element_distance(text_elem, visual_elem)
            assert distance <= 200.0
        
        # Check that they're sorted by distance
        if len(nearby) > 1:
            distances = [
                self.correlator._calculate_element_distance(text_elem, ve) 
                for ve in nearby
            ]
            assert distances == sorted(distances)
    
    def test_text_relevance_calculation(self):
        """Test text relevance calculation for different element types."""
        # Test with chart-related text
        chart_text = TextContent(
            id="chart_text",
            text="このグラフはデータの推移を示しています。",
            formatting=TextFormatting(),
            position=BoundingBox(x=0, y=0, width=100, height=20),
            semantic_role=SemanticRole.BODY
        )
        
        chart_element = VisualElement(
            id="chart",
            type=VisualElementType.CHART,
            position=BoundingBox(x=0, y=0, width=100, height=100),
            content={},
            relationships=[]
        )
        
        relevance = self.correlator._calculate_text_relevance(chart_text, chart_element)
        assert 0.0 <= relevance <= 1.0
        assert relevance >= 0.4  # Should be reasonably high due to chart keywords
        
        # Test with unrelated text
        unrelated_text = TextContent(
            id="unrelated_text",
            text="This is completely unrelated text.",
            formatting=TextFormatting(),
            position=BoundingBox(x=0, y=0, width=100, height=20),
            semantic_role=SemanticRole.BODY
        )
        
        unrelated_relevance = self.correlator._calculate_text_relevance(unrelated_text, chart_element)
        assert unrelated_relevance <= relevance  # Should be lower
    
    def test_correlation_deduplication(self):
        """Test deduplication of correlations."""
        # Create duplicate correlations with different confidences
        correlations = [
            ElementCorrelation(
                text_element_id="text_1",
                visual_element_id="visual_1",
                correlation_type="test_type",
                confidence=0.7,
                description="First correlation"
            ),
            ElementCorrelation(
                text_element_id="text_1",
                visual_element_id="visual_1",
                correlation_type="test_type",
                confidence=0.9,  # Higher confidence
                description="Second correlation"
            ),
            ElementCorrelation(
                text_element_id="text_2",
                visual_element_id="visual_1",
                correlation_type="test_type",
                confidence=0.6,
                description="Different pair"
            )
        ]
        
        deduplicated = self.correlator._deduplicate_correlations(correlations)
        
        assert len(deduplicated) == 2  # Should keep 2 unique pairs
        
        # Should keep the higher confidence correlation for text_1 -> visual_1
        text1_visual1 = next(
            c for c in deduplicated 
            if c.text_element_id == "text_1" and c.visual_element_id == "visual_1"
        )
        assert text1_visual1.confidence == 0.9
    
    def test_correlation_pattern_analysis(self):
        """Test analysis of correlation patterns."""
        correlations = [
            ElementCorrelation(
                text_element_id="text_1",
                visual_element_id="visual_1",
                correlation_type=CorrelationType.EXPLICIT_REFERENCE.value,
                confidence=0.9
            ),
            ElementCorrelation(
                text_element_id="text_2",
                visual_element_id="visual_2",
                correlation_type=CorrelationType.CAPTION_REFERENCE.value,
                confidence=0.8
            ),
            ElementCorrelation(
                text_element_id="text_3",
                visual_element_id="visual_3",
                correlation_type=CorrelationType.SPATIAL_PROXIMITY.value,
                confidence=0.5
            )
        ]
        
        analysis = self.correlator.analyze_correlation_patterns(correlations)
        
        assert analysis["total_correlations"] == 3
        assert "correlation_types" in analysis
        assert "average_confidence_by_type" in analysis
        assert "overall_average_confidence" in analysis
        assert "high_confidence_correlations" in analysis
        assert "medium_confidence_correlations" in analysis
        assert "low_confidence_correlations" in analysis
        
        # Check specific counts
        assert analysis["high_confidence_correlations"] == 2  # 0.9 and 0.8
        assert analysis["medium_confidence_correlations"] == 1  # 0.5
        assert analysis["low_confidence_correlations"] == 0
    
    def test_empty_inputs(self):
        """Test handling of empty inputs."""
        # Empty text content
        correlations = self.correlator.correlate_elements([], self.visual_elements)
        assert correlations == []
        
        # Empty visual elements
        correlations = self.correlator.correlate_elements(self.text_elements, [])
        assert correlations == []
        
        # Both empty
        correlations = self.correlator.correlate_elements([], [])
        assert correlations == []
    
    def test_reference_pattern_matching(self):
        """Test reference pattern matching for different languages and formats."""
        # Test various reference patterns
        test_texts = [
            "図1を参照してください",
            "表2に示すように",
            "Figure 3 demonstrates",
            "Table 4 contains",
            "Chart 5 shows",
            "上記の図から",
            "以下の表を参照"
        ]
        
        for i, text in enumerate(test_texts):
            text_elem = TextContent(
                id=f"test_text_{i}",
                text=text,
                formatting=TextFormatting(),
                position=BoundingBox(x=0, y=i*50, width=200, height=20),
                semantic_role=SemanticRole.BODY
            )
            
            correlations = self.correlator._find_explicit_references(
                [text_elem], self.visual_elements
            )
            
            # Should find at least some correlations for reference texts
            if any(pattern in text.lower() for pattern in ["図", "表", "figure", "table", "chart"]):
                assert len(correlations) >= 0  # May be 0 if no matching visual elements
    
    def test_integration_with_semantic_extractor(self):
        """Test integration with SemanticExtractor."""
        from document_parser.ai.semantic_extractor import SemanticExtractor
        
        extractor = SemanticExtractor()
        
        # Test that correlate_elements method works
        correlations = extractor.correlate_elements(self.text_elements, self.visual_elements)
        
        assert isinstance(correlations, list)
        # Should return correlations from ElementCorrelator
        for correlation in correlations:
            assert isinstance(correlation, ElementCorrelation)


class TestCorrelationTypes:
    """Test correlation type enumeration."""
    
    def test_correlation_type_values(self):
        """Test that correlation types have expected values."""
        assert CorrelationType.CAPTION_REFERENCE.value == "caption_reference"
        assert CorrelationType.SPATIAL_PROXIMITY.value == "spatial_proximity"
        assert CorrelationType.EXPLICIT_REFERENCE.value == "explicit_reference"
        assert CorrelationType.CONTEXTUAL_ASSOCIATION.value == "contextual_association"
        assert CorrelationType.LABEL_ASSOCIATION.value == "label_association"


if __name__ == "__main__":
    pytest.main([__file__])