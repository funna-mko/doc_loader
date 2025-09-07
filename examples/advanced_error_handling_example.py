#!/usr/bin/env python3
"""
Advanced Error Handling Example

This example demonstrates comprehensive error handling strategies
and recovery mechanisms in the Document Parser Library.
"""

import json
import logging
from pathlib import Path
from typing import Dict, Any, List

from document_parser import DocumentParserLibrary
from document_parser.models.analysis import FormattedOutput, ErrorResponse
from document_parser.utils.exceptions import (
    DocumentParserError,
    UnsupportedFormatError,
    ParseError,
    ConfigurationError,
    ExtractionError,
    ValidationError
)


def setup_logging():
    """Setup detailed logging for error analysis."""
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('error_handling_example.log')
        ]
    )


def handle_file_not_found_errors():
    """Example of handling file not found errors."""
    print("=== File Not Found Error Handling ===")
    
    library = DocumentParserLibrary()
    
    # Try to process non-existent files
    non_existent_files = [
        "missing_document.xlsx",
        "path/to/nowhere.docx",
        "invalid_file.pdf"
    ]
    
    for file_path in non_existent_files:
        print(f"Attempting to process: {file_path}")
        
        result = library.parse_document(file_path)
        
        if isinstance(result, ErrorResponse):
            print(f"  ✗ Error caught: {result.error_type}")
            print(f"    Message: {result.message}")
            print(f"    Suggestions: {', '.join(result.suggestions)}")
        else:
            print(f"  ✓ Unexpected success")
        print()


def handle_unsupported_format_errors():
    """Example of handling unsupported file format errors."""
    print("=== Unsupported Format Error Handling ===")
    
    library = DocumentParserLibrary()
    
    # Create sample files with unsupported formats
    unsupported_files = [
        "document.txt",
        "image.jpg",
        "archive.zip",
        "presentation.pptx"
    ]
    
    # Create dummy files for testing
    for file_path in unsupported_files:
        Path(file_path).touch()
    
    for file_path in unsupported_files:
        print(f"Attempting to process: {file_path}")
        
        result = library.parse_document(file_path)
        
        if isinstance(result, ErrorResponse):
            print(f"  ✗ Error: {result.error_type}")
            print(f"    Message: {result.message}")
            if result.suggestions:
                print("    Suggestions:")
                for suggestion in result.suggestions:
                    print(f"      - {suggestion}")
        print()
    
    # Cleanup dummy files
    for file_path in unsupported_files:
        Path(file_path).unlink(missing_ok=True)


def handle_configuration_errors():
    """Example of handling configuration errors."""
    print("=== Configuration Error Handling ===")
    
    library = DocumentParserLibrary()
    
    # Test various invalid configurations
    invalid_configs = [
        # Missing required fields
        {
            "confidence_threshold": 0.8
        },
        
        # Invalid field type
        {
            "target_fields": [
                {
                    "name": "test_field",
                    "type": "invalid_type",
                    "required": True,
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
                    "required": True,
                    "description": "Test field"
                }
            ],
            "confidence_threshold": 1.5  # Invalid: > 1.0
        },
        
        # Missing required field properties
        {
            "target_fields": [
                {
                    "name": "test_field"
                    # Missing type, required, description
                }
            ]
        }
    ]
    
    for i, config in enumerate(invalid_configs, 1):
        print(f"Testing invalid configuration {i}:")
        
        # Validate configuration
        is_valid, error_msg = library.validate_configuration(config=config)
        
        if not is_valid:
            print(f"  ✓ Configuration error caught: {error_msg}")
        else:
            print(f"  ✗ Configuration unexpectedly valid")
        
        # Try to process with invalid config
        result = library.parse_document("test_document.xlsx", config=config)
        
        if isinstance(result, ErrorResponse):
            print(f"  ✓ Processing error caught: {result.error_type}")
        print()


