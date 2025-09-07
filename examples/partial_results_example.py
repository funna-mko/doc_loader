"""
Example demonstrating partial results and fallback functionality.

This example shows how the document parser handles processing failures
by preserving partial results and applying fallback methods.
"""

import json
from pathlib import Path
from datetime import datetime

from document_parser.utils.partial_results import (
    PartialResultsManager, ProcessingContext, ProcessingStage
)
from document_parser.utils.error_handler import ErrorHandler
from document_parser.models.config import (
    ExtractionConfig, FieldDefinition, FieldType, FallbackStrategy
)
from document_parser.utils.exceptions import ProcessingError, ExtractionError


def create_sample_config():
    """Create a sample extraction configuration."""
    return ExtractionConfig(
        target_fields=[
            FieldDefinition(
                name="document_title",
                type=FieldType.STRING,
                required=True,
                description="Title of the document",
                extraction_hints=["title", "タイトル", "heading"]
            ),
            FieldDefinition(
                name="document_purpose",
                type=FieldType.STRING,
                required=False,
                description="Purpose or objective of the document",
                extraction_hints=["purpose", "目的", "objective", "goal"]
            ),
            FieldDefinition(
                name="key_features",
                type=FieldType.ARRAY,
                required=False,
                description="List of key features or functions",
                extraction_hints=["features", "functions", "機能", "capabilities"]
            ),
            FieldDefinition(
                name="parameters",
                type=FieldType.OBJECT,
                required=False,
                description="Technical parameters and specifications",
                extraction_hints=["parameters", "specs", "specifications", "パラメータ"]
            )
        ],
        confidence_threshold=0.6,
        fallback_strategy=FallbackStrategy.PARTIAL
    )


def simulate_processing_with_failures():
    """Simulate document processing with various failures and fallbacks."""
    print("=== Partial Results and Fallback Example ===\n")
    
    # Create configuration and processing context
    config = create_sample_config()
    manager = PartialResultsManager(min_confidence_threshold=0.3)
    error_handler = ErrorHandler()
    
    context = ProcessingContext(
        file_path="sample_technical_document.pdf",
        config=config,
        current_stage=ProcessingStage.PARSING
    )
    
    print(f"Processing file: {context.file_path}")
    print(f"Fallback strategy: {config.fallback_strategy}")
    print(f"Confidence threshold: {config.confidence_threshold}")
    print()
    
    # Stage 1: Parsing - Success
    print("Stage 1: Document Parsing")
    try:
        parsing_data = {
            "text_content": [
                {"text": "Technical Specification Document", "type": "title"},
                {"text": "Purpose: This document describes the API specifications", "type": "body"},
                {"text": "Key Features:", "type": "heading"},
                {"text": "- RESTful API design", "type": "list_item"},
                {"text": "- JSON response format", "type": "list_item"},
                {"text": "- Authentication support", "type": "list_item"}
            ],
            "structure": {
                "sections": ["title", "purpose", "features"],
                "has_tables": False,
                "has_images": True
            }
        }
        
        manager.preserve_partial_result(
            context, ProcessingStage.PARSING, parsing_data, 0.9, "pdf_parser"
        )
        print("✓ Parsing completed successfully")
        print(f"  Confidence: 0.9")
        print(f"  Data extracted: {len(parsing_data['text_content'])} text elements")
        
    except Exception as e:
        print(f"✗ Parsing failed: {e}")
    
    print()
    
    # Stage 2: Visual Analysis - Failure with Fallback
    print("Stage 2: Visual Analysis")
    try:
        # Simulate failure in advanced visual analysis
        raise ProcessingError("AI-based image analysis failed due to model unavailability")
        
    except Exception as e:
        print(f"✗ Primary visual analysis failed: {e}")
        print("  Attempting fallback processing...")
        
        # Apply fallback
        visual_input_data = {
            "visual_elements": [
                {"id": "img1", "type": "image", "content": "diagram_data"},
                {"id": "img2", "type": "image", "content": "chart_data"}
            ]
        }
        
        fallback_result = manager.apply_fallback(
            context, ProcessingStage.VISUAL_ANALYSIS, e, visual_input_data
        )
        
        if fallback_result:
            print(f"✓ Fallback successful: {fallback_result.method_used}")
            print(f"  Confidence: {fallback_result.confidence}")
            print(f"  OCR results: {len(fallback_result.data.get('ocr_results', []))}")
        else:
            print("✗ All fallback methods failed")
    
    print()
    
    # Stage 3: Text Analysis - Partial Success
    print("Stage 3: Text Analysis")
    try:
        # Simulate partial success in text analysis
        text_analysis_data = {
            "document_title": "Technical Specification Document",
            "document_purpose": "This document describes the API specifications",
            # key_features extraction failed
            "extraction_confidence": {
                "document_title": 0.95,
                "document_purpose": 0.8,
                "key_features": 0.2  # Too low confidence
            }
        }
        
        manager.preserve_partial_result(
            context, ProcessingStage.TEXT_ANALYSIS, text_analysis_data, 0.7, "nlp_pipeline"
        )
        print("✓ Text analysis completed with partial results")
        print(f"  Title extracted: '{text_analysis_data['document_title']}'")
        print(f"  Purpose extracted: '{text_analysis_data['document_purpose']}'")
        print("  Key features extraction failed (low confidence)")
        
    except Exception as e:
        print(f"✗ Text analysis failed: {e}")
    
    print()
    
    # Stage 4: AI Processing - Failure with Rule-based Fallback
    print("Stage 4: AI Processing")
    try:
        # Simulate AI processing failure
        raise ExtractionError("Semantic extraction model timeout")
        
    except Exception as e:
        print(f"✗ AI processing failed: {e}")
        print("  Attempting rule-based fallback...")
        
        # Apply rule-based fallback
        ai_input_data = {
            "text_content": """
            Technical Specification Document
            Purpose: This document describes the API specifications for our new service.
            
            Key Features:
            - RESTful API design
            - JSON response format  
            - Authentication support
            - Rate limiting
            
            Parameters:
            - max_requests: 1000 per hour
            - timeout: 30 seconds
            - format: JSON
            """
        }
        
        fallback_result = manager.apply_fallback(
            context, ProcessingStage.AI_PROCESSING, e, ai_input_data
        )
        
        if fallback_result:
            print(f"✓ Rule-based fallback successful")
            print(f"  Confidence: {fallback_result.confidence}")
            print(f"  Fields extracted: {list(fallback_result.data.keys())}")
        else:
            print("✗ Rule-based fallback failed")
    
    print()
    
    # Stage 5: Correlation - Skip due to insufficient data
    print("Stage 5: Element Correlation")
    try:
        # Simulate correlation failure
        raise ProcessingError("Insufficient visual elements for correlation")
        
    except Exception as e:
        print(f"✗ Correlation failed: {e}")
        
        # Check if we should continue
        should_continue = manager.should_continue_processing(
            context, ProcessingStage.CORRELATION, e
        )
        
        if should_continue:
            print("  Skipping correlation stage, continuing with available data...")
        else:
            print("  Stopping processing due to critical failure")
    
    print()
    
    # Merge partial results
    print("=== Merging Partial Results ===")
    try:
        final_output = manager.merge_partial_results(context, config)
        
        print("✓ Successfully merged partial results")
        print(f"  Processing time: {final_output.metadata.processing_time:.2f} seconds")
        print(f"  Methods used: {', '.join(final_output.metadata.methods_used)}")
        print(f"  Stages completed: {', '.join(final_output.metadata.processing_stages)}")
        print()
        
        # Display extracted data
        print("Extracted Data:")
        for field_name, value in final_output.extracted_data.items():
            print(f"  {field_name}: {value}")
        print()
        
        # Display confidence scores
        print("Confidence Scores:")
        for score in final_output.confidence:
            print(f"  {score.field_name}: {score.score:.2f} ({score.method})")
            if score.details.get('fallback_applied'):
                print(f"    └─ Fallback method: {score.details.get('fallback_method')}")
        print()
        
        # Filter results by confidence
        print("=== Confidence Filtering ===")
        high_confidence_results = error_handler.filter_results_by_confidence(
            final_output.confidence, min_confidence=0.7
        )
        
        print(f"High confidence results (≥0.7): {len(high_confidence_results)}")
        for score in high_confidence_results:
            print(f"  {score.field_name}: {score.score:.2f}")
        
        medium_confidence_results = error_handler.filter_results_by_confidence(
            final_output.confidence, min_confidence=0.4
        )
        
        print(f"Medium confidence results (≥0.4): {len(medium_confidence_results)}")
        for score in medium_confidence_results:
            if score.score < 0.7:  # Only show medium confidence ones
                print(f"  {score.field_name}: {score.score:.2f}")
        
    except Exception as e:
        print(f"✗ Failed to merge partial results: {e}")
    
    print()
    
    # Demonstrate error response with partial results
    print("=== Error Response with Partial Results ===")
    final_error = ProcessingError("Critical processing failure")
    error_response = manager.create_partial_error_response(
        context, final_error, 
        error_type=ProcessingError.__name__, 
        error_code="4008",
        suggestions=["Check system resources", "Retry with simpler configuration"]
    )
    
    print(f"Error Code: {error_response.error_code}")
    print(f"Error Type: {error_response.error_type}")
    print(f"Message: {error_response.message}")
    print(f"Suggestions: {', '.join(error_response.suggestions)}")
    
    if error_response.partial_results:
        print(f"Partial results available: {len(error_response.partial_results.extracted_data)} fields")
        print("Available fields:", list(error_response.partial_results.extracted_data.keys()))
    
    print(f"Diagnostic info: {error_response.details.diagnostic_info}")


