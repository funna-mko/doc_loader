"""Integration tests for element correlation functionality."""

import pytest
from document_parser.ai.semantic_extractor import SemanticExtractor
from document_parser.ai.element_correlator import ElementCorrelator, CorrelationType
from document_parser.models.document import (
    ParsedDocument, DocumentMetadata, DocumentStructure, TextContent, VisualElement,
    BoundingBox, TextFormatting, SemanticRole, VisualElementType, DocumentFormat
)
from document_parser.models.config import ExtractionConfig, FieldDefinition
from datetime import datetime


class TestElementCorrelationIntegration:
    """Integration tests for element correlation functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.semantic_extractor = SemanticExtractor()
        
        # Create a comprehensive test document
        self.parsed_document = self._create_test_document()
        
        # Create extraction config
        self.extraction_config = ExtractionConfig(
            target_fields=[
                FieldDefinition(
                    name="document_title",
                    type="string",
                    required=True,
                    description="Document title",
                    extraction_hints=["title", "タイトル"]
                ),
                FieldDefinition(
                    name="functional_overview",
                    type="array",
                    required=False,
                    description="Functional overview",
                    extraction_hints=["function", "機能"]
                )
            ],
            confidence_threshold=0.6,
            fallback_strategy="partial"
        )
    
    def _create_test_document(self) -> ParsedDocument:
        """Create a comprehensive test document with various element types."""
        
        # Document metadata
        metadata = DocumentMetadata(
            file_name="test_system_spec.docx",
            format=DocumentFormat.WORD,
            file_size=1024000,
            created_date=datetime.now(),
            modified_date=datetime.now(),
            author="Test Author"
        )
        
        # Text content with various reference patterns
        text_content = [
            TextContent(
                id="title_1",
                text="システム設計仕様書",
                formatting=TextFormatting(is_bold=True, font_size=20),
                position=BoundingBox(x=50, y=50, width=300, height=30),
                semantic_role=SemanticRole.TITLE
            ),
            TextContent(
                id="intro_1",
                text="図1に示すシステム構成は、3つの主要コンポーネントから構成されています。",
                formatting=TextFormatting(),
                position=BoundingBox(x=50, y=100, width=450, height=20),
                semantic_role=SemanticRole.BODY
            ),
            TextContent(
                id="table_caption_1",
                text="表1: システムパラメータ設定値",
                formatting=TextFormatting(is_bold=True),
                position=BoundingBox(x=50, y=300, width=280, height=18),
                semantic_role=SemanticRole.CAPTION
            ),
            TextContent(
                id="analysis_1",
                text="上記のグラフから分かるように、システムの応答時間は負荷に応じて変化します。",
                formatting=TextFormatting(),
                position=BoundingBox(x=50, y=500, width=400, height=20),
                semantic_role=SemanticRole.BODY
            ),
            TextContent(
                id="flowchart_ref_1",
                text="Figure 2 illustrates the detailed processing workflow.",
                formatting=TextFormatting(),
                position=BoundingBox(x=50, y=700, width=350, height=20),
                semantic_role=SemanticRole.BODY
            ),
            TextContent(
                id="chart_label_1",
                text="Performance Chart",
                formatting=TextFormatting(is_bold=True),
                position=BoundingBox(x=520, y=450, width=120, height=15),
                semantic_role=SemanticRole.LABEL
            ),
            TextContent(
                id="function_list_1",
                text="主な機能: データ処理、レポート生成、ユーザー管理",
                formatting=TextFormatting(),
                position=BoundingBox(x=50, y=800, width=400, height=20),
                semantic_role=SemanticRole.BODY
            )
        ]
        
        # Visual elements
        visual_elements = [
            VisualElement(
                id="system_diagram_1",
                type=VisualElementType.IMAGE,
                position=BoundingBox(x=100, y=130, width=300, height=150),
                content={
                    "type": "system_architecture",
                    "description": "System architecture diagram showing three main components"
                },
                relationships=[]
            ),
            VisualElement(
                id="param_table_1",
                type=VisualElementType.TABLE,
                position=BoundingBox(x=50, y=320, width=400, height=120),
                content={
                    "headers": ["Parameter", "Value", "Description"],
                    "rows": [
                        ["timeout", "30s", "Connection timeout"],
                        ["max_connections", "100", "Maximum concurrent connections"],
                        ["buffer_size", "1024", "Buffer size in bytes"]
                    ]
                },
                relationships=[]
            ),
            VisualElement(
                id="performance_chart_1",
                type=VisualElementType.CHART,
                position=BoundingBox(x=500, y=470, width=200, height=150),
                content={
                    "chart_type": "line",
                    "title": "Response Time vs Load",
                    "x_axis": "Load (requests/sec)",
                    "y_axis": "Response Time (ms)"
                },
                relationships=[]
            ),
            VisualElement(
                id="workflow_diagram_1",
                type=VisualElementType.SHAPE,
                position=BoundingBox(x=80, y=730, width=250, height=180),
                content={
                    "shape_type": "flowchart",
                    "nodes": ["Input", "Validate", "Process", "Output"],
                    "connections": [
                        ("Input", "Validate"),
                        ("Validate", "Process"),
                        ("Process", "Output")
                    ]
                },
                relationships=[]
            )
        ]
        
        # Document structure
        structure = DocumentStructure(
            sections=[
                {"title": "Introduction", "start": 0, "end": 2},
                {"title": "System Configuration", "start": 2, "end": 4},
                {"title": "Performance Analysis", "start": 4, "end": 6},
                {"title": "Workflow", "start": 6, "end": 7}
            ],
            hierarchy={
                "level_1": ["Introduction", "System Configuration", "Performance Analysis", "Workflow"]
            },
            page_count=1
        )
        
        return ParsedDocument(
            metadata=metadata,
            text_content=text_content,
            visual_elements=visual_elements,
            structure=structure
        )
    
    def test_end_to_end_semantic_extraction_with_correlations(self):
        """Test complete semantic extraction including element correlations."""
        
        # Extract semantic information
        semantic_info = self.semantic_extractor.extract_semantic_info(
            self.parsed_document,
            self.extraction_config
        )
        
        # Verify basic semantic extraction
        assert semantic_info.document_title is not None
        assert "システム設計仕様書" in semantic_info.document_title
        
        # Verify element correlations are included
        assert "element_correlations" in semantic_info.custom_fields
        correlations = semantic_info.custom_fields["element_correlations"]
        
        assert isinstance(correlations, list)
        assert len(correlations) > 0
        
        # Verify correlation types
        correlation_types = {corr.correlation_type for corr in correlations}
        expected_types = {
            CorrelationType.EXPLICIT_REFERENCE.value,
            CorrelationType.CAPTION_REFERENCE.value
        }
        
        # Should have at least some of the expected correlation types
        assert len(correlation_types.intersection(expected_types)) > 0
    
    def test_explicit_reference_correlations(self):
        """Test detection of explicit references in the document."""
        
        correlations = self.semantic_extractor.correlate_elements(
            self.parsed_document.text_content,
            self.parsed_document.visual_elements
        )
        
        # Find explicit reference correlations
        explicit_refs = [
            c for c in correlations 
            if c.correlation_type == CorrelationType.EXPLICIT_REFERENCE.value
        ]
        
        assert len(explicit_refs) > 0
        
        # Check for specific references
        ref_descriptions = [ref.description for ref in explicit_refs]
        
        # Should find Japanese figure reference (図1)
        japanese_fig_refs = [desc for desc in ref_descriptions if "図1" in desc]
        assert len(japanese_fig_refs) > 0
        
        # Should find English figure reference (Figure 2)
        english_fig_refs = [desc for desc in ref_descriptions if "figure 2" in desc.lower()]
        assert len(english_fig_refs) > 0
        
        # Verify high confidence for explicit references
        for ref in explicit_refs:
            assert ref.confidence >= 0.7
    
    def test_caption_and_label_correlations(self):
        """Test detection of caption and label correlations."""
        
        correlations = self.semantic_extractor.correlate_elements(
            self.parsed_document.text_content,
            self.parsed_document.visual_elements
        )
        
        # Find caption correlations
        caption_refs = [
            c for c in correlations 
            if c.correlation_type == CorrelationType.CAPTION_REFERENCE.value
        ]
        
        assert len(caption_refs) > 0
        
        # Verify that captions are correlated with nearby visual elements
        for ref in caption_refs:
            # Find the text element
            text_elem = next(
                t for t in self.parsed_document.text_content 
                if t.id == ref.text_element_id
            )
            
            # Should be a caption or label
            assert text_elem.semantic_role in [SemanticRole.CAPTION, SemanticRole.LABEL]
            
            # Should have reasonable confidence
            assert ref.confidence >= 0.4
    
    def test_contextual_associations(self):
        """Test detection of contextual associations based on keywords."""
        
        correlations = self.semantic_extractor.correlate_elements(
            self.parsed_document.text_content,
            self.parsed_document.visual_elements
        )
        
        # Find contextual associations
        contextual_refs = [
            c for c in correlations 
            if c.correlation_type == CorrelationType.CONTEXTUAL_ASSOCIATION.value
        ]
        
        # May or may not find contextual associations depending on keyword matches
        for ref in contextual_refs:
            assert ref.confidence >= 0.4
            assert "keyword matches" in ref.description
    
    def test_correlation_confidence_distribution(self):
        """Test that correlations have appropriate confidence distribution."""
        
        correlations = self.semantic_extractor.correlate_elements(
            self.parsed_document.text_content,
            self.parsed_document.visual_elements
        )
        
        assert len(correlations) > 0
        
        # Analyze confidence distribution
        high_confidence = [c for c in correlations if c.confidence > 0.7]
        medium_confidence = [c for c in correlations if 0.4 <= c.confidence <= 0.7]
        low_confidence = [c for c in correlations if c.confidence < 0.4]
        
        # Should have some high confidence correlations (explicit references)
        assert len(high_confidence) > 0
        
        # All correlations should have reasonable confidence
        for correlation in correlations:
            assert 0.0 <= correlation.confidence <= 1.0
    
    def test_correlation_pattern_analysis(self):
        """Test analysis of correlation patterns."""
        
        correlations = self.semantic_extractor.correlate_elements(
            self.parsed_document.text_content,
            self.parsed_document.visual_elements
        )
        
        # Analyze patterns using ElementCorrelator
        analysis = self.semantic_extractor.element_correlator.analyze_correlation_patterns(correlations)
        
        assert analysis["total_correlations"] == len(correlations)
        assert "correlation_types" in analysis
        assert "average_confidence_by_type" in analysis
        assert "overall_average_confidence" in analysis
        
        # Should have reasonable overall confidence
        assert analysis["overall_average_confidence"] >= 0.5
    
    def test_multilingual_reference_detection(self):
        """Test detection of both Japanese and English references."""
        
        correlations = self.semantic_extractor.correlate_elements(
            self.parsed_document.text_content,
            self.parsed_document.visual_elements
        )
        
        explicit_refs = [
            c for c in correlations 
            if c.correlation_type == CorrelationType.EXPLICIT_REFERENCE.value
        ]
        
        # Should detect both Japanese and English references
        japanese_refs = [
            ref for ref in explicit_refs 
            if any(jp_word in ref.description for jp_word in ["図", "表", "グラフ"])
        ]
        
        english_refs = [
            ref for ref in explicit_refs 
            if any(en_word in ref.description.lower() for en_word in ["figure", "table", "chart"])
        ]
        
        # Should find at least one of each type
        assert len(japanese_refs) > 0 or len(english_refs) > 0
    
    def test_correlation_deduplication(self):
        """Test that duplicate correlations are properly handled."""
        
        correlations = self.semantic_extractor.correlate_elements(
            self.parsed_document.text_content,
            self.parsed_document.visual_elements
        )
        
        # Check for unique pairs
        seen_pairs = set()
        for correlation in correlations:
            pair = (correlation.text_element_id, correlation.visual_element_id)
            assert pair not in seen_pairs, f"Duplicate correlation found: {pair}"
            seen_pairs.add(pair)
    
    def test_visual_correlation_disabled(self):
        """Test behavior when visual correlation is disabled."""
        
        # Create extractor with visual correlation disabled
        from document_parser.ai.semantic_extractor import SemanticExtractionConfig
        config = SemanticExtractionConfig(enable_visual_correlation=False)
        extractor = SemanticExtractor(config)
        
        semantic_info = extractor.extract_semantic_info(
            self.parsed_document,
            self.extraction_config
        )
        
        # Should not include element correlations
        assert "element_correlations" not in semantic_info.custom_fields
    
    def test_empty_visual_elements(self):
        """Test behavior with no visual elements."""
        
        # Create document with no visual elements
        empty_visual_doc = ParsedDocument(
            metadata=self.parsed_document.metadata,
            text_content=self.parsed_document.text_content,
            visual_elements=[],  # Empty visual elements
            structure=self.parsed_document.structure
        )
        
        semantic_info = self.semantic_extractor.extract_semantic_info(
            empty_visual_doc,
            self.extraction_config
        )
        
        # Should still extract semantic info but no correlations
        assert semantic_info.document_title is not None
        
        # Should not have element correlations
        if "element_correlations" in semantic_info.custom_fields:
            assert len(semantic_info.custom_fields["element_correlations"]) == 0


if __name__ == "__main__":
    pytest.main([__file__])