def handle_partial_results():
    """Example of handling partial results when some extraction fails."""
    print("=== Partial Results Handling ===")
    
    library = DocumentParserLibrary()
    
    # Configuration that might partially fail
    challenging_config = {
        "target_fields": [
            {
                "name": "document_title",
                "type": "string",
                "required": True,
                "description": "Document title (likely to succeed)",
                "extraction_hints": ["title", "heading"]
            },
            {
                "name": "complex_analysis",
                "type": "object",
                "required": False,
                "description": "Complex analysis (might fail)",
                "extraction_hints": ["analysis", "complex", "detailed"]
            },
            {
                "name": "rare_field",
                "type": "string",
                "required": False,
                "description": "Rarely present field (likely to fail)",
                "extraction_hints": ["rare", "uncommon", "special"]
            }
        ],
        "confidence_threshold": 0.3,  # Low threshold to allow partial results
        "fallback_strategy": "partial"
    }
    
    # Process document that might have partial results
    print("Processing document with challenging configuration...")
    result = library.parse_document("test_document.xlsx", config=challenging_config)
    
    if isinstance(result, FormattedOutput):
        print("✓ Processing completed with results:")
        
        # Check which fields were successfully extracted
        for field_name, value in result.extracted_data.items():
            if value and value != "":
                print(f"  ✓ {field_name}: {value}")
            else:
                print(f"  ✗ {field_name}: No data extracted")
        
        # Check confidence scores
        print("\nConfidence scores:")
        for confidence in result.confidence:
            print(f"  {confidence.field}: {confidence.score:.2f}")
    
    elif isinstance(result, ErrorResponse):
        print(f"✗ Processing failed: {result.message}")
        
        # Check for partial results in error response
        if result.partial_results:
            print("Partial results available:")
            for field, value in result.partial_results.items():
                print(f"  {field}: {value}")


def handle_processing_timeouts():
    """Example of handling processing timeouts and resource limits."""
    print("=== Processing Timeout Handling ===")
    
    from document_parser.ai.processing_engine import AIProcessingConfig
    
    # Create configuration with short timeout
    ai_config = AIProcessingConfig(
        max_processing_time=5.0,  # 5 seconds timeout
        enable_advanced_nlp=True,
        confidence_threshold=0.8
    )
    
    library = DocumentParserLibrary(ai_config=ai_config)
    
    # Try to process a potentially large/complex document
    print("Processing with short timeout (5 seconds)...")
    result = library.parse_document("large_document.xlsx")
    
    if isinstance(result, ErrorResponse):
        if "timeout" in result.message.lower() or "time" in result.message.lower():
            print("✓ Timeout error handled gracefully")
            print(f"  Error: {result.message}")
            
            # Show suggestions for handling timeouts
            if result.suggestions:
                print("  Suggestions:")
                for suggestion in result.suggestions:
                    print(f"    - {suggestion}")
        else:
            print(f"✗ Different error occurred: {result.message}")
    else:
        print("✓ Processing completed within timeout")


def implement_retry_logic():
    """Example of implementing retry logic for failed extractions."""
    print("=== Retry Logic Implementation ===")
    
    def process_with_retry(library: DocumentParserLibrary, file_path: str, 
                          config: Dict[str, Any], max_retries: int = 3) -> Any:
        """Process document with retry logic."""
        
        for attempt in range(max_retries):
            print(f"  Attempt {attempt + 1}/{max_retries}")
            
            # Adjust configuration for retry attempts
            retry_config = config.copy()
            if attempt > 0:
                # Lower confidence threshold on retries
                retry_config["confidence_threshold"] = max(0.3, config.get("confidence_threshold", 0.7) - (attempt * 0.2))
                retry_config["fallback_strategy"] = "partial"
            
            result = library.parse_document(file_path, config=retry_config)
            
            if isinstance(result, FormattedOutput):
                print(f"  ✓ Success on attempt {attempt + 1}")
                return result
            
            elif isinstance(result, ErrorResponse):
                print(f"  ✗ Failed: {result.error_type}")
                
                # Don't retry for certain error types
                if result.error_type in ["FORMAT", "CONFIG"]:
                    print("  → Not retrying (permanent error)")
                    return result
                
                # Wait before retry (in real implementation, add actual delay)
                if attempt < max_retries - 1:
                    print("  → Retrying with adjusted configuration...")
        
        print(f"  ✗ All {max_retries} attempts failed")
        return result
    
    library = DocumentParserLibrary()
    
    # Configuration that might need retries
    config = {
        "target_fields": [
            {
                "name": "document_title",
                "type": "string",
                "required": True,
                "description": "Document title",
                "extraction_hints": ["title"]
            }
        ],
        "confidence_threshold": 0.9,  # High threshold, might need lowering
        "fallback_strategy": "error"
    }
    
    print("Processing with retry logic...")
    result = process_with_retry(library, "challenging_document.xlsx", config)
    
    if isinstance(result, FormattedOutput):
        print("✓ Final result: Success")
    else:
        print(f"✗ Final result: {result.error_type}")