def demonstrate_fallback_strategies():
    """Demonstrate different fallback strategies."""
    print("\n=== Fallback Strategy Comparison ===\n")
    
    strategies = [FallbackStrategy.ERROR, FallbackStrategy.SKIP, FallbackStrategy.PARTIAL]
    
    for strategy in strategies:
        print(f"Strategy: {strategy.value.upper()}")
        
        config = ExtractionConfig(
            target_fields=[
                FieldDefinition(
                    name="title",
                    type=FieldType.STRING,
                    required=True,
                    description="Document title"
                )
            ],
            fallback_strategy=strategy
        )
        
        manager = PartialResultsManager()
        context = ProcessingContext(
            file_path="test.pdf",
            config=config,
            current_stage=ProcessingStage.AI_PROCESSING
        )
        
        error = ProcessingError("Simulated processing error")
        should_continue = manager.should_continue_processing(
            context, ProcessingStage.AI_PROCESSING, error
        )
        
        print(f"  Should continue processing: {should_continue}")
        
        if should_continue:
            print("  → Will attempt fallback methods or skip stage")
        else:
            print("  → Will stop processing and return error")
        
        print()


if __name__ == "__main__":
    # Run the main example
    simulate_processing_with_failures()
    
    # Demonstrate different fallback strategies
    demonstrate_fallback_strategies()
    
    print("=== Example Complete ===")
    print("\nThis example demonstrated:")
    print("• Preserving partial results when processing stages fail")
    print("• Applying fallback methods (OCR, rule-based extraction, etc.)")
    print("• Confidence-based result filtering")
    print("• Merging partial results into final output")
    print("• Different fallback strategies (ERROR, SKIP, PARTIAL)")
    print("• Error responses that include partial results")