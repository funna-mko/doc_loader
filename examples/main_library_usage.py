#!/usr/bin/env python3
"""
Example usage of the main Document Parser Library class.

This script demonstrates various ways to use the DocumentParserLibrary class
for processing documents and extracting structured information.
"""

import json
import logging
from pathlib import Path

# Import the main library class and convenience functions
from document_parser import DocumentParserLibrary, parse_document, create_sample_config
from document_parser.models.config import ExtractionConfig


def example_basic_usage():
    """Example 1: Basic usage with default configuration."""
    print("=== Example 1: Basic Usage ===")
    
    # Create library instance
    library = DocumentParserLibrary()
    
    # Process a document with default configuration
    # This will extract basic information like title, purpose, and functional overview
    result = library.parse_document("test_document.xlsx")
    
    if hasattr(result, 'extracted_data'):
        print("✓ Document processed successfully")
        print(f"  Title: {result.extracted_data.get('document_title', 'Not found')}")
        print(f"  Purpose: {result.extracted_data.get('document_purpose', 'Not found')}")
        print(f"  Processing time: {result.metadata.processing_time:.2f}s")
    else:
        print("✗ Processing failed")
        print(f"  Error: {result.message}")


def example_with_config_file():
    """Example 2: Using a configuration file."""
    print("\n=== Example 2: Using Configuration File ===")
    
    library = DocumentParserLibrary()
    
    # Process document with configuration file
    result = library.parse_document(
        file_path="test_document.xlsx",
        config_path="config_samples/technical_specification.json",
        output_path="output/extracted_data.json"
    )
    
    if hasattr(result, 'extracted_data'):
        print("✓ Document processed with custom configuration")
        print(f"  Fields extracted: {len(result.extracted_data)}")
        print("  Output saved to: output/extracted_data.json")
    else:
        print("✗ Processing failed")
        print(f"  Error: {result.message}")


def example_with_config_dict():
    """Example 3: Using configuration dictionary."""
    print("\n=== Example 3: Using Configuration Dictionary ===")
    
    # Define custom configuration
    config = {
        "target_fields": [
            {
                "name": "document_title",
                "type": "string",
                "required": True,
                "description": "The main title of the document",
                "extraction_hints": ["title", "heading", "タイトル"]
            },
            {
                "name": "key_points",
                "type": "array",
                "required": False,
                "description": "Key points or main topics",
                "extraction_hints": ["key point", "main topic", "important", "重要"]
            },
            {
                "name": "contact_info",
                "type": "object",
                "required": False,
                "description": "Contact information if present",
                "extraction_hints": ["contact", "email", "phone", "連絡先"]
            }
        ],
        "confidence_threshold": 0.6,
        "fallback_strategy": "partial"
    }
    
    library = DocumentParserLibrary()
    result = library.parse_document("test_document.xlsx", config=config)
    
    if hasattr(result, 'extracted_data'):
        print("✓ Document processed with custom configuration dictionary")
        for field_name, value in result.extracted_data.items():
            print(f"  {field_name}: {value}")
    else:
        print("✗ Processing failed")
        print(f"  Error: {result.message}")


def example_batch_processing():
    """Example 4: Batch processing multiple documents."""
    print("\n=== Example 4: Batch Processing ===")
    
    # List of documents to process
    documents = [
        "document1.xlsx",
        "document2.docx", 
        "document3.pdf"
    ]
    
    library = DocumentParserLibrary()
    
    # Process all documents with the same configuration
    results = library.parse_multiple_documents(
        file_paths=documents,
        config_path="config_samples/basic_extraction.json",
        output_directory="output/batch_results"
    )
    
    print(f"Processed {len(documents)} documents:")
    for file_path, result in results.items():
        status = "✓ Success" if hasattr(result, 'extracted_data') else "✗ Failed"
        print(f"  {Path(file_path).name}: {status}")


