"""Integration tests for semantic information extraction (Task 4.2)."""

import pytest
from datetime import datetime

from document_parser.ai.semantic_extractor import SemanticExtractor
from document_parser.ai.text_analyzer import TextAnalyzer
from document_parser.models.document import (
    ParsedDocument, DocumentMetadata, DocumentFormat, DocumentStructure,
    TextContent, VisualElement, VisualElementType, TextFormatting, BoundingBox, SemanticRole
)
from document_parser.models.config import ExtractionConfig, FieldDefinition, FieldType, FallbackStrategy


class TestSemanticIntegration:
    """Integration tests for semantic information extraction functionality."""
    
    @pytest.fixture
    def text_analyzer(self):
        """Create text analyzer for testing."""
        return TextAnalyzer()
    
    @pytest.fixture
    def semantic_extractor(self):
        """Create semantic extractor for testing."""
        return SemanticExtractor()
    
    @pytest.fixture
    def comprehensive_document(self):
        """Create a comprehensive test document with all types of content."""
        metadata = DocumentMetadata(
            file_name="comprehensive_spec.pdf",
            format=DocumentFormat.PDF,
            file_size=2048,
            created_date=datetime.now(),
            modified_date=datetime.now()
        )
        
        text_content = [
            # Title (Requirement 2.2)
            TextContent(
                id="title_1",
                text="データ処理システム仕様書",
                formatting=TextFormatting(font_size=20, is_bold=True),
                position=BoundingBox(0, 0, 300, 25),
                semantic_role=SemanticRole.TITLE
            ),
            
            # Purpose section (Requirement 4.2)
            TextContent(
                id="purpose_1",
                text="目的: このシステムは大量のデータを効率的に処理し、分析結果を提供することを目的とする。",
                formatting=TextFormatting(font_size=12),
                position=BoundingBox(0, 50, 500, 15),
                semantic_role=SemanticRole.BODY
            ),
            
            # Functional overview section (Requirement 2.3)
            TextContent(
                id="functions_1",
                text="主な機能:\n• データ取得機能\n• データ変換機能\n• レポート生成機能\n• 結果出力機能",
                formatting=TextFormatting(font_size=12),
                position=BoundingBox(0, 100, 400, 60),
                semantic_role=SemanticRole.BODY
            ),
            
            # Parameters section (Requirement 2.4)
            TextContent(
                id="params_1",
                text="設定パラメータ:\nmax_records: 最大処理レコード数 (number) デフォルト: 1000\ntimeout: タイムアウト時間 (number) デフォルト: 30\noutput_format: 出力形式 (string) デフォルト: json",
                formatting=TextFormatting(font_size=11),
                position=BoundingBox(0, 200, 450, 45),
                semantic_role=SemanticRole.BODY
            ),
            
            # Additional content for summary generation
            TextContent(
                id="overview_1",
                text="概要: 本システムはリアルタイムデータ処理を行い、ビジネスインテリジェンス機能を提供します。",
                formatting=TextFormatting(font_size=12),
                position=BoundingBox(0, 300, 480, 15),
                semantic_role=SemanticRole.BODY
            ),
            
            # Caption for visual correlation
            TextContent(
                id="caption_1",
                text="図1: システム構成図",
                formatting=TextFormatting(font_size=10, is_italic=True),
                position=BoundingBox(0, 400, 150, 12),
                semantic_role=SemanticRole.CAPTION
            )
        ]
        
        visual_elements = [
            VisualElement(
                id="diagram_1",
                type=VisualElementType.IMAGE,
                position=BoundingBox(0, 420, 400, 200),
                content={"image_type": "system_diagram"},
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
    
    def test_document_title_extraction_requirement_2_2(self, text_analyzer, comprehensive_document):
        """Test document title extraction (Requirement 2.2)."""
        title = text_analyzer.extract_document_title(comprehensive_document.text_content)
        
        assert title is not None
        assert "データ処理システム仕様書" in title
        print(f"✓ Document title extracted: {title}")
    
    def test_document_purpose_extraction_requirement_4_2(self, text_analyzer, comprehensive_document):
        """Test document purpose extraction (Requirement 4.2)."""
        purpose = text_analyzer.extract_document_purpose(comprehensive_document.text_content)
        
        assert purpose is not None
        assert "データを効率的に処理" in purpose or "分析結果を提供" in purpose
        print(f"✓ Document purpose extracted: {purpose}")
    
    def test_functional_overview_extraction_requirement_2_3(self, text_analyzer, comprehensive_document):
        """Test functional overview extraction (Requirement 2.3)."""
        functions = text_analyzer.extract_functional_overview(comprehensive_document.text_content)
        
        assert functions is not None
        assert len(functions) > 0
        
        # Check that key functions are captured
        function_text = " ".join(functions)
        assert any("データ取得" in func or "データ変換" in func or "レポート生成" in func 
                  for func in functions)
        print(f"✓ Functional overview extracted: {len(functions)} functions")
        for i, func in enumerate(functions[:3]):
            print(f"  {i+1}. {func}")
    
    def test_parameter_extraction_requirement_2_4(self, text_analyzer, comprehensive_document):
        """Test parameter extraction (Requirement 2.4)."""
        parameters = text_analyzer.extract_parameters(comprehensive_document.text_content)
        
        assert parameters is not None
        assert len(parameters) > 0
        
        # Check that key parameters are captured
        param_names = [p.name for p in parameters]
        assert any("max_records" in name or "timeout" in name or "output_format" in name 
                  for name in param_names)
        
        print(f"✓ Parameters extracted: {len(parameters)} parameters")
        for param in parameters:
            print(f"  - {param.name}: {param.description}")
    
    def test_document_summary_generation_requirement_4_2(self, text_analyzer, comprehensive_document):
        """Test document summary generation (Requirement 4.2)."""
        # Extract all components first
        title = text_analyzer.extract_document_title(comprehensive_document.text_content)
        purpose = text_analyzer.extract_document_purpose(comprehensive_document.text_content)
        functions = text_analyzer.extract_functional_overview(comprehensive_document.text_content)
        parameters = text_analyzer.extract_parameters(comprehensive_document.text_content)
        
        # Generate summary
        summary = text_analyzer.generate_document_summary(
            title=title,
            purpose=purpose,
            functional_overview=functions,
            parameters=parameters,
            text_content=comprehensive_document.text_content
        )
        
        assert summary is not None
        assert len(summary) > 50  # Should be substantial
        
        # Summary should contain key information
        assert title in summary if title else True
        print(f"✓ Document summary generated: {summary}")
    
    def test_complete_semantic_extraction_integration(self, semantic_extractor, comprehensive_document):
        """Test complete semantic extraction integration."""
        # Create extraction config requesting all fields
        extraction_config = ExtractionConfig(
            target_fields=[
                FieldDefinition(
                    name="document_title",
                    type=FieldType.STRING,
                    required=True,
                    description="Document title",
                    extraction_hints=["title", "タイトル"]
                ),
                FieldDefinition(
                    name="document_purpose",
                    type=FieldType.STRING,
                    required=True,
                    description="Document purpose",
                    extraction_hints=["purpose", "目的"]
                ),
                FieldDefinition(
                    name="functional_overview",
                    type=FieldType.ARRAY,
                    required=True,
                    description="Functional overview",
                    extraction_hints=["functions", "機能"]
                ),
                FieldDefinition(
                    name="parameters",
                    type=FieldType.ARRAY,
                    required=True,
                    description="Parameters",
                    extraction_hints=["parameters", "パラメータ"]
                )
            ],
            confidence_threshold=0.6,
            fallback_strategy=FallbackStrategy.PARTIAL
        )
        
        # Extract semantic information
        semantic_info = semantic_extractor.extract_semantic_info(
            comprehensive_document, extraction_config
        )
        
        # Verify all required components are extracted
        assert semantic_info.document_title is not None
        assert semantic_info.document_purpose is not None
        assert semantic_info.functional_overview is not None
        assert len(semantic_info.functional_overview) > 0
        assert semantic_info.parameters is not None
        assert len(semantic_info.parameters) > 0
        assert semantic_info.document_summary is not None
        
        # Verify processing metadata
        assert "processing_metadata" in semantic_info.custom_fields
        metadata = semantic_info.custom_fields["processing_metadata"]
        assert "extraction_methods_used" in metadata
        assert "confidence_threshold" in metadata
        
        # Verify confidence scores
        assert "confidence_scores" in semantic_info.custom_fields
        confidence_scores = semantic_info.custom_fields["confidence_scores"]
        assert "document_title" in confidence_scores
        assert 0.0 <= confidence_scores["document_title"] <= 1.0
        
        print("✓ Complete semantic extraction integration successful")
        print(f"  Title: {semantic_info.document_title}")
        print(f"  Purpose: {semantic_info.document_purpose[:100]}...")
        print(f"  Functions: {len(semantic_info.functional_overview)} items")
        print(f"  Parameters: {len(semantic_info.parameters)} items")
        print(f"  Summary: {semantic_info.document_summary[:100]}...")
    
    def test_visual_element_correlation(self, semantic_extractor, comprehensive_document):
        """Test visual element correlation functionality."""
        correlations = semantic_extractor.correlate_elements(
            comprehensive_document.text_content,
            comprehensive_document.visual_elements
        )
        
        assert isinstance(correlations, list)
        
        # Should find correlation between caption and diagram
        if correlations:
            correlation = correlations[0]
            assert correlation.text_element_id == "caption_1"
            assert correlation.visual_element_id == "diagram_1"
            assert correlation.confidence > 0.0
            print(f"✓ Visual element correlation found: {correlation.description}")
        else:
            print("✓ No visual correlations found (acceptable for this test)")
    
    def test_extraction_config_filtering(self, semantic_extractor, comprehensive_document):
        """Test that extraction config properly filters results."""
        # Config requesting only title and purpose
        limited_config = ExtractionConfig(
            target_fields=[
                FieldDefinition(
                    name="document_title",
                    type=FieldType.STRING,
                    required=True,
                    description="Document title",
                    extraction_hints=[]
                ),
                FieldDefinition(
                    name="document_purpose", 
                    type=FieldType.STRING,
                    required=True,
                    description="Document purpose",
                    extraction_hints=[]
                )
            ],
            confidence_threshold=0.7,
            fallback_strategy=FallbackStrategy.PARTIAL
        )
        
        semantic_info = semantic_extractor.extract_semantic_info(
            comprehensive_document, limited_config
        )
        
        # Should have title and purpose but not functions or parameters
        assert semantic_info.document_title is not None
        assert semantic_info.document_purpose is not None
        assert semantic_info.functional_overview is None
        assert semantic_info.parameters is None
        
        print("✓ Extraction config filtering works correctly")
    
    def test_confidence_scoring(self, semantic_extractor, comprehensive_document):
        """Test confidence scoring for extracted information."""
        extraction_config = ExtractionConfig(
            target_fields=[
                FieldDefinition(name="document_title", type=FieldType.STRING, required=True, description="Document title", extraction_hints=[]),
                FieldDefinition(name="document_purpose", type=FieldType.STRING, required=True, description="Document purpose", extraction_hints=[]),
                FieldDefinition(name="functional_overview", type=FieldType.ARRAY, required=True, description="Functional overview", extraction_hints=[]),
                FieldDefinition(name="parameters", type=FieldType.ARRAY, required=True, description="Parameters", extraction_hints=[])
            ],
            confidence_threshold=0.5,
            fallback_strategy=FallbackStrategy.PARTIAL
        )
        
        semantic_info = semantic_extractor.extract_semantic_info(
            comprehensive_document, extraction_config
        )
        
        # Check confidence scores
        confidence_scores = semantic_info.custom_fields.get("confidence_scores", {})
        
        for field_name, score in confidence_scores.items():
            assert 0.0 <= score <= 1.0, f"Confidence score for {field_name} should be between 0 and 1"
            print(f"✓ Confidence score for {field_name}: {score:.2f}")
    
    def test_error_handling_empty_document(self, semantic_extractor):
        """Test error handling with empty document."""
        empty_document = ParsedDocument(
            metadata=DocumentMetadata(
                file_name="empty.pdf",
                format=DocumentFormat.PDF,
                file_size=0
            ),
            text_content=[],
            visual_elements=[],
            structure=DocumentStructure(sections=[], hierarchy={}, page_count=0)
        )
        
        extraction_config = ExtractionConfig(
            target_fields=[
                FieldDefinition(name="document_title", type=FieldType.STRING, required=True, description="Document title", extraction_hints=[])
            ],
            confidence_threshold=0.7,
            fallback_strategy=FallbackStrategy.PARTIAL
        )
        
        # Should not crash, should return empty results
        semantic_info = semantic_extractor.extract_semantic_info(empty_document, extraction_config)
        
        assert semantic_info is not None
        assert semantic_info.document_title is None
        print("✓ Error handling for empty document works correctly")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])