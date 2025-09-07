"""Example usage of configuration loading and validation."""

import json
import tempfile
import os
from pathlib import Path

from document_parser.utils.config_loader import ConfigLoader, load_extraction_config
from document_parser.utils.exceptions import ConfigurationError


def main():
    """Demonstrate configuration loading functionality."""
    print("=== Document Parser Configuration Loading Example ===\n")
    
    # Example 1: Create and load a sample configuration
    print("1. Creating sample configuration...")
    
    sample_config_path = "sample_extraction_config.json"
    try:
        ConfigLoader.create_sample_config(sample_config_path)
        print(f"✓ Sample configuration created at: {sample_config_path}")
        
        # Load the sample configuration
        config = load_extraction_config(sample_config_path)
        print(f"✓ Configuration loaded successfully")
        print(f"  - Target fields: {len(config.target_fields)}")
        print(f"  - Document type: {config.document_type}")
        print(f"  - Confidence threshold: {config.confidence_threshold}")
        print(f"  - Fallback strategy: {config.fallback_strategy}")
        
        print("\n  Field definitions:")
        for field in config.target_fields:
            print(f"    - {field.name} ({field.type}): {field.description}")
            if field.extraction_hints:
                print(f"      Hints: {', '.join(field.extraction_hints)}")
        
    except ConfigurationError as e:
        print(f"✗ Error: {e}")
    finally:
        # Clean up
        if os.path.exists(sample_config_path):
            os.unlink(sample_config_path)
    
    print("\n" + "="*60 + "\n")
    
    # Example 2: Load configuration from dictionary
    print("2. Loading configuration from dictionary...")
    
    config_dict = {
        "target_fields": [
            {
                "name": "title",
                "type": "string",
                "required": True,
                "description": "Document title",
                "extraction_hints": ["title", "heading", "タイトル"]
            },
            {
                "name": "summary",
                "type": "string",
                "required": False,
                "description": "Document summary",
                "extraction_hints": ["summary", "abstract", "要約"]
            },
            {
                "name": "parameters",
                "type": "array",
                "required": False,
                "description": "Configuration parameters",
                "extraction_hints": ["param", "config", "setting", "パラメータ"]
            }
        ],
        "document_type": "specification",
        "confidence_threshold": 0.8,
        "fallback_strategy": "partial"
    }
    
    try:
        config = ConfigLoader.load_from_dict(config_dict)
        print("✓ Configuration loaded from dictionary")
        print(f"  - Fields: {[f.name for f in config.target_fields]}")
        print(f"  - Required fields: {[f.name for f in config.target_fields if f.required]}")
        
    except ConfigurationError as e:
        print(f"✗ Error: {e}")
    
    print("\n" + "="*60 + "\n")
    
    # Example 3: Demonstrate validation errors
    print("3. Demonstrating validation errors...")
    
    # Invalid configuration examples
    invalid_configs = [
        {
            "name": "Missing target_fields",
            "config": {
                "document_type": "test"
            }
        },
        {
            "name": "Invalid field type",
            "config": {
                "target_fields": [
                    {
                        "name": "test_field",
                        "type": "invalid_type",
                        "description": "Test field"
                    }
                ]
            }
        },
        {
            "name": "Duplicate field names",
            "config": {
                "target_fields": [
                    {
                        "name": "duplicate",
                        "type": "string",
                        "description": "First field"
                    },
                    {
                        "name": "duplicate",
                        "type": "number",
                        "description": "Second field"
                    }
                ]
            }
        },
        {
            "name": "Invalid confidence threshold",
            "config": {
                "target_fields": [
                    {
                        "name": "test_field",
                        "type": "string",
                        "description": "Test field"
                    }
                ],
                "confidence_threshold": 1.5
            }
        },
        {
            "name": "ERROR strategy without required fields",
            "config": {
                "target_fields": [
                    {
                        "name": "optional_field",
                        "type": "string",
                        "required": False,
                        "description": "Optional field"
                    }
                ],
                "fallback_strategy": "error"
            }
        }
    ]
    
    for example in invalid_configs:
        try:
            ConfigLoader.load_from_dict(example["config"])
            print(f"✗ {example['name']}: Should have failed but didn't")
        except ConfigurationError as e:
            print(f"✓ {example['name']}: Correctly caught error")
            print(f"  Error: {str(e)[:100]}...")
    
    print("\n" + "="*60 + "\n")
    
    # Example 4: File validation
    print("4. File validation example...")
    
    # Create a temporary valid config file
    valid_config = {
        "target_fields": [
            {
                "name": "content",
                "type": "string",
                "description": "Main content"
            }
        ]
    }
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(valid_config, f)
        temp_path = f.name
    
    try:
        is_valid, error_msg = ConfigLoader.validate_config_file(temp_path)
        if is_valid:
            print(f"✓ Configuration file is valid: {temp_path}")
        else:
            print(f"✗ Configuration file is invalid: {error_msg}")
    finally:
        os.unlink(temp_path)
    
    # Test with non-existent file
    is_valid, error_msg = ConfigLoader.validate_config_file("nonexistent.json")
    if not is_valid:
        print(f"✓ Correctly detected non-existent file")
        print(f"  Error: {error_msg}")
    
    print("\n" + "="*60 + "\n")
    
    # Example 5: Complex multilingual configuration
    print("5. Complex multilingual configuration example...")
    
    multilingual_config = {
        "target_fields": [
            {
                "name": "document_title",
                "type": "string",
                "required": True,
                "description": "Document title in multiple languages",
                "extraction_hints": [
                    "title", "heading", "タイトル", "标题", "titre", "título"
                ]
            },
            {
                "name": "author_info",
                "type": "object",
                "required": False,
                "description": "Author information",
                "extraction_hints": [
                    "author", "writer", "作者", "作成者", "auteur", "autor"
                ]
            },
            {
                "name": "key_points",
                "type": "array",
                "required": False,
                "description": "Key points or highlights",
                "extraction_hints": [
                    "key point", "highlight", "重要", "要点", "point clé", "punto clave"
                ]
            },
            {
                "name": "page_count",
                "type": "number",
                "required": False,
                "description": "Total number of pages",
                "extraction_hints": [
                    "pages", "page count", "ページ数", "页数", "nombre de pages", "número de páginas"
                ]
            }
        ],
        "document_type": "international_report",
        "confidence_threshold": 0.75,
        "fallback_strategy": "partial"
    }
    
    try:
        config = ConfigLoader.load_from_dict(multilingual_config)
        print("✓ Multilingual configuration loaded successfully")
        print(f"  - Document type: {config.document_type}")
        print(f"  - Total extraction hints: {sum(len(f.extraction_hints) for f in config.target_fields)}")
        
        # Show field details
        for field in config.target_fields:
            print(f"  - {field.name} ({field.type}): {len(field.extraction_hints)} hints")
            
    except ConfigurationError as e:
        print(f"✗ Error loading multilingual config: {e}")
    
    print("\n=== Configuration Loading Example Complete ===")


if __name__ == "__main__":
    main()