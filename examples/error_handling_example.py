"""
Example demonstrating the comprehensive error handling system.

This example shows how to use the error classification, diagnostic collection,
and error response generation features of the document parser library.
"""

import json
import tempfile
from pathlib import Path
from datetime import datetime

from document_parser.utils.error_handler import (
    ErrorHandler, ErrorClassifier, DiagnosticCollector,
    handle_format_error, handle_config_error, handle_processing_error
)
from document_parser.utils.exceptions import (
    UnsupportedFormatError, ConfigurationError, ExtractionError,
    OCRError, ValidationError, InsufficientContentError
)
from document_parser.models.config import ExtractionConfig, FieldDefinition, FieldType
from document_parser.models.analysis import FormattedOutput, DocumentInfo, ProcessingMetadata


def demonstrate_error_classification():
    """Demonstrate error classification capabilities."""
    print("=== Error Classification Demo ===")
    
    # Test different types of errors
    test_errors = [
        (UnsupportedFormatError("File format .xyz not supported"), "Format Error"),
        (ConfigurationError("Missing required field"), "Config Error"),
        (ExtractionError("Insufficient content"), "Content Error"),
        (OCRError("Tesseract failed"), "Processing Error"),
        (ValidationError("Schema validation failed"), "Output Error"),
        (FileNotFoundError("File not found"), "System Error"),
        (Exception("Unknown AI model error"), "Generic Error")
    ]
    
    classifier = ErrorClassifier()
    
    for error, description in test_errors:
        error_type, error_code = classifier.classify_error(error)
        solutions = classifier.get_solutions(error_code)
        
        print(f"\n{description}:")
        print(f"  Error: {error}")
        print(f"  Type: {error_type.value}")
        print(f"  Code: {error_code}")
        print(f"  Solutions: {len(solutions)} suggestions available")
        print(f"  First suggestion: {solutions[0] if solutions else 'None'}")


def demonstrate_diagnostic_collection():
    """Demonstrate diagnostic information collection."""
    print("\n=== Diagnostic Collection Demo ===")
    
    collector = DiagnosticCollector()
    
    # System information
    print("\nSystem Information:")
    system_info = collector.collect_system_info()
    for key, value in system_info.items():
        if key == "memory_usage" and isinstance(value, dict):
            print(f"  {key}: {value.get('percent', 'N/A')}% used")
        elif key == "available_space" and isinstance(value, dict):
            print(f"  {key}: {value.get('percent_used', 'N/A')}% used")
        else:
            print(f"  {key}: {str(value)[:50]}...")
    
    # File information (create a temporary file for demo)
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as f:
        f.write("Sample content for diagnostic demo")
        temp_path = f.name
    
    try:
        print(f"\nFile Information for {Path(temp_path).name}:")
        file_info = collector.collect_file_info(temp_path)
        for key, value in file_info.items():
            print(f"  {key}: {value}")
    finally:
        Path(temp_path).unlink()
    
    # Processing context
    print("\nProcessing Context:")
    context = collector.collect_processing_context(
        "text_extraction",
        method="ocr",
        confidence_threshold=0.8,
        model_name="tesseract"
    )
    print(f"  Stage: {context['processing_stage']}")
    print(f"  Timestamp: {context['stage_timestamp']}")
    print(f"  Context data: {context['context_data']}")
    print(f"  Stack frames: {len(context['stack_trace'])}")
    
    # Error context
    print("\nError Context:")
    try:
        raise ValueError("Demo error for context collection")
    except ValueError as e:
        error_context = collector.collect_error_context(e)
        print(f"  Error type: {error_context['error_type']}")
        print(f"  Error message: {error_context['error_message']}")
        print(f"  Traceback lines: {len(error_context['traceback'])}")
        print(f"  Error location: {error_context['error_location']['function']}")


