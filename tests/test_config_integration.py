"""Integration tests for configuration system with other components."""

import json
import tempfile
import os
from pathlib import Path

import pytest

from document_parser.utils.config_loader import ConfigLoader
from document_parser.models.config import ExtractionConfig, FieldDefinition, FieldType, FallbackStrategy
from document_parser.ai.semantic_extractor import SemanticExtractor
from document_parser.models.analysis import SemanticInfo
from document_parser.utils.exceptions import ConfigurationError


class TestConfigIntegration:
    """Integration tests for configuration system."""
    
    def test_config_with_semantic_extractor(self):
        """Test that loaded configuration works with semantic extractor."""
        # Create a configuration
        config_data = {
            "target_fields": [
                {
                    "name": "document_title",
                    "type": "string",
                    "required": True,
                    "description": "The main title of the document",
                    "extraction_hints": ["title", "heading", "タイトル"]
                },
                {
                    "name": "document_purpose",
                    "type": "string",
                    "required": False,
                    "description": "The purpose of the document",
                    "extraction_hints": ["purpose", "objective", "目的"]
                }
            ],
            "confidence_threshold": 0.8,
            "fallback_strategy": "partial"
        }
        
        # Load configuration
        config = ConfigLoader.load_from_dict(config_data)
        
        # Verify configuration is properly loaded
        assert isinstance(config, ExtractionConfig)
        assert len(config.target_fields) == 2
        assert config.confidence_threshold == 0.8
        assert config.fallback_strategy == FallbackStrategy.PARTIAL
        
        # Create semantic extractor
        extractor = SemanticExtractor()
        
        # Create test semantic info
        semantic_info = SemanticInfo(
            document_title="Test Document",
            document_purpose="Testing purposes",
            document_summary="This is a test document"
        )
        
        # Apply configuration filtering
        filtered_info = extractor._apply_extraction_config(semantic_info, config)
        
        # Verify filtering worked correctly
        assert filtered_info.document_title == "Test Document"
        assert filtered_info.document_purpose == "Testing purposes"
        # Summary should not be included since it wasn't requested
        assert filtered_info.document_summary is None
    
    def test_config_file_with_multilingual_hints(self):
        """Test configuration file with multilingual extraction hints."""
        config_data = {
            "target_fields": [
                {
                    "name": "title",
                    "type": "string",
                    "required": True,
                    "description": "Document title in multiple languages",
                    "extraction_hints": [
                        "title", "heading", "タイトル", "标题", "titre", "título"
                    ]
                },
                {
                    "name": "author",
                    "type": "string",
                    "required": False,
                    "description": "Document author",
                    "extraction_hints": [
                        "author", "writer", "作者", "作成者", "auteur", "autor"
                    ]
                }
            ],
            "document_type": "international_document",
            "confidence_threshold": 0.75,
            "fallback_strategy": "partial"
        }
        
        # Save to temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            json.dump(config_data, f, ensure_ascii=False)
            temp_path = f.name
        
        try:
            # Load from file
            config = ConfigLoader.load_from_file(temp_path)
            
            # Verify multilingual hints are preserved
            title_field = next(f for f in config.target_fields if f.name == "title")
            assert "タイトル" in title_field.extraction_hints
            assert "标题" in title_field.extraction_hints
            assert "titre" in title_field.extraction_hints
            assert "título" in title_field.extraction_hints
            
            author_field = next(f for f in config.target_fields if f.name == "author")
            assert "作者" in author_field.extraction_hints
            assert "作成者" in author_field.extraction_hints
            assert "auteur" in author_field.extraction_hints
            assert "autor" in author_field.extraction_hints
            
        finally:
            os.unlink(temp_path)
    
    def test_config_validation_with_real_scenarios(self):
        """Test configuration validation with realistic scenarios."""
        # Technical specification config
        tech_spec_config = {
            "target_fields": [
                {
                    "name": "specification_title",
                    "type": "string",
                    "required": True,
                    "description": "Technical specification title",
                    "extraction_hints": ["specification", "spec", "title", "仕様書"]
                },
                {
                    "name": "requirements",
                    "type": "array",
                    "required": True,
                    "description": "List of requirements",
                    "extraction_hints": ["requirement", "req", "必要条件", "要件"]
                },
                {
                    "name": "parameters",
                    "type": "object",
                    "required": False,
                    "description": "Configuration parameters",
                    "extraction_hints": ["parameter", "config", "setting", "パラメータ"]
                }
            ],
            "document_type": "technical_specification",
            "confidence_threshold": 0.9,
            "fallback_strategy": "error"
        }
        
        config = ConfigLoader.load_from_dict(tech_spec_config)
        assert config.document_type == "technical_specification"
        assert config.confidence_threshold == 0.9
        assert config.fallback_strategy == FallbackStrategy.ERROR
        
        # Verify required fields validation passed (ERROR strategy requires at least one required field)
        required_fields = [f for f in config.target_fields if f.required]
        assert len(required_fields) >= 1
    
    def test_config_error_handling_integration(self):
        """Test configuration error handling in integration scenarios."""
        # Test invalid JSON structure
        invalid_configs = [
            # Missing required field
            {
                "document_type": "test"
                # Missing target_fields
            },
            # Invalid field type
            {
                "target_fields": [
                    {
                        "name": "test_field",
                        "type": "invalid_type",
                        "description": "Test field"
                    }
                ]
            },
            # Invalid confidence threshold
            {
                "target_fields": [
                    {
                        "name": "test_field",
                        "type": "string",
                        "description": "Test field"
                    }
                ],
                "confidence_threshold": 2.0
            }
        ]
        
        for i, invalid_config in enumerate(invalid_configs):
            with pytest.raises(ConfigurationError):
                ConfigLoader.load_from_dict(invalid_config, f"test_config_{i}")
    
    def test_config_sample_generation_and_loading(self):
        """Test that generated sample configurations can be loaded successfully."""
        with tempfile.NamedTemporaryFile(suffix='.json', delete=False) as f:
            temp_path = f.name
        
        try:
            # Generate sample config
            ConfigLoader.create_sample_config(temp_path)
            
            # Load the generated sample
            config = ConfigLoader.load_from_file(temp_path)
            
            # Verify it's a valid configuration
            assert isinstance(config, ExtractionConfig)
            assert len(config.target_fields) > 0
            
            # Verify sample contains expected multilingual hints
            title_field = next((f for f in config.target_fields if f.name == "document_title"), None)
            if title_field:
                assert any("タイトル" in hint for hint in title_field.extraction_hints)
            
            # Test that the sample config can be used with semantic extractor
            extractor = SemanticExtractor()
            semantic_info = SemanticInfo(
                document_title="Sample Document",
                document_purpose="Sample Purpose"
            )
            
            # This should not raise any errors
            filtered_info = extractor._apply_extraction_config(semantic_info, config)
            assert isinstance(filtered_info, SemanticInfo)
            
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def test_config_field_name_normalization(self):
        """Test that field names are properly normalized and validated."""
        # Test various valid field name formats
        valid_field_names = [
            "document_title",
            "document-title", 
            "documentTitle",
            "DOCUMENT_TITLE",
            "field123",
            "field_123_test"
        ]
        
        for field_name in valid_field_names:
            config_data = {
                "target_fields": [
                    {
                        "name": field_name,
                        "type": "string",
                        "description": f"Test field {field_name}"
                    }
                ]
            }
            
            config = ConfigLoader.load_from_dict(config_data)
            assert config.target_fields[0].name == field_name
        
        # Test invalid field names
        invalid_field_names = [
            "field name",  # space
            "field.name",  # dot
            "field@name",  # special character
            "",            # empty
            "field/name"   # slash
        ]
        
        for field_name in invalid_field_names:
            config_data = {
                "target_fields": [
                    {
                        "name": field_name,
                        "type": "string",
                        "description": "Test field"
                    }
                ]
            }
            
            with pytest.raises(ConfigurationError):
                ConfigLoader.load_from_dict(config_data)
    
    def test_config_extraction_hints_processing(self):
        """Test extraction hints processing and normalization."""
        config_data = {
            "target_fields": [
                {
                    "name": "test_field",
                    "type": "string",
                    "description": "Test field with various hints",
                    "extraction_hints": [
                        "  normal_hint  ",  # whitespace should be trimmed
                        "",               # empty should be filtered
                        "   ",            # whitespace-only should be filtered
                        "valid_hint",     # normal hint
                        "タイトル",        # unicode should be preserved
                        "  another_hint"  # leading whitespace should be trimmed
                    ]
                }
            ]
        }
        
        config = ConfigLoader.load_from_dict(config_data)
        hints = config.target_fields[0].extraction_hints
        
        # Verify processing
        assert "normal_hint" in hints
        assert "valid_hint" in hints
        assert "タイトル" in hints
        assert "another_hint" in hints
        
        # Verify empty and whitespace-only hints are filtered
        assert "" not in hints
        assert "   " not in hints
        
        # Verify no leading/trailing whitespace
        for hint in hints:
            assert hint == hint.strip()