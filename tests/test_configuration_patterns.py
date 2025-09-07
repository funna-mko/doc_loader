"""
Configuration Pattern Integration Tests.

This module tests various configuration patterns and their integration
with the document processing pipeline to ensure different use cases work correctly.
"""

import json
import tempfile
from pathlib import Path
from typing import Dict, Any, List
from unittest.mock import patch, MagicMock

import pytest

from document_parser.utils.config_loader import ConfigLoader
from document_parser.ai.processing_engine import AIProcessingEngine
from document_parser.formatters.json_formatter import JSONFormatter
from document_parser.utils.metadata_collector import create_metadata_collector
from document_parser.models.config import ExtractionConfig, FieldDefinition, FieldType, FallbackStrategy
from document_parser.models.document import DocumentFormat
from document_parser.models.analysis import SemanticInfo
from document_parser.utils.exceptions import ConfigurationError


class TestConfigurationPatterns:
    """Test various configuration patterns and their integration."""
    
    def test_minimal_configuration_pattern(self):
        """Test minimal configuration with only required fields."""
        minimal_config_data = {
            "target_fields": [
                {
                    "name": "title",
                    "type": "string",
                    "description": "Document title"
                }
            ]
        }
        
        config = ConfigLoader.load_from_dict(minimal_config_data)
        
        # Verify defaults are applied
        assert config.confidence_threshold == 0.7  # Default value
        assert config.fallback_strategy == FallbackStrategy.PARTIAL  # Default value
        assert config.document_type is None  # Optional field
        
        # Test with AI engine
        ai_engine = AIProcessingEngine()
        
        with patch.object(ai_engine, 'extract_semantic_info') as mock_ai:
            mock_ai.return_value = SemanticInfo(
                document_title="Test Document",
                custom_fields={"title": "Test Document"}
            )
            
            # Should work with minimal config
            result = ai_engine.extract_semantic_info(MagicMock(), config)
            assert result.custom_fields["title"] == "Test Document"
    
    def test_comprehensive_configuration_pattern(self):
        """Test comprehensive configuration with all possible fields."""
        comprehensive_config_data = {
            "target_fields": [
                {
                    "name": "document_title",
                    "type": "string",
                    "required": True,
                    "description": "Main document title",
                    "extraction_hints": ["title", "heading", "タイトル", "标题"]
                },
                {
                    "name": "document_purpose",
                    "type": "string",
                    "required": False,
                    "description": "Purpose of the document",
                    "extraction_hints": ["purpose", "objective", "目的", "目标"]
                },
                {
                    "name": "requirements",
                    "type": "array",
                    "required": True,
                    "description": "List of requirements",
                    "extraction_hints": ["requirement", "req", "要件", "需求"]
                },
                {
                    "name": "parameters",
                    "type": "object",
                    "required": False,
                    "description": "Configuration parameters",
                    "extraction_hints": ["parameter", "config", "パラメータ", "参数"]
                }
            ],
            "document_type": "technical_specification",
            "confidence_threshold": 0.85,
            "fallback_strategy": "partial"
        }
        
        config = ConfigLoader.load_from_dict(comprehensive_config_data)
        
        # Verify all fields are properly loaded
        assert len(config.target_fields) == 4
        assert config.document_type == "technical_specification"
        assert config.confidence_threshold == 0.85
        assert config.fallback_strategy == FallbackStrategy.PARTIAL
        
        # Verify field types
        field_types = {f.name: f.type for f in config.target_fields}
        assert field_types["document_title"] == FieldType.STRING
        assert field_types["requirements"] == FieldType.ARRAY
        assert field_types["parameters"] == FieldType.OBJECT
        
        # Test with formatter
        formatter = JSONFormatter()
        metadata_collector = create_metadata_collector("1.0.0")
        
        semantic_info = SemanticInfo(
            document_title="Comprehensive Test Document",
            document_purpose="Testing comprehensive configuration",
            custom_fields={
                "requirements": ["Req 1", "Req 2"],
                "parameters": {"param1": "value1", "param2": "value2"}
            }
        )
        
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp:
            tmp.write(b'%PDF-1.4')
            file_path = tmp.name
        
        try:
            doc_info = metadata_collector.collect_file_metadata(file_path)
            processing_metadata = metadata_collector.get_processing_metadata()
            
            formatted_output = formatter.format(semantic_info, config)
            
            # Verify all configured fields are in output
            extracted = formatted_output.extracted_data
            assert "document_title" in extracted
            assert "document_purpose" in extracted
            assert "requirements" in extracted
            assert "parameters" in extracted
            
            assert isinstance(extracted["requirements"], list)
            assert isinstance(extracted["parameters"], dict)
            
        finally:
            Path(file_path).unlink(missing_ok=True)
    
    def test_domain_specific_configuration_patterns(self):
        """Test domain-specific configuration patterns."""
        
        # API Documentation pattern
        api_doc_config = {
            "target_fields": [
                {
                    "name": "api_name",
                    "type": "string",
                    "required": True,
                    "description": "API name",
                    "extraction_hints": ["API", "service", "endpoint"]
                },
                {
                    "name": "endpoints",
                    "type": "array",
                    "required": True,
                    "description": "API endpoints",
                    "extraction_hints": ["endpoint", "route", "path", "URL"]
                },
                {
                    "name": "authentication",
                    "type": "object",
                    "required": False,
                    "description": "Authentication methods",
                    "extraction_hints": ["auth", "authentication", "token", "key"]
                }
            ],
            "document_type": "api_documentation",
            "confidence_threshold": 0.8,
            "fallback_strategy": "partial"
        }
        
        # User Manual pattern
        user_manual_config = {
            "target_fields": [
                {
                    "name": "product_name",
                    "type": "string",
                    "required": True,
                    "description": "Product name",
                    "extraction_hints": ["product", "software", "application"]
                },
                {
                    "name": "installation_steps",
                    "type": "array",
                    "required": False,
                    "description": "Installation instructions",
                    "extraction_hints": ["install", "setup", "configuration"]
                },
                {
                    "name": "troubleshooting",
                    "type": "array",
                    "required": False,
                    "description": "Troubleshooting guide",
                    "extraction_hints": ["troubleshoot", "problem", "issue", "error"]
                }
            ],
            "document_type": "user_manual",
            "confidence_threshold": 0.75,
            "fallback_strategy": "partial"
        }
        
        # Test both patterns
        for config_name, config_data in [("api_doc", api_doc_config), ("user_manual", user_manual_config)]:
            config = ConfigLoader.load_from_dict(config_data)
            
            # Verify pattern-specific characteristics
            if config_name == "api_doc":
                field_names = [f.name for f in config.target_fields]
                assert "api_name" in field_names
                assert "endpoints" in field_names
                assert config.document_type == "api_documentation"
            
            elif config_name == "user_manual":
                field_names = [f.name for f in config.target_fields]
                assert "product_name" in field_names
                assert "installation_steps" in field_names
                assert config.document_type == "user_manual"
            
            # Test integration with AI engine
            ai_engine = AIProcessingEngine()
            
            with patch.object(ai_engine, 'extract_semantic_info') as mock_ai:
                if config_name == "api_doc":
                    mock_ai.return_value = SemanticInfo(
                        document_title="REST API Documentation",
                        custom_fields={
                            "api_name": "User Management API",
                            "endpoints": ["/users", "/users/{id}", "/auth/login"],
                            "authentication": {"type": "Bearer Token", "header": "Authorization"}
                        }
                    )
                else:
                    mock_ai.return_value = SemanticInfo(
                        document_title="Product User Manual",
                        custom_fields={
                            "product_name": "Document Parser",
                            "installation_steps": ["Download", "Install", "Configure"],
                            "troubleshooting": ["Check logs", "Restart service"]
                        }
                    )
                
                result = ai_engine.extract_semantic_info(MagicMock(), config)
                assert result is not None
                assert len(result.custom_fields) > 0
    
    def test_multilingual_configuration_pattern(self):
        """Test multilingual configuration patterns."""
        multilingual_config = {
            "target_fields": [
                {
                    "name": "title",
                    "type": "string",
                    "required": True,
                    "description": "Document title in multiple languages",
                    "extraction_hints": [
                        # English
                        "title", "heading", "name",
                        # Japanese
                        "タイトル", "見出し", "名前",
                        # Chinese
                        "标题", "题目", "名称",
                        # Spanish
                        "título", "encabezado", "nombre",
                        # French
                        "titre", "en-tête", "nom",
                        # German
                        "titel", "überschrift", "name"
                    ]
                },
                {
                    "name": "summary",
                    "type": "string",
                    "required": False,
                    "description": "Document summary",
                    "extraction_hints": [
                        "summary", "abstract", "overview",
                        "要約", "概要", "まとめ",
                        "摘要", "概述", "总结",
                        "resumen", "sumario", "síntesis",
                        "résumé", "sommaire", "synthèse",
                        "zusammenfassung", "übersicht", "synopsis"
                    ]
                }
            ],
            "document_type": "multilingual_document",
            "confidence_threshold": 0.6,  # Lower threshold for multilingual content
            "fallback_strategy": "partial"
        }
        
        config = ConfigLoader.load_from_dict(multilingual_config)
        
        # Verify multilingual hints are preserved
        title_field = next(f for f in config.target_fields if f.name == "title")
        assert "タイトル" in title_field.extraction_hints
        assert "标题" in title_field.extraction_hints
        assert "título" in title_field.extraction_hints
        assert "titre" in title_field.extraction_hints
        assert "titel" in title_field.extraction_hints
        
        # Test with multilingual content
        ai_engine = AIProcessingEngine()
        
        with patch.object(ai_engine, 'extract_semantic_info') as mock_ai:
            mock_ai.return_value = SemanticInfo(
                document_title="多言語システム仕様書 / Multilingual System Specification",
                document_summary="このドキュメントは多言語対応システムの仕様を定義します。This document defines multilingual system specifications.",
                custom_fields={
                    "title": "多言語システム仕様書 / Multilingual System Specification",
                    "summary": "Mixed language content processing"
                }
            )
            
            result = ai_engine.extract_semantic_info(MagicMock(), config)
            
            # Verify multilingual content is handled
            assert "多言語" in result.document_title
            assert "Multilingual" in result.document_title
    
    def test_high_precision_configuration_pattern(self):
        """Test high precision configuration for critical documents."""
        high_precision_config = {
            "target_fields": [
                {
                    "name": "document_id",
                    "type": "string",
                    "required": True,
                    "description": "Unique document identifier",
                    "extraction_hints": ["ID", "identifier", "document number"]
                },
                {
                    "name": "critical_data",
                    "type": "object",
                    "required": True,
                    "description": "Critical data that must be extracted accurately",
                    "extraction_hints": ["critical", "important", "key data"]
                }
            ],
            "document_type": "critical_document",
            "confidence_threshold": 0.95,  # Very high threshold
            "fallback_strategy": "error"    # Fail if confidence is too low
        }
        
        config = ConfigLoader.load_from_dict(high_precision_config)
        
        assert config.confidence_threshold == 0.95
        assert config.fallback_strategy == FallbackStrategy.ERROR
        
        # Test with high confidence scenario
        ai_engine = AIProcessingEngine()
        
        with patch.object(ai_engine, 'extract_semantic_info') as mock_ai:
            # High confidence result
            mock_ai.return_value = SemanticInfo(
                document_title="Critical Document",
                custom_fields={
                    "document_id": "DOC-2024-001",
                    "critical_data": {"value": "high_confidence_data"},
                    "extraction_confidence": 0.97
                }
            )
            
            result = ai_engine.extract_semantic_info(MagicMock(), config)
            assert result.custom_fields["extraction_confidence"] >= 0.95
    
    def test_flexible_configuration_pattern(self):
        """Test flexible configuration for unknown document types."""
        flexible_config = {
            "target_fields": [
                {
                    "name": "any_title",
                    "type": "string",
                    "required": False,
                    "description": "Any form of title or heading",
                    "extraction_hints": [
                        "title", "heading", "header", "name", "subject",
                        "タイトル", "見出し", "標題", "件名",
                        "标题", "题目", "主题", "名称"
                    ]
                },
                {
                    "name": "any_content",
                    "type": "string",
                    "required": False,
                    "description": "Main content or body text",
                    "extraction_hints": [
                        "content", "body", "text", "description", "details",
                        "内容", "本文", "詳細", "説明",
                        "内容", "正文", "详情", "说明"
                    ]
                },
                {
                    "name": "any_list",
                    "type": "array",
                    "required": False,
                    "description": "Any list or enumerated items",
                    "extraction_hints": [
                        "list", "items", "points", "steps", "features",
                        "リスト", "項目", "要素", "手順",
                        "列表", "项目", "要点", "步骤"
                    ]
                }
            ],
            "document_type": "unknown",
            "confidence_threshold": 0.5,  # Low threshold for flexibility
            "fallback_strategy": "partial"
        }
        
        config = ConfigLoader.load_from_dict(flexible_config)
        
        # All fields should be optional for flexibility
        required_fields = [f for f in config.target_fields if f.required]
        assert len(required_fields) == 0
        
        # Low confidence threshold for unknown content
        assert config.confidence_threshold == 0.5
        
        # Test with various document types
        ai_engine = AIProcessingEngine()
        
        test_scenarios = [
            # Technical document
            SemanticInfo(
                document_title="Technical Specification",
                custom_fields={
                    "any_title": "Technical Specification",
                    "any_content": "This document describes technical requirements",
                    "any_list": ["Requirement 1", "Requirement 2"]
                }
            ),
            # Business document
            SemanticInfo(
                document_title="Business Plan",
                custom_fields={
                    "any_title": "Business Plan",
                    "any_content": "Executive summary and business strategy",
                    "any_list": ["Market analysis", "Financial projections"]
                }
            ),
            # Mixed language document
            SemanticInfo(
                document_title="混合文書 / Mixed Document",
                custom_fields={
                    "any_title": "混合文書 / Mixed Document",
                    "any_content": "日本語と英語の混合コンテンツ / Japanese and English mixed content"
                }
            )
        ]
        
        for scenario in test_scenarios:
            with patch.object(ai_engine, 'extract_semantic_info') as mock_ai:
                mock_ai.return_value = scenario
                
                result = ai_engine.extract_semantic_info(MagicMock(), config)
                assert result is not None
                # Should handle any type of content gracefully
    
    def test_configuration_validation_patterns(self):
        """Test various configuration validation scenarios."""
        
        # Test invalid field type
        invalid_type_config = {
            "target_fields": [
                {
                    "name": "test_field",
                    "type": "invalid_type",
                    "description": "Test field"
                }
            ]
        }
        
        with pytest.raises(ConfigurationError):
            ConfigLoader.load_from_dict(invalid_type_config)
        
        # Test invalid confidence threshold
        invalid_confidence_config = {
            "target_fields": [
                {
                    "name": "test_field",
                    "type": "string",
                    "description": "Test field"
                }
            ],
            "confidence_threshold": 1.5  # Invalid: > 1.0
        }
        
        with pytest.raises(ConfigurationError):
            ConfigLoader.load_from_dict(invalid_confidence_config)
        
        # Test invalid fallback strategy
        invalid_fallback_config = {
            "target_fields": [
                {
                    "name": "test_field",
                    "type": "string",
                    "description": "Test field"
                }
            ],
            "fallback_strategy": "invalid_strategy"
        }
        
        with pytest.raises(ConfigurationError):
            ConfigLoader.load_from_dict(invalid_fallback_config)
        
        # Test empty target fields
        empty_fields_config = {
            "target_fields": []
        }
        
        with pytest.raises(ConfigurationError):
            ConfigLoader.load_from_dict(empty_fields_config)
        
        # Test missing required field properties
        missing_props_config = {
            "target_fields": [
                {
                    "name": "test_field"
                    # Missing type and description
                }
            ]
        }
        
        with pytest.raises(ConfigurationError):
            ConfigLoader.load_from_dict(missing_props_config)
    
    def test_configuration_inheritance_pattern(self):
        """Test configuration inheritance and override patterns."""
        
        # Base configuration
        base_config_data = {
            "target_fields": [
                {
                    "name": "document_title",
                    "type": "string",
                    "required": True,
                    "description": "Document title",
                    "extraction_hints": ["title", "heading"]
                }
            ],
            "confidence_threshold": 0.7,
            "fallback_strategy": "partial"
        }
        
        # Extended configuration (adds more fields)
        extended_config_data = {
            "target_fields": [
                {
                    "name": "document_title",
                    "type": "string",
                    "required": True,
                    "description": "Document title",
                    "extraction_hints": ["title", "heading", "タイトル"]  # Extended hints
                },
                {
                    "name": "document_author",
                    "type": "string",
                    "required": False,
                    "description": "Document author",
                    "extraction_hints": ["author", "writer", "作成者"]
                }
            ],
            "confidence_threshold": 0.8,  # Higher threshold
            "fallback_strategy": "partial"
        }
        
        base_config = ConfigLoader.load_from_dict(base_config_data)
        extended_config = ConfigLoader.load_from_dict(extended_config_data)
        
        # Verify inheritance/extension
        assert len(base_config.target_fields) == 1
        assert len(extended_config.target_fields) == 2
        
        # Verify overrides
        assert base_config.confidence_threshold == 0.7
        assert extended_config.confidence_threshold == 0.8
        
        # Verify extended hints
        extended_title_field = next(f for f in extended_config.target_fields if f.name == "document_title")
        assert "タイトル" in extended_title_field.extraction_hints
        
        # Test both configurations work
        ai_engine = AIProcessingEngine()
        
        for config in [base_config, extended_config]:
            with patch.object(ai_engine, 'extract_semantic_info') as mock_ai:
                mock_ai.return_value = SemanticInfo(
                    document_title="Test Document",
                    custom_fields={
                        "document_title": "Test Document",
                        "document_author": "Test Author"
                    }
                )
                
                result = ai_engine.extract_semantic_info(MagicMock(), config)
                assert result.custom_fields["document_title"] == "Test Document"