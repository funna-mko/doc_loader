"""Tests for configuration loading and validation."""

import json
import pytest
import tempfile
import os
from pathlib import Path

from document_parser.utils.config_loader import ConfigLoader, load_extraction_config
from document_parser.models.config import ExtractionConfig, FieldDefinition, FieldType, FallbackStrategy
from document_parser.utils.exceptions import ConfigurationError


class TestConfigLoader:
    """Test cases for ConfigLoader class."""
    
    def test_load_valid_config_from_dict(self):
        """Test loading valid configuration from dictionary."""
        config_data = {
            "target_fields": [
                {
                    "name": "title",
                    "type": "string",
                    "required": True,
                    "description": "Document title",
                    "extraction_hints": ["title", "heading"]
                }
            ],
            "document_type": "report",
            "confidence_threshold": 0.8,
            "fallback_strategy": "partial"
        }
        
        config = ConfigLoader.load_from_dict(config_data)
        
        assert isinstance(config, ExtractionConfig)
        assert len(config.target_fields) == 1
        assert config.target_fields[0].name == "title"
        assert config.target_fields[0].type == FieldType.STRING
        assert config.target_fields[0].required is True
        assert config.document_type == "report"
        assert config.confidence_threshold == 0.8
        assert config.fallback_strategy == FallbackStrategy.PARTIAL
    
    def test_load_minimal_config(self):
        """Test loading minimal valid configuration."""
        config_data = {
            "target_fields": [
                {
                    "name": "content",
                    "type": "string",
                    "description": "Main content"
                }
            ]
        }
        
        config = ConfigLoader.load_from_dict(config_data)
        
        assert len(config.target_fields) == 1
        assert config.target_fields[0].required is False  # default
        assert config.target_fields[0].extraction_hints == []  # default
        assert config.confidence_threshold == 0.7  # default
        assert config.fallback_strategy == FallbackStrategy.PARTIAL  # default
    
    def test_load_config_with_all_field_types(self):
        """Test loading configuration with all supported field types."""
        config_data = {
            "target_fields": [
                {
                    "name": "title",
                    "type": "string",
                    "description": "String field"
                },
                {
                    "name": "count",
                    "type": "number",
                    "description": "Number field"
                },
                {
                    "name": "items",
                    "type": "array",
                    "description": "Array field"
                },
                {
                    "name": "metadata",
                    "type": "object",
                    "description": "Object field"
                }
            ]
        }
        
        config = ConfigLoader.load_from_dict(config_data)
        
        assert len(config.target_fields) == 4
        field_types = [field.type for field in config.target_fields]
        assert FieldType.STRING in field_types
        assert FieldType.NUMBER in field_types
        assert FieldType.ARRAY in field_types
        assert FieldType.OBJECT in field_types
    
    def test_load_config_from_file(self):
        """Test loading configuration from JSON file."""
        config_data = {
            "target_fields": [
                {
                    "name": "test_field",
                    "type": "string",
                    "description": "Test field"
                }
            ]
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(config_data, f)
            temp_path = f.name
        
        try:
            config = ConfigLoader.load_from_file(temp_path)
            assert isinstance(config, ExtractionConfig)
            assert len(config.target_fields) == 1
            assert config.target_fields[0].name == "test_field"
        finally:
            os.unlink(temp_path)
    
    def test_load_config_file_not_found(self):
        """Test error handling when configuration file doesn't exist."""
        with pytest.raises(ConfigurationError, match="Configuration file not found"):
            ConfigLoader.load_from_file("nonexistent_file.json")
    
    def test_load_config_invalid_json(self):
        """Test error handling for invalid JSON."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            f.write('{"invalid": json}')  # Invalid JSON
            temp_path = f.name
        
        try:
            with pytest.raises(ConfigurationError, match="Invalid JSON"):
                ConfigLoader.load_from_file(temp_path)
        finally:
            os.unlink(temp_path)
    
    def test_load_config_missing_required_fields(self):
        """Test validation of missing required fields."""
        # Missing target_fields
        with pytest.raises(ConfigurationError, match="Field required"):
            ConfigLoader.load_from_dict({})
        
        # Missing name in field definition
        config_data = {
            "target_fields": [
                {
                    "type": "string",
                    "description": "Field without name"
                }
            ]
        }
        with pytest.raises(ConfigurationError, match="missing required 'name' field"):
            ConfigLoader.load_from_dict(config_data)
        
        # Missing type in field definition
        config_data = {
            "target_fields": [
                {
                    "name": "field1",
                    "description": "Field without type"
                }
            ]
        }
        with pytest.raises(ConfigurationError, match="missing required 'type' field"):
            ConfigLoader.load_from_dict(config_data)
        
        # Missing description in field definition
        config_data = {
            "target_fields": [
                {
                    "name": "field1",
                    "type": "string"
                }
            ]
        }
        with pytest.raises(ConfigurationError, match="missing required 'description' field"):
            ConfigLoader.load_from_dict(config_data)
    
    def test_load_config_invalid_field_type(self):
        """Test validation of invalid field types."""
        config_data = {
            "target_fields": [
                {
                    "name": "field1",
                    "type": "invalid_type",
                    "description": "Field with invalid type"
                }
            ]
        }
        
        with pytest.raises(ConfigurationError, match="Invalid field type 'invalid_type'"):
            ConfigLoader.load_from_dict(config_data)
    
    def test_load_config_duplicate_field_names(self):
        """Test validation of duplicate field names."""
        config_data = {
            "target_fields": [
                {
                    "name": "duplicate",
                    "type": "string",
                    "description": "First field"
                },
                {
                    "name": "duplicate",
                    "type": "number",
                    "description": "Second field with same name"
                }
            ]
        }
        
        with pytest.raises(ConfigurationError, match="Field names must be unique"):
            ConfigLoader.load_from_dict(config_data)
    
    def test_load_config_invalid_confidence_threshold(self):
        """Test validation of confidence threshold range."""
        # Too low
        config_data = {
            "target_fields": [
                {
                    "name": "field1",
                    "type": "string",
                    "description": "Test field"
                }
            ],
            "confidence_threshold": -0.1
        }
        
        with pytest.raises(ConfigurationError):
            ConfigLoader.load_from_dict(config_data)
        
        # Too high
        config_data["confidence_threshold"] = 1.1
        with pytest.raises(ConfigurationError):
            ConfigLoader.load_from_dict(config_data)
    
    def test_load_config_invalid_fallback_strategy(self):
        """Test validation of fallback strategy."""
        config_data = {
            "target_fields": [
                {
                    "name": "field1",
                    "type": "string",
                    "description": "Test field"
                }
            ],
            "fallback_strategy": "invalid_strategy"
        }
        
        with pytest.raises(ConfigurationError):
            ConfigLoader.load_from_dict(config_data)
    
    def test_load_config_error_strategy_validation(self):
        """Test validation rule for ERROR fallback strategy."""
        # ERROR strategy without required fields should fail
        config_data = {
            "target_fields": [
                {
                    "name": "field1",
                    "type": "string",
                    "required": False,
                    "description": "Optional field"
                }
            ],
            "fallback_strategy": "error"
        }
        
        with pytest.raises(ConfigurationError, match="at least one field must be required"):
            ConfigLoader.load_from_dict(config_data)
        
        # ERROR strategy with at least one required field should pass
        config_data["target_fields"][0]["required"] = True
        config = ConfigLoader.load_from_dict(config_data)
        assert config.fallback_strategy == FallbackStrategy.ERROR
    
    def test_validate_config_file(self):
        """Test configuration file validation."""
        # Valid config
        config_data = {
            "target_fields": [
                {
                    "name": "test_field",
                    "type": "string",
                    "description": "Test field"
                }
            ]
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(config_data, f)
            temp_path = f.name
        
        try:
            is_valid, error_msg = ConfigLoader.validate_config_file(temp_path)
            assert is_valid is True
            assert error_msg is None
        finally:
            os.unlink(temp_path)
        
        # Invalid config
        is_valid, error_msg = ConfigLoader.validate_config_file("nonexistent.json")
        assert is_valid is False
        assert error_msg is not None
    
    def test_create_sample_config(self):
        """Test sample configuration creation."""
        with tempfile.NamedTemporaryFile(suffix='.json', delete=False) as f:
            temp_path = f.name
        
        try:
            ConfigLoader.create_sample_config(temp_path)
            
            # Verify file was created and is valid
            assert os.path.exists(temp_path)
            
            # Load and validate the sample config
            config = ConfigLoader.load_from_file(temp_path)
            assert isinstance(config, ExtractionConfig)
            assert len(config.target_fields) > 0
            
            # Verify sample contains expected fields
            field_names = [field.name for field in config.target_fields]
            assert "document_title" in field_names
            
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def test_field_name_validation(self):
        """Test field name format validation."""
        # Valid names
        valid_names = ["field1", "field_name", "field-name", "field123", "FIELD"]
        for name in valid_names:
            config_data = {
                "target_fields": [
                    {
                        "name": name,
                        "type": "string",
                        "description": "Test field"
                    }
                ]
            }
            config = ConfigLoader.load_from_dict(config_data)
            assert config.target_fields[0].name == name
        
        # Invalid names
        invalid_names = ["field name", "field.name", "field@name", "field/name", ""]
        for name in invalid_names:
            config_data = {
                "target_fields": [
                    {
                        "name": name,
                        "type": "string",
                        "description": "Test field"
                    }
                ]
            }
            with pytest.raises(ConfigurationError):
                ConfigLoader.load_from_dict(config_data)
    
    def test_extraction_hints_processing(self):
        """Test extraction hints processing."""
        config_data = {
            "target_fields": [
                {
                    "name": "field1",
                    "type": "string",
                    "description": "Test field",
                    "extraction_hints": ["  hint1  ", "", "hint2", "   "]
                }
            ]
        }
        
        config = ConfigLoader.load_from_dict(config_data)
        
        # Empty and whitespace-only hints should be filtered out
        assert config.target_fields[0].extraction_hints == ["hint1", "hint2"]
    
    def test_convenience_function(self):
        """Test the convenience function load_extraction_config."""
        config_data = {
            "target_fields": [
                {
                    "name": "test_field",
                    "type": "string",
                    "description": "Test field"
                }
            ]
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(config_data, f)
            temp_path = f.name
        
        try:
            config = load_extraction_config(temp_path)
            assert isinstance(config, ExtractionConfig)
            assert len(config.target_fields) == 1
        finally:
            os.unlink(temp_path)


class TestConfigIntegration:
    """Integration tests for configuration system."""
    
    def test_complex_config_scenario(self):
        """Test a complex configuration scenario."""
        config_data = {
            "target_fields": [
                {
                    "name": "document_title",
                    "type": "string",
                    "required": True,
                    "description": "Main document title",
                    "extraction_hints": ["title", "heading", "タイトル"]
                },
                {
                    "name": "sections",
                    "type": "array",
                    "required": False,
                    "description": "Document sections",
                    "extraction_hints": ["section", "chapter", "セクション"]
                },
                {
                    "name": "metadata",
                    "type": "object",
                    "required": False,
                    "description": "Document metadata",
                    "extraction_hints": ["meta", "info", "メタデータ"]
                },
                {
                    "name": "page_count",
                    "type": "number",
                    "required": False,
                    "description": "Number of pages",
                    "extraction_hints": ["pages", "page count", "ページ数"]
                }
            ],
            "document_type": "technical_manual",
            "confidence_threshold": 0.85,
            "fallback_strategy": "partial"
        }
        
        config = ConfigLoader.load_from_dict(config_data)
        
        # Verify all fields are properly loaded
        assert len(config.target_fields) == 4
        assert config.document_type == "technical_manual"
        assert config.confidence_threshold == 0.85
        assert config.fallback_strategy == FallbackStrategy.PARTIAL
        
        # Verify field details
        title_field = next(f for f in config.target_fields if f.name == "document_title")
        assert title_field.required is True
        assert title_field.type == FieldType.STRING
        assert "タイトル" in title_field.extraction_hints
        
        sections_field = next(f for f in config.target_fields if f.name == "sections")
        assert sections_field.type == FieldType.ARRAY
        
        metadata_field = next(f for f in config.target_fields if f.name == "metadata")
        assert metadata_field.type == FieldType.OBJECT
        
        page_count_field = next(f for f in config.target_fields if f.name == "page_count")
        assert page_count_field.type == FieldType.NUMBER