def create_error_recovery_strategies():
    """Example of implementing different error recovery strategies."""
    print("=== Error Recovery Strategies ===")
    
    library = DocumentParserLibrary()
    
    # Define different recovery strategies
    recovery_strategies = {
        "strict": {
            "confidence_threshold": 0.9,
            "fallback_strategy": "error"
        },
        "balanced": {
            "confidence_threshold": 0.6,
            "fallback_strategy": "partial"
        },
        "permissive": {
            "confidence_threshold": 0.3,
            "fallback_strategy": "partial"
        }
    }
    
    base_config = {
        "target_fields": [
            {
                "name": "document_title",
                "type": "string",
                "required": True,
                "description": "Document title",
                "extraction_hints": ["title", "heading"]
            },
            {
                "name": "summary",
                "type": "string",
                "required": False,
                "description": "Document summary",
                "extraction_hints": ["summary", "overview"]
            }
        ]
    }
    
    for strategy_name, strategy_config in recovery_strategies.items():
        print(f"Testing {strategy_name} strategy:")
        
        # Merge base config with strategy
        config = {**base_config, **strategy_config}
        
        result = library.parse_document("test_document.xlsx", config=config)
        
        if isinstance(result, FormattedOutput):
            extracted_fields = sum(1 for v in result.extracted_data.values() if v)
            print(f"  ✓ Success: {extracted_fields} fields extracted")
        else:
            print(f"  ✗ Failed: {result.error_type}")
            if result.partial_results:
                partial_fields = len(result.partial_results)
                print(f"    Partial results: {partial_fields} fields")
        print()


def log_and_analyze_errors():
    """Example of comprehensive error logging and analysis."""
    print("=== Error Logging and Analysis ===")
    
    # Setup file logging
    error_log_handler = logging.FileHandler('detailed_errors.log')
    error_log_handler.setLevel(logging.ERROR)
    error_log_handler.setFormatter(
        logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    )
    
    logger = logging.getLogger('document_parser')
    logger.addHandler(error_log_handler)
    
    library = DocumentParserLibrary()
    
    # Process various problematic scenarios
    test_scenarios = [
        ("missing_file.xlsx", "config_samples/basic_extraction.json"),
        ("test_document.txt", "config_samples/basic_extraction.json"),  # Wrong format
        ("test_document.xlsx", "invalid_config.json"),  # Invalid config
    ]
    
    error_summary = {
        "total_attempts": len(test_scenarios),
        "errors_by_type": {},
        "error_details": []
    }
    
    for file_path, config_path in test_scenarios:
        print(f"Testing scenario: {file_path} with {config_path}")
        
        result = library.parse_document(file_path, config_path=config_path)
        
        if isinstance(result, ErrorResponse):
            error_type = result.error_type
            error_summary["errors_by_type"][error_type] = error_summary["errors_by_type"].get(error_type, 0) + 1
            
            error_detail = {
                "file_path": file_path,
                "config_path": config_path,
                "error_type": error_type,
                "error_message": result.message,
                "suggestions": result.suggestions
            }
            error_summary["error_details"].append(error_detail)
            
            print(f"  ✗ {error_type}: {result.message}")
        else:
            print(f"  ✓ Unexpected success")
    
    # Save error analysis
    with open("error_analysis.json", "w", encoding="utf-8") as f:
        json.dump(error_summary, f, indent=2, ensure_ascii=False)
    
    print(f"\nError analysis saved to: error_analysis.json")
    print(f"Detailed logs saved to: detailed_errors.log")


def main():
    """Run all error handling examples."""
    print("Document Parser Library - Advanced Error Handling Examples")
    print("=" * 70)
    
    # Setup logging
    setup_logging()
    
    try:
        # Run error handling examples
        handle_file_not_found_errors()
        handle_unsupported_format_errors()
        handle_configuration_errors()
        handle_partial_results()
        handle_processing_timeouts()
        implement_retry_logic()
        create_error_recovery_strategies()
        log_and_analyze_errors()
        
        print("\n" + "=" * 70)
        print("Error handling examples completed!")
        print("Check the log files for detailed error information.")
        
    except Exception as e:
        print(f"\nUnexpected error in examples: {e}")
        logging.exception("Unexpected error in error handling examples")


if __name__ == "__main__":
    main()