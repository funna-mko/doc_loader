"""Configuration loading and validation utilities."""

import json
import os
from pathlib import Path
from typing import Dict, Any, Optional

from pydantic import ValidationError

from ..models.config import ExtractionConfig, FieldDefinition, FieldType, FallbackStrategy
from .exceptions import ConfigurationError


class ConfigLoader:
    """Loads and validates extraction configuration from JSON files."""
    
    @staticmethod
    def load_from_file(config_path: str) -> ExtractionConfig:
        """
        Load extraction configuration from a JSON file.
        
        Args:
            config_path: Path to the JSON configuration file
            
        Returns:
            Validated ExtractionConfig instance
            
        Raises:
            ConfigurationError: If file cannot be read or configuration is invalid
        """
        try:
            # Validate file exists and is readable
            path = Path(config_path)
            if not path.exists():
                raise ConfigurationError(f"Configuration file not found: {config_path}")
            
            if not path.is_file():
                raise ConfigurationError(f"Configuration path is not a file: {config_path}")
            
            # Read and parse JSON
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    config_data = json.load(f)
            except json.JSONDecodeError as e:
                raise ConfigurationError(
                    f"Invalid JSON in configuration file {config_path}: {e.msg} at line {e.lineno}, column {e.colno}"
                )
            except (OSError, IOError) as e:
                raise ConfigurationError(f"Cannot read configuration file {config_path}: {e}")
            
            # Validate and create configuration
            return ConfigLoader.load_from_dict(config_data, config_path)
            
        except ConfigurationError:
            raise
        except Exception as e:
            raise ConfigurationError(f"Unexpected error loading configuration from {config_path}: {e}")
    
    @staticmethod
    def load_from_dict(config_data: Dict[str, Any], source_name: str = "configuration") -> ExtractionConfig:
        """
        Load extraction configuration from a dictionary.
        
        Args:
            config_data: Configuration data as dictionary
            source_name: Name of the configuration source (for error messages)
            
        Returns:
            Validated ExtractionConfig instance
            
        Raises:
            ConfigurationError: If configuration is invalid
        """
        try:
            # Validate basic structure
            if not isinstance(config_data, dict):
                raise ConfigurationError(f"Configuration must be a JSON object, got {type(config_data).__name__}")
            
            # Preprocess field definitions if needed
            if 'target_fields' in config_data:
                config_data['target_fields'] = ConfigLoader._preprocess_fields(
                    config_data['target_fields'], source_name
                )
            
            # Create and validate configuration using pydantic
            return ExtractionConfig(**config_data)
            
        except ValidationError as e:
            # Convert pydantic validation errors to more user-friendly messages
            error_messages = []
            for error in e.errors():
                field_path = " -> ".join(str(loc) for loc in error['loc'])
                error_messages.append(f"{field_path}: {error['msg']}")
            
            raise ConfigurationError(
                f"Invalid configuration in {source_name}:\n" + "\n".join(f"  - {msg}" for msg in error_messages)
            )
        except Exception as e:
            raise ConfigurationError(f"Error processing configuration from {source_name}: {e}")
    
    @staticmethod
    def _preprocess_fields(fields_data: Any, source_name: str) -> list:
        """
        Preprocess field definitions to ensure proper format.
        
        Args:
            fields_data: Raw field definitions data
            source_name: Name of the configuration source
            
        Returns:
            Processed field definitions list
            
        Raises:
            ConfigurationError: If field definitions are invalid
        """
        if not isinstance(fields_data, list):
            raise ConfigurationError(f"target_fields must be a list in {source_name}")
        
        processed_fields = []
        for i, field_data in enumerate(fields_data):
            if not isinstance(field_data, dict):
                raise ConfigurationError(f"Field definition {i} must be an object in {source_name}")
            
            # Ensure required fields are present
            if 'name' not in field_data:
                raise ConfigurationError(f"Field definition {i} missing required 'name' field in {source_name}")
            
            if 'type' not in field_data:
                raise ConfigurationError(f"Field definition {i} missing required 'type' field in {source_name}")
            
            if 'description' not in field_data:
                raise ConfigurationError(f"Field definition {i} missing required 'description' field in {source_name}")
            
            # Validate field type
            field_type = field_data.get('type')
            if field_type not in [ft.value for ft in FieldType]:
                valid_types = [ft.value for ft in FieldType]
                raise ConfigurationError(
                    f"Invalid field type '{field_type}' for field '{field_data.get('name')}' in {source_name}. "
                    f"Valid types: {valid_types}"
                )
            
            # Ensure extraction_hints is a list
            if 'extraction_hints' in field_data:
                hints = field_data['extraction_hints']
                if not isinstance(hints, list):
                    raise ConfigurationError(
                        f"extraction_hints must be a list for field '{field_data.get('name')}' in {source_name}"
                    )
            
            processed_fields.append(field_data)
        
        return processed_fields
    
    @staticmethod
    def validate_config_file(config_path: str) -> tuple[bool, Optional[str]]:
        """
        Validate a configuration file without loading it.
        
        Args:
            config_path: Path to the JSON configuration file
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        try:
            ConfigLoader.load_from_file(config_path)
            return True, None
        except ConfigurationError as e:
            return False, str(e)
        except Exception as e:
            return False, f"Unexpected error: {e}"
    
    @staticmethod
    def create_sample_config(output_path: str) -> None:
        """
        Create a sample configuration file.
        
        Args:
            output_path: Path where to save the sample configuration
            
        Raises:
            ConfigurationError: If file cannot be written
        """
        sample_config = {
            "target_fields": [
                {
                    "name": "document_title",
                    "type": "string",
                    "required": True,
                    "description": "The main title of the document",
                    "extraction_hints": ["title", "heading", "タイトル", "件名"]
                },
                {
                    "name": "document_purpose",
                    "type": "string",
                    "required": False,
                    "description": "The purpose or objective of the document",
                    "extraction_hints": ["purpose", "objective", "目的", "概要"]
                },
                {
                    "name": "parameters",
                    "type": "array",
                    "required": False,
                    "description": "List of parameters or configuration items",
                    "extraction_hints": ["parameter", "config", "setting", "パラメータ", "設定"]
                }
            ],
            "document_type": "technical_specification",
            "confidence_threshold": 0.7,
            "fallback_strategy": "partial"
        }
        
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(sample_config, f, indent=2, ensure_ascii=False)
        except (OSError, IOError) as e:
            raise ConfigurationError(f"Cannot write sample configuration to {output_path}: {e}")


def load_extraction_config(config_path: str) -> ExtractionConfig:
    """
    Convenience function to load extraction configuration.
    
    Args:
        config_path: Path to the JSON configuration file
        
    Returns:
        Validated ExtractionConfig instance
        
    Raises:
        ConfigurationError: If configuration cannot be loaded or is invalid
    """
    return ConfigLoader.load_from_file(config_path)