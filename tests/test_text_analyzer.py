"""Tests for the text analyzer module."""

import pytest
from unittest.mock import Mock, patch

from document_parser.ai.text_analyzer import TextAnalyzer, TextAnalysisConfig
from document_parser.models.document import (
    TextContent, TextFormatting, BoundingBox, SemanticRole
)
from document_parser.models.analysis import SemanticInfo, ParameterInfo


class TestTextAnalyzer:
    """Test cases for text analyzer."""
    
    @pytest.fixture
    def text_analyzer(self):
        """Create text analyzer for testing."""
        return TextAnalyzer()
    
    @pytest.fixture
    def sample_text_content(self):
        """Create sample text content for testing."""
        return [
            TextContent(
                id="text_1",
                text="API設計仕様書",
                formatting=TextFormatting(font_size=20, is_bold=True),
                position=BoundingBox(0, 0, 150, 25),
                semantic_role=SemanticRole.BODY
            ),
            TextContent(
                id="text_2",
                text="目的：このドキュメントはAPIの設計仕様を定義します。",
                formatting=TextFormatting(font_size=12),
                position=BoundingBox(0, 30, 300, 15),
                semantic_role=SemanticRole.BODY
            ),
            TextContent(
                id="text_3",
                text="機能一覧：\n- ユーザー認証機能\n- データ取得機能\n- ファイルアップロード機能",
                formatting=TextFormatting(font_size=12),
                position=BoundingBox(0, 50, 250, 60),
                semantic_role=SemanticRole.BODY
            ),
            TextContent(
                id="text_4",
                text="パラメータ名 | 型 | 説明\nuser_id | string | ユーザーID\npassword | string | パスワード",
                formatting=TextFormatting(font_size=10),
                position=BoundingBox(0, 120, 300, 40),
                semantic_role=SemanticRole.BODY
            )
        ]
    
    def test_text_analyzer_initialization(self):
        """Test text analyzer initialization."""
        analyzer = TextAnalyzer()
        assert analyzer.config is not None
        assert analyzer.nlp_pipeline is not None
    
    def test_text_analyzer_with_custom_config(self):
        """Test text analyzer with custom configuration."""
        config = TextAnalysisConfig(
            min_title_confidence=0.9,
            enable_japanese_analysis=False
        )
        analyzer = TextAnalyzer(config)
        assert analyzer.config.min_title_confidence == 0.9
        assert analyzer.config.enable_japanese_analysis is False
    
    def test_extract_document_title(self, text_analyzer, sample_text_content):
        """Test document title extraction."""
        title = text_analyzer.extract_document_title(sample_text_content)
        
        assert title is not None
        assert "API設計仕様書" in title
    
    def test_extract_document_title_no_title(self, text_analyzer):
        """Test document title extraction when no clear title exists."""
        content_without_title = [
            TextContent(
                id="text_1",
                text="これは普通の文章です。特にタイトルらしい要素はありません。",
                formatting=TextFormatting(font_size=12),
                position=BoundingBox(0, 0, 300, 15),
                semantic_role=SemanticRole.BODY
            )
        ]
        
        title = text_analyzer.extract_document_title(content_without_title)
        # Should return None or the text itself as fallback
        assert title is None or isinstance(title, str)
    
    def test_extract_document_purpose(self, text_analyzer, sample_text_content):
        """Test document purpose extraction."""
        purpose = text_analyzer.extract_document_purpose(sample_text_content)
        
        assert purpose is not None
        assert "APIの設計仕様を定義" in purpose
    
    def test_extract_document_purpose_various_patterns(self, text_analyzer):
        """Test document purpose extraction with various patterns."""
        test_cases = [
            "目的：システムの動作を説明する",
            "概要：このマニュアルは操作手順を示します",
            "Purpose: To define the API specifications",
            "この文書はシステム設計の詳細を記述します"
        ]
        
        for test_text in test_cases:
            content = [
                TextContent(
                    id="test_1",
                    text=test_text,
                    formatting=TextFormatting(),
                    position=BoundingBox(0, 0, 300, 15),
                    semantic_role=SemanticRole.BODY
                )
            ]
            
            purpose = text_analyzer.extract_document_purpose(content)
            assert purpose is not None
            assert len(purpose) > 5  # Should extract meaningful content
    
    def test_extract_functional_overview(self, text_analyzer, sample_text_content):
        """Test functional overview extraction."""
        overview = text_analyzer.extract_functional_overview(sample_text_content)
        
        assert isinstance(overview, list)
        assert len(overview) > 0
        
        # Should contain function-related items
        overview_text = " ".join(overview)
        assert any(keyword in overview_text for keyword in ["機能", "認証", "取得", "アップロード"])
    
    def test_extract_parameters(self, text_analyzer, sample_text_content):
        """Test parameter extraction."""
        parameters = text_analyzer.extract_parameters(sample_text_content)
        
        assert isinstance(parameters, list)
        assert len(parameters) > 0
        
        # Check parameter structure
        for param in parameters:
            assert isinstance(param, ParameterInfo)
            assert param.name is not None
            assert param.type is not None
            assert param.source is not None
        
        # Should extract user_id and password from the table
        param_names = [p.name for p in parameters]
        assert "user_id" in param_names
        assert "password" in param_names
    
    def test_find_parameter_patterns_table_format(self, text_analyzer):
        """Test parameter pattern detection in table format."""
        table_text = """
        パラメータ名 | 型 | 説明
        api_key | string | APIキー
        timeout | number | タイムアウト値
        """
        
        element = TextContent(
            id="table_1",
            text=table_text,
            formatting=TextFormatting(),
            position=BoundingBox(0, 0, 300, 60),
            semantic_role=SemanticRole.BODY
        )
        
        patterns = text_analyzer._find_parameter_patterns(element)
        
        assert len(patterns) >= 2
        param_names = [p["name"] for p in patterns]
        assert "api_key" in param_names
        assert "timeout" in param_names
    
    def test_find_parameter_patterns_colon_format(self, text_analyzer):
        """Test parameter pattern detection in colon format."""
        colon_text = """
        host: サーバーのホスト名 (string)
        port: ポート番号 デフォルト: 8080
        debug: デバッグモード (boolean)
        """
        
        element = TextContent(
            id="colon_1",
            text=colon_text,
            formatting=TextFormatting(),
            position=BoundingBox(0, 0, 300, 60),
            semantic_role=SemanticRole.BODY
        )
        
        patterns = text_analyzer._find_parameter_patterns(element)
        
        assert len(patterns) >= 3
        
        # Check specific extractions
        host_param = next((p for p in patterns if p["name"] == "host"), None)
        assert host_param is not None
        assert host_param["type"] == "string"
        
        port_param = next((p for p in patterns if p["name"] == "port"), None)
        assert port_param is not None
        assert port_param["default_value"] == "8080"
    
    def test_find_parameter_patterns_bullet_format(self, text_analyzer):
        """Test parameter pattern detection in bullet format."""
        bullet_text = """
        設定項目：
        • database_url: データベース接続URL
        • max_connections: 最大接続数
        - retry_count: リトライ回数
        * log_level: ログレベル
        """
        
        element = TextContent(
            id="bullet_1",
            text=bullet_text,
            formatting=TextFormatting(),
            position=BoundingBox(0, 0, 300, 80),
            semantic_role=SemanticRole.BODY
        )
        
        patterns = text_analyzer._find_parameter_patterns(element)
        
        assert len(patterns) >= 4
        param_names = [p["name"] for p in patterns]
        assert "database_url" in param_names
        assert "max_connections" in param_names
        assert "retry_count" in param_names
        assert "log_level" in param_names
    
    def test_is_likely_title(self, text_analyzer):
        """Test title likelihood detection."""
        # Positive cases
        title_element = TextContent(
            id="title_1",
            text="システム設計書",
            formatting=TextFormatting(font_size=20, is_bold=True),
            position=BoundingBox(0, 0, 120, 25),
            semantic_role=SemanticRole.BODY
        )
        assert text_analyzer._is_likely_title(title_element)
        
        spec_element = TextContent(
            id="spec_1",
            text="API Specification Manual",
            formatting=TextFormatting(is_bold=True),
            position=BoundingBox(0, 0, 200, 20),
            semantic_role=SemanticRole.BODY
        )
        assert text_analyzer._is_likely_title(spec_element)
        
        # Negative case
        body_element = TextContent(
            id="body_1",
            text="これは通常の本文テキストです。特別な書式設定はありません。",
            formatting=TextFormatting(font_size=12),
            position=BoundingBox(0, 0, 300, 15),
            semantic_role=SemanticRole.BODY
        )
        assert not text_analyzer._is_likely_title(body_element)
    
    def test_analyze_document_structure(self, text_analyzer, sample_text_content):
        """Test document structure analysis."""
        structure = text_analyzer.analyze_document_structure(sample_text_content)
        
        assert "total_elements" in structure
        assert "element_distribution" in structure
        assert "document_type" in structure
        assert "complexity_score" in structure
        assert "readability_score" in structure
        assert "keyword_density" in structure
        
        assert structure["total_elements"] == len(sample_text_content)
        assert isinstance(structure["complexity_score"], float)
        assert isinstance(structure["readability_score"], float)
        assert 0.0 <= structure["complexity_score"] <= 1.0
        assert 0.0 <= structure["readability_score"] <= 1.0
    
    def test_calculate_complexity_score(self, text_analyzer):
        """Test complexity score calculation."""
        # Mock NLP results with varying complexity
        simple_results = {
            "semantic_classification": {
                "technical_terms": ["API"],
                "main_topics": ["概要"]
            },
            "keywords": [{"text": "システム", "confidence": 0.8}]
        }
        
        complex_results = {
            "semantic_classification": {
                "technical_terms": ["API", "REST", "JSON", "HTTP", "SSL", "OAuth"],
                "main_topics": ["認証", "セキュリティ", "プロトコル"]
            },
            "keywords": [{"text": f"keyword_{i}", "confidence": 0.8} for i in range(20)]
        }
        
        simple_score = text_analyzer._calculate_complexity_score(simple_results)
        complex_score = text_analyzer._calculate_complexity_score(complex_results)
        
        assert simple_score < complex_score
        assert 0.0 <= simple_score <= 1.0
        assert 0.0 <= complex_score <= 1.0
    
    def test_calculate_readability_score(self, text_analyzer):
        """Test readability score calculation."""
        # Short, well-structured text
        short_content = [
            TextContent(
                id="short_1",
                text="短い文章",
                formatting=TextFormatting(),
                position=BoundingBox(0, 0, 50, 15),
                semantic_role=SemanticRole.BODY
            )
        ]
        
        # Long, complex text
        long_content = [
            TextContent(
                id="long_1",
                text="これは非常に長い文章で、" * 20,
                formatting=TextFormatting(),
                position=BoundingBox(0, 0, 500, 15),
                semantic_role=SemanticRole.BODY
            )
        ]
        
        short_score = text_analyzer._calculate_readability_score(short_content)
        long_score = text_analyzer._calculate_readability_score(long_content)
        
        assert short_score > long_score
        assert 0.0 <= short_score <= 1.0
        assert 0.0 <= long_score <= 1.0
    
    def test_extract_semantic_information_complete(self, text_analyzer, sample_text_content):
        """Test complete semantic information extraction."""
        semantic_info = text_analyzer.extract_semantic_information(sample_text_content)
        
        assert isinstance(semantic_info, SemanticInfo)
        assert semantic_info.document_title is not None
        assert semantic_info.document_purpose is not None
        assert semantic_info.functional_overview is not None
        assert semantic_info.parameters is not None
        assert isinstance(semantic_info.custom_fields, dict)
        
        # Check that summary is generated
        if semantic_info.document_summary:
            assert len(semantic_info.document_summary) > 10
    
    @patch('document_parser.ai.text_analyzer.TextAnalyzer.extract_document_title')
    @patch('document_parser.ai.text_analyzer.TextAnalyzer.extract_document_purpose')
    def test_extract_semantic_information_partial_results(
        self, mock_purpose, mock_title, text_analyzer, sample_text_content
    ):
        """Test semantic information extraction with partial results."""
        # Mock some methods to return None
        mock_title.return_value = None
        mock_purpose.return_value = None
        
        semantic_info = text_analyzer.extract_semantic_information(sample_text_content)
        
        assert isinstance(semantic_info, SemanticInfo)
        assert semantic_info.document_title is None
        assert semantic_info.document_purpose is None
        # Other fields should still be extracted
        assert semantic_info.functional_overview is not None
        assert semantic_info.parameters is not None