def demonstrate_comprehensive_error_handling():
    """Demonstrate comprehensive error handling workflow."""
    print("\n=== Comprehensive Error Handling Demo ===")
    
    handler = ErrorHandler()
    
    # Create a sample configuration
    config = ExtractionConfig(
        target_fields=[
            FieldDefinition(
                name="title",
                type=FieldType.STRING,
                description="Document title",
                required=True
            ),
            FieldDefinition(
                name="summary",
                type=FieldType.STRING,
                description="Document summary"
            )
        ],
        confidence_threshold=0.8
    )
    
    # Simulate different error scenarios
    scenarios = [
        {
            "name": "Content Extraction Error",
            "error": InsufficientContentError("Document contains only numerical data"),
            "file_name": "data_only.xlsx",
            "stage": "semantic_extraction",
            "context": {
                "config": config,
                "failed_fields": ["title", "summary"],
                "method": "nlp_analysis",
                "document_type": "spreadsheet"
            }
        },
        {
            "name": "Processing Error with Partial Results",
            "error": OCRError("OCR confidence too low"),
            "file_name": "low_quality_scan.pdf",
            "stage": "ocr_processing",
            "context": {
                "ocr_engine": "tesseract",
                "image_quality": "low",
                "confidence_scores": [0.3, 0.4, 0.2]
            },
            "partial_results": create_sample_partial_results()
        }
    ]
    
    for scenario in scenarios:
        print(f"\n--- {scenario['name']} ---")
        
        # Handle the error
        if "partial_results" in scenario:
            response = handler.create_partial_error_response(
                error=scenario["error"],
                file_name=scenario["file_name"],
                processing_stage=scenario["stage"],
                partial_results=scenario["partial_results"],
                context=scenario["context"]
            )
        else:
            response = handler.handle_error(
                error=scenario["error"],
                file_name=scenario["file_name"],
                processing_stage=scenario["stage"],
                context=scenario["context"]
            )
        
        # Display error response
        print(f"Error Code: {response.error_code}")
        print(f"Error Type: {response.error_type.value}")
        print(f"Message: {response.message}")
        print(f"File: {response.details.file_name}")
        print(f"Stage: {response.details.processing_stage}")
        print(f"Failed Fields: {response.details.failed_fields}")
        print(f"Suggestions: {len(response.suggestions)}")
        print(f"Has Partial Results: {response.partial_results is not None}")
        
        # Show first few suggestions
        for i, suggestion in enumerate(response.suggestions[:2]):
            print(f"  Suggestion {i+1}: {suggestion}")
        
        # Show diagnostic summary
        diagnostics = response.details.diagnostic_info
        print(f"Diagnostic Categories: {list(diagnostics.keys())}")


def demonstrate_error_aggregation():
    """Demonstrate aggregating multiple errors."""
    print("\n=== Error Aggregation Demo ===")
    
    handler = ErrorHandler()
    
    # Simulate multiple errors occurring during processing
    errors = [
        OCRError("OCR failed on page 1"),
        ValidationError("Required field 'title' missing"),
        ExtractionError("Low confidence in extracted data")
    ]
    
    context = {
        "file_name": "complex_document.pdf",
        "processing_stage": "full_pipeline",
        "failed_fields": ["title", "summary"],
        "pages_processed": 3,
        "partial_success": True
    }
    
    # Aggregate errors
    response = handler.aggregate_errors(errors, context)
    
    print(f"Aggregated Error Code: {response.error_code}")
    print(f"Error Type: {response.error_type.value}")
    print(f"Combined Message: {response.message}")
    print(f"Individual Errors: {len([k for k in response.details.diagnostic_info.keys() if k.startswith('error_')])}")
    print(f"Suggestions: {len(response.suggestions)}")


def demonstrate_convenience_functions():
    """Demonstrate convenience functions for common error scenarios."""
    print("\n=== Convenience Functions Demo ===")
    
    # Format error
    print("\nFormat Error Handling:")
    format_error = UnsupportedFormatError("File format .xyz not supported")
    response = handle_format_error("document.xyz", format_error)
    print(f"  Code: {response.error_code}, Type: {response.error_type.value}")
    print(f"  Message: {response.message}")
    
    # Configuration error
    print("\nConfiguration Error Handling:")
    config_error = ConfigurationError("Invalid threshold value")
    invalid_config = {"threshold": 1.5}  # Invalid threshold > 1.0
    response = handle_config_error(invalid_config, config_error)
    print(f"  Code: {response.error_code}, Type: {response.error_type.value}")
    print(f"  Message: {response.message}")
    
    # Processing error
    print("\nProcessing Error Handling:")
    processing_error = OCRError("Tesseract engine not found")
    response = handle_processing_error(
        file_name="scanned_document.pdf",
        stage="ocr_extraction",
        error=processing_error,
        ocr_engine="tesseract",
        page_number=1
    )
    print(f"  Code: {response.error_code}, Type: {response.error_type.value}")
    print(f"  Message: {response.message}")


def demonstrate_error_response_serialization():
    """Demonstrate error response serialization for API responses."""
    print("\n=== Error Response Serialization Demo ===")
    
    handler = ErrorHandler()
    error = ValidationError("Output validation failed")
    
    response = handler.handle_error(
        error=error,
        file_name="test_document.docx",
        processing_stage="output_validation",
        context={"validation_rules": ["required_fields", "data_types"]}
    )
    
    # Convert to serializable format
    serializable_response = {
        "error_code": response.error_code,
        "error_type": response.error_type.value,
        "message": response.message,
        "file_name": response.details.file_name,
        "processing_stage": response.details.processing_stage,
        "failed_fields": response.details.failed_fields,
        "suggestions": response.suggestions,
        "timestamp": datetime.now().isoformat(),
        "has_partial_results": response.partial_results is not None
    }
    
    # Serialize to JSON
    json_response = json.dumps(serializable_response, indent=2)
    print("Serialized Error Response:")
    print(json_response)
    
    # Verify deserialization
    parsed_response = json.loads(json_response)
    print(f"\nDeserialized successfully: {parsed_response['error_code']}")


def create_sample_partial_results():
    """Create sample partial results for demonstration."""
    return FormattedOutput(
        document_info=DocumentInfo(
            file_name="sample.pdf",
            format="pdf",
            size=1024000,
            processed_at=datetime.now(),
            processing_version="1.0.0"
        ),
        extracted_data={
            "title": "Partially Extracted Title",
            "page_count": 5,
            "has_images": True
        },
        metadata=ProcessingMetadata(
            processing_time=15.5,
            methods_used=["ocr", "text_analysis"],
            ai_models_used=["tesseract"],
            processing_stages=["format_detection", "ocr_processing"],
            timestamp=datetime.now(),
            version="1.0.0"
        ),
        confidence=[]
    )


def main():
    """Run all error handling demonstrations."""
    print("Document Parser Library - Error Handling System Demo")
    print("=" * 60)
    
    try:
        demonstrate_error_classification()
        demonstrate_diagnostic_collection()
        demonstrate_comprehensive_error_handling()
        demonstrate_error_aggregation()
        demonstrate_convenience_functions()
        demonstrate_error_response_serialization()
        
        print("\n" + "=" * 60)
        print("Error handling demonstration completed successfully!")
        print("\nKey Features Demonstrated:")
        print("- Automatic error classification with specific error codes")
        print("- Comprehensive diagnostic information collection")
        print("- Solution suggestions for each error type")
        print("- Support for partial results in error responses")
        print("- Error aggregation for multiple failures")
        print("- Convenience functions for common scenarios")
        print("- JSON serialization for API responses")
        
    except Exception as e:
        print(f"\nDemo failed with error: {e}")
        # Even the demo can use error handling!
        handler = ErrorHandler()
        response = handler.handle_error(
            error=e,
            file_name="error_handling_demo.py",
            processing_stage="demonstration",
            context={"demo_function": "main"}
        )
        print(f"Demo error classified as: {response.error_type.value} ({response.error_code})")


if __name__ == "__main__":
    main()