def example_error_handling():
    """Example 5: Error handling and validation."""
    print("\n=== Example 5: Error Handling ===")
    
    library = DocumentParserLibrary()
    
    # Try to process a non-existent file
    result = library.parse_document("non_existent_file.xlsx")
    
    if hasattr(result, 'error_code'):
        print("✓ Error handled gracefully")
        print(f"  Error type: {result.error_type}")
        print(f"  Error message: {result.message}")
        if result.suggestions:
            print("  Suggestions:")
            for suggestion in result.suggestions:
                print(f"    - {suggestion}")
    
    # Validate configuration
    is_valid, error_msg = library.validate_configuration(
        config_path="config_samples/technical_specification.json"
    )
    
    if is_valid:
        print("✓ Configuration is valid")
    else:
        print(f"✗ Configuration error: {error_msg}")


def example_library_capabilities():
    """Example 6: Exploring library capabilities."""
    print("\n=== Example 6: Library Capabilities ===")
    
    library = DocumentParserLibrary()
    
    # Get supported formats
    formats = library.get_supported_formats()
    print("Supported formats:")
    for format_name, extensions in formats.items():
        print(f"  {format_name}: {', '.join(extensions)}")
    
    # Get processing capabilities
    capabilities = library.get_processing_capabilities()
    print(f"\nLibrary version: {capabilities['library_version']}")
    print("Features:")
    for feature, enabled in capabilities['features'].items():
        status = "✓" if enabled else "✗"
        print(f"  {status} {feature}")


def example_convenience_functions():
    """Example 7: Using convenience functions."""
    print("\n=== Example 7: Convenience Functions ===")
    
    # Create sample configuration
    create_sample_config("my_config.json")
    print("✓ Sample configuration created: my_config.json")
    
    # Use convenience function for single document processing
    result = parse_document(
        file_path="test_document.xlsx",
        config_path="my_config.json",
        output_path="output/convenience_result.json"
    )
    
    if hasattr(result, 'extracted_data'):
        print("✓ Document processed using convenience function")
    else:
        print("✗ Processing failed")


def example_advanced_configuration():
    """Example 8: Advanced configuration with AI settings."""
    print("\n=== Example 8: Advanced Configuration ===")
    
    from document_parser.ai.processing_engine import AIProcessingConfig
    
    # Create advanced AI configuration
    ai_config = AIProcessingConfig(
        enable_element_correlation=True,
        enable_advanced_nlp=True,
        confidence_threshold=0.8,
        max_processing_time=120.0  # 2 minutes
    )
    
    # Create library with custom AI configuration
    library = DocumentParserLibrary(ai_config=ai_config)
    
    # Get AI capabilities
    capabilities = library.get_processing_capabilities()
    ai_info = capabilities['ai_capabilities']
    
    print("AI Processing Configuration:")
    print(f"  Confidence threshold: {ai_info['configuration']['confidence_threshold']}")
    print(f"  Advanced NLP: {ai_info['configuration']['enable_advanced_nlp']}")
    print(f"  Element correlation: {ai_info['configuration']['enable_element_correlation']}")
    print(f"  Supported languages: {', '.join(ai_info['supported_languages'])}")


def main():
    """Run all examples."""
    print("Document Parser Library - Usage Examples")
    print("=" * 50)
    
    # Setup logging to see what's happening
    logging.basicConfig(level=logging.INFO)
    
    # Create output directory
    Path("output").mkdir(exist_ok=True)
    Path("output/batch_results").mkdir(exist_ok=True)
    
    try:
        # Run examples (comment out examples that require actual files)
        # example_basic_usage()
        # example_with_config_file()
        # example_with_config_dict()
        # example_batch_processing()
        example_error_handling()
        example_library_capabilities()
        example_convenience_functions()
        example_advanced_configuration()
        
        print("\n" + "=" * 50)
        print("Examples completed! Check the output directory for results.")
        
    except Exception as e:
        print(f"\nError running examples: {e}")
        print("Note: Some examples require actual document files to process.")


if __name__ == "__main__":
    main()