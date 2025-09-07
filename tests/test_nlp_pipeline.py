"""Tests for the NLP pipeline module."""

import pytest
from unittest.mock import Mock, patch
from dataclasses import dataclass

from document_parser.ai.nlp_pipeline import NLPPipeline, NLPConfig
from document_parser.models.document import (
    TextContent, TextFormatting, BoundingBox, SemanticRole
)


class TestNLPPipeline:
    """Test cases for NLP pipeline."""
    
    @pytest.fixture
    def nlp_pipeline(self):
        """Create NLP pipeline for testing."""
        return NLPPipeline()
    
    @pytest.fixture
    def sample_text_content(self):
        """Create sample text content for testing."""
        return [
            TextContent(
                id="text_1",
                text="システム仕様書",
                formatting=TextFormatting(font_size=18, is_bold=True),
                position=BoundingBox(0, 0, 100, 20),
                semantic_role=SemanticRole.BODY
            ),
            TextContent(
                id="text_2", 
                text="1. 概要",
                formatting=TextFormatting(font_size=14, is_bold=True),
                position=BoundingBox(0, 30, 80, 15),
                semantic_role=SemanticRole.BODY
            ),
            TextContent(
                id="text_3",
                text="このシステムは、ドキュメント解析を行うためのライブラリです。",
                formatting=TextFormatting(font_size=12),
                position=BoundingBox(0, 50, 300, 12),
                semantic_role=SemanticRole.BODY
            ),
            TextContent(
                id="text_4",
                text="図1: システム構成図",
                formatting=TextFormatting(font_size=10),
                position=BoundingBox(0, 200, 150, 10),
                semantic_role=SemanticRole.BODY
            )
        ]
    
    def test_nlp_pipeline_initialization(self):
        """Test NLP pipeline initialization."""
        pipeline = NLPPipeline()
        assert pipeline.nlp is not None
        assert pipeline.config is not None
    
    def test_nlp_pipeline_with_custom_config(self):
        """Test NLP pipeline with custom configuration."""
        config = NLPConfig(
            model_name="en_core_web_sm",
            enable_ner=False,
            confidence_threshold=0.8
        )
        pipeline = NLPPipeline(config)
        assert pipeline.config.enable_ner is False
        assert pipeline.config.confidence_threshold == 0.8
    
    def test_analyze_text_structure(self, nlp_pipeline, sample_text_content):
        """Test text structure analysis."""
        structured_content = nlp_pipeline.analyze_text_structure(sample_text_content)
        
        assert "titles" in structured_content
        assert "headings" in structured_content
        assert "body" in structured_content
        assert "captions" in structured_content
        
        # Check that elements are properly classified
        assert len(structured_content["titles"]) >= 1  # "システム仕様書" should be classified as title
        assert len(structured_content["headings"]) >= 1  # "1. 概要" should be classified as heading
        assert len(structured_content["captions"]) >= 1  # "図1: システム構成図" should be classified as caption
    
    def test_predict_semantic_role_title(self, nlp_pipeline):
        """Test semantic role prediction for titles."""
        title_element = TextContent(
            id="title_1",
            text="システム設計書",
            formatting=TextFormatting(font_size=20, is_bold=True),
            position=BoundingBox(0, 0, 100, 20),
            semantic_role=SemanticRole.BODY
        )
        
        predicted_role = nlp_pipeline._predict_semantic_role(title_element)
        assert predicted_role == SemanticRole.TITLE
    
    def test_predict_semantic_role_heading(self, nlp_pipeline):
        """Test semantic role prediction for headings."""
        heading_element = TextContent(
            id="heading_1",
            text="1.1 システム概要",
            formatting=TextFormatting(is_bold=True),
            position=BoundingBox(0, 30, 120, 15),
            semantic_role=SemanticRole.BODY
        )
        
        predicted_role = nlp_pipeline._predict_semantic_role(heading_element)
        assert predicted_role == SemanticRole.HEADING
    
    def test_predict_semantic_role_caption(self, nlp_pipeline):
        """Test semantic role prediction for captions."""
        caption_element = TextContent(
            id="caption_1",
            text="図1: データフロー図",
            formatting=TextFormatting(font_size=10),
            position=BoundingBox(0, 200, 150, 10),
            semantic_role=SemanticRole.BODY
        )
        
        predicted_role = nlp_pipeline._predict_semantic_role(caption_element)
        assert predicted_role == SemanticRole.CAPTION
    
    def test_extract_keywords(self, nlp_pipeline, sample_text_content):
        """Test keyword extraction."""
        keywords = nlp_pipeline.extract_keywords(sample_text_content)
        
        assert isinstance(keywords, list)
        assert len(keywords) > 0
        
        # Check keyword structure
        for keyword in keywords:
            assert "text" in keyword
            assert "type" in keyword
            assert "confidence" in keyword
            assert "source_id" in keyword
            assert keyword["confidence"] >= 0.0
            assert keyword["confidence"] <= 1.0
    
    def test_classify_content_semantically(self, nlp_pipeline, sample_text_content):
        """Test semantic content classification."""
        structured_content = nlp_pipeline.analyze_text_structure(sample_text_content)
        classification = nlp_pipeline.classify_content_semantically(structured_content)
        
        assert "document_type" in classification
        assert "main_topics" in classification
        assert "technical_terms" in classification
        assert "action_items" in classification
        assert "parameters" in classification
        
        assert isinstance(classification["main_topics"], list)
        assert isinstance(classification["technical_terms"], list)
    
    def test_classify_document_type_specification(self, nlp_pipeline):
        """Test document type classification for specifications."""
        spec_content = [
            TextContent(
                id="spec_1",
                text="システム仕様書 - API設計仕様",
                formatting=TextFormatting(),
                position=BoundingBox(0, 0, 200, 15),
                semantic_role=SemanticRole.TITLE
            )
        ]
        
        structured_content = nlp_pipeline.analyze_text_structure(spec_content)
        classification = nlp_pipeline.classify_content_semantically(structured_content)
        
        assert classification["document_type"] == "specification"
    
    def test_extract_main_topics(self, nlp_pipeline, sample_text_content):
        """Test main topic extraction."""
        structured_content = nlp_pipeline.analyze_text_structure(sample_text_content)
        topics = nlp_pipeline._extract_main_topics(structured_content)
        
        assert isinstance(topics, list)
        assert len(topics) <= 10  # Should be limited to top 10
        
        # Should include titles and headings
        topic_text = " ".join(topics).lower()
        assert "システム仕様書" in topic_text or "概要" in topic_text
    
    def test_extract_technical_terms(self, nlp_pipeline):
        """Test technical term extraction."""
        tech_content = [
            TextContent(
                id="tech_1",
                text="このAPIはREST形式でHTTPSプロトコルを使用します。JSONデータを返します。",
                formatting=TextFormatting(),
                position=BoundingBox(0, 0, 300, 15),
                semantic_role=SemanticRole.BODY
            )
        ]
        
        structured_content = nlp_pipeline.analyze_text_structure(tech_content)
        terms = nlp_pipeline._extract_technical_terms(structured_content)
        
        assert isinstance(terms, list)
        # Should extract technical acronyms
        term_text = " ".join(terms)
        assert any(term in term_text for term in ["API", "REST", "HTTPS", "JSON"])
    
    def test_process_document_text_complete_pipeline(self, nlp_pipeline, sample_text_content):
        """Test complete document text processing pipeline."""
        results = nlp_pipeline.process_document_text(sample_text_content)
        
        # Check all expected components are present
        assert "structured_content" in results
        assert "keywords" in results
        assert "semantic_classification" in results
        assert "processing_stats" in results
        
        # Check processing stats
        stats = results["processing_stats"]
        assert stats["total_elements"] == len(sample_text_content)
        assert "titles_found" in stats
        assert "headings_found" in stats
        assert "keywords_extracted" in stats
    
    def test_is_title_pattern(self, nlp_pipeline):
        """Test title pattern detection."""
        # Mock spaCy doc for testing
        mock_doc = Mock()
        
        # Test positive cases
        assert nlp_pipeline._is_title_pattern(mock_doc, "システム仕様書")
        assert nlp_pipeline._is_title_pattern(mock_doc, "API設計ガイド")
        assert nlp_pipeline._is_title_pattern(mock_doc, "短いタイトル")
        
        # Test negative cases
        assert not nlp_pipeline._is_title_pattern(
            mock_doc, 
            "これは非常に長い文章で、タイトルではなく本文の一部として扱われるべきものです。" * 3
        )
    
    def test_is_heading_pattern(self, nlp_pipeline):
        """Test heading pattern detection."""
        mock_doc = Mock()
        
        # Test positive cases
        assert nlp_pipeline._is_heading_pattern(mock_doc, "1. 概要")
        assert nlp_pipeline._is_heading_pattern(mock_doc, "2.1 システム構成")
        assert nlp_pipeline._is_heading_pattern(mock_doc, "機能説明：詳細")
        
        # Test negative cases
        assert not nlp_pipeline._is_heading_pattern(mock_doc, "通常の文章です。")
    
    def test_is_caption_pattern(self, nlp_pipeline):
        """Test caption pattern detection."""
        mock_doc = Mock()
        
        # Test positive cases
        assert nlp_pipeline._is_caption_pattern(mock_doc, "図1: システム構成")
        assert nlp_pipeline._is_caption_pattern(mock_doc, "表2: パラメータ一覧")
        assert nlp_pipeline._is_caption_pattern(mock_doc, "Fig 3: Data Flow")
        
        # Test negative cases
        assert not nlp_pipeline._is_caption_pattern(mock_doc, "通常のテキストです")
    
    @patch('document_parser.ai.nlp_pipeline.spacy.load')
    def test_initialization_fallback_models(self, mock_spacy_load):
        """Test initialization with fallback models."""
        # Simulate Japanese model not available, English available
        mock_spacy_load.side_effect = [OSError(), Mock()]
        
        # Use a custom config that would trigger Japanese model attempt
        config = NLPConfig(model_name="ja_core_news_sm")
        pipeline = NLPPipeline(config)
        
        # Should try Japanese first, then English
        assert mock_spacy_load.call_count == 2
        mock_spacy_load.assert_any_call("ja_core_news_sm")
        mock_spacy_load.assert_any_call("en_core_web_sm")
    
    @patch('document_parser.ai.nlp_pipeline.spacy.load')
    @patch('document_parser.ai.nlp_pipeline.spacy.blank')
    def test_initialization_blank_model_fallback(self, mock_spacy_blank, mock_spacy_load):
        """Test initialization with blank model fallback."""
        # Simulate no models available
        mock_spacy_load.side_effect = OSError()
        
        # Create a proper mock for blank model
        mock_nlp = Mock()
        mock_nlp.pipe_names = []
        mock_nlp.add_pipe = Mock()
        mock_spacy_blank.return_value = mock_nlp
        
        pipeline = NLPPipeline()
        
        # Should fall back to blank model
        mock_spacy_blank.assert_called_once_with("ja")
        assert pipeline.nlp is not None
        # Should add sentencizer to blank model
        mock_nlp.add_pipe.assert_called_once_with("sentencizer")