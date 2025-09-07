#!/usr/bin/env python3
"""
Batch Processing Example

This example demonstrates how to process multiple documents efficiently
using the Document Parser Library's batch processing capabilities.
"""

import json
import logging
from pathlib import Path
from typing import Dict, Any

from document_parser import DocumentParserLibrary
from document_parser.models.analysis import FormattedOutput, ErrorResponse


def setup_logging():
    """Setup logging to see processing details."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )


def process_document_batch():
    """Example of processing multiple documents with the same configuration."""
    print("=== Batch Processing Example ===")
    
    # Create library instance
    library = DocumentParserLibrary()
    
    # Define documents to process
    documents = [
        "documents/technical_spec_v1.xlsx",
        "documents/technical_spec_v2.xlsx", 
        "documents/user_manual.docx",
        "documents/analysis_report.pdf",
        "documents/meeting_minutes.docx"
    ]
    
    # Process all documents with technical specification configuration
    print(f"Processing {len(documents)} documents...")
    results = library.parse_multiple_documents(
        file_paths=documents,
        config_path="config_samples/technical_specification.json",
        output_directory="output/batch_results"
    )
    
    # Analyze results
    successful = []
    failed = []
    
    for file_path, result in results.items():
        if isinstance(result, FormattedOutput):
            successful.append(file_path)
            print(f"✓ {Path(file_path).name}: Successfully processed")
        else:
            failed.append((file_path, result))
            print(f"✗ {Path(file_path).name}: {result.message}")
    
    print(f"\nBatch processing completed:")
    print(f"  Successful: {len(successful)}/{len(documents)}")
    print(f"  Failed: {len(failed)}/{len(documents)}")
    
    return results


def process_different_document_types():
    """Example of processing different document types with appropriate configurations."""
    print("\n=== Processing Different Document Types ===")
    
    library = DocumentParserLibrary()
    
    # Define document-specific configurations
    document_configs = [
        ("documents/technical_spec.xlsx", "config_samples/technical_specification.json"),
        ("documents/business_process.docx", "config_samples/business_process.json"),
        ("documents/analysis_report.pdf", "config_samples/data_analysis_report.json"),
        ("documents/user_manual.docx", "config_samples/user_manual.json"),
        ("documents/meeting_minutes.docx", "config_samples/meeting_minutes.json"),
        ("documents/financial_report.xlsx", "config_samples/financial_report.json")
    ]
    
    results = {}
    
    for document_path, config_path in document_configs:
        print(f"Processing {Path(document_path).name} with {Path(config_path).name}...")
        
        # Create output filename based on document name
        output_filename = f"{Path(document_path).stem}_extracted.json"
        output_path = f"output/typed_results/{output_filename}"
        
        # Process document
        result = library.parse_document(
            file_path=document_path,
            config_path=config_path,
            output_path=output_path
        )
        
        results[document_path] = result
        
        if isinstance(result, FormattedOutput):
            print(f"  ✓ Success - {len(result.extracted_data)} fields extracted")
        else:
            print(f"  ✗ Failed - {result.error_type}: {result.message}")
    
    return results


def process_with_custom_configurations():
    """Example of processing documents with dynamically created configurations."""
    print("\n=== Processing with Custom Configurations ===")
    
    library = DocumentParserLibrary()
    
    # Define custom configurations for specific needs
    custom_configs = {
        "extract_contacts": {
            "target_fields": [
                {
                    "name": "contact_persons",
                    "type": "array",
                    "required": False,
                    "description": "Contact persons mentioned in the document",
                    "extraction_hints": ["contact", "person", "name", "email", "phone", "連絡先"]
                },
                {
                    "name": "organizations",
                    "type": "array",
                    "required": False,
                    "description": "Organizations or companies mentioned",
                    "extraction_hints": ["company", "organization", "corporation", "会社", "組織"]
                }
            ],
            "confidence_threshold": 0.5,
            "fallback_strategy": "partial"
        },
        
        "extract_dates_events": {
            "target_fields": [
                {
                    "name": "important_dates",
                    "type": "array",
                    "required": False,
                    "description": "Important dates and deadlines",
                    "extraction_hints": ["date", "deadline", "due", "schedule", "日付", "期限"]
                },
                {
                    "name": "events",
                    "type": "array",
                    "required": False,
                    "description": "Events or milestones mentioned",
                    "extraction_hints": ["event", "milestone", "meeting", "conference", "イベント"]
                }
            ],
            "confidence_threshold": 0.6,
            "fallback_strategy": "partial"
        }
    }
    
    documents = [
        "documents/project_plan.xlsx",
        "documents/contract.docx",
        "documents/event_schedule.pdf"
    ]
    
    results = {}
    
    for document in documents:
        for config_name, config in custom_configs.items():
            print(f"Processing {Path(document).name} for {config_name}...")
            
            output_path = f"output/custom_results/{Path(document).stem}_{config_name}.json"
            
            result = library.parse_document(
                file_path=document,
                config=config,
                output_path=output_path
            )
            
            results[f"{document}_{config_name}"] = result
            
            if isinstance(result, FormattedOutput):
                extracted_count = sum(1 for v in result.extracted_data.values() if v)
                print(f"  ✓ Success - {extracted_count} fields with data")
            else:
                print(f"  ✗ Failed - {result.message}")
    
    return results


def analyze_batch_results(results: Dict[str, Any]):
    """Analyze and summarize batch processing results."""
    print("\n=== Batch Results Analysis ===")
    
    total_documents = len(results)
    successful_documents = sum(1 for r in results.values() if isinstance(r, FormattedOutput))
    failed_documents = total_documents - successful_documents
    
    print(f"Total documents processed: {total_documents}")
    print(f"Successful extractions: {successful_documents}")
    print(f"Failed extractions: {failed_documents}")
    print(f"Success rate: {(successful_documents/total_documents)*100:.1f}%")
    
    # Analyze error types
    error_types = {}
    for result in results.values():
        if isinstance(result, ErrorResponse):
            error_type = result.error_type
            error_types[error_type] = error_types.get(error_type, 0) + 1
    
    if error_types:
        print("\nError breakdown:")
        for error_type, count in error_types.items():
            print(f"  {error_type}: {count} documents")
    
    # Analyze extraction completeness
    field_extraction_stats = {}
    for result in results.values():
        if isinstance(result, FormattedOutput):
            for field_name, value in result.extracted_data.items():
                if field_name not in field_extraction_stats:
                    field_extraction_stats[field_name] = {"found": 0, "total": 0}
                
                field_extraction_stats[field_name]["total"] += 1
                if value and value != "":
                    field_extraction_stats[field_name]["found"] += 1
    
    if field_extraction_stats:
        print("\nField extraction success rates:")
        for field_name, stats in field_extraction_stats.items():
            success_rate = (stats["found"] / stats["total"]) * 100
            print(f"  {field_name}: {success_rate:.1f}% ({stats['found']}/{stats['total']})")


def save_batch_summary(results: Dict[str, Any], output_path: str):
    """Save a summary of batch processing results."""
    summary = {
        "processing_summary": {
            "total_documents": len(results),
            "successful": sum(1 for r in results.values() if isinstance(r, FormattedOutput)),
            "failed": sum(1 for r in results.values() if isinstance(r, ErrorResponse))
        },
        "results": {}
    }
    
    for file_path, result in results.items():
        if isinstance(result, FormattedOutput):
            summary["results"][file_path] = {
                "status": "success",
                "fields_extracted": len(result.extracted_data),
                "processing_time": result.metadata.processing_time,
                "confidence_scores": [score.score for score in result.confidence]
            }
        else:
            summary["results"][file_path] = {
                "status": "failed",
                "error_type": result.error_type,
                "error_message": result.message
            }
    
    # Save summary
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(summary, f, indent=2, ensure_ascii=False, default=str)
    
    print(f"\nBatch summary saved to: {output_path}")


def main():
    """Run all batch processing examples."""
    print("Document Parser Library - Batch Processing Examples")
    print("=" * 60)
    
    # Setup logging
    setup_logging()
    
    # Create output directories
    Path("output/batch_results").mkdir(parents=True, exist_ok=True)
    Path("output/typed_results").mkdir(parents=True, exist_ok=True)
    Path("output/custom_results").mkdir(parents=True, exist_ok=True)
    
    try:
        # Run examples
        print("Note: These examples require actual document files to process.")
        print("Create sample documents or modify paths to existing files.\n")
        
        # Example 1: Basic batch processing
        batch_results = process_document_batch()
        
        # Example 2: Different document types
        typed_results = process_different_document_types()
        
        # Example 3: Custom configurations
        custom_results = process_with_custom_configurations()
        
        # Combine all results for analysis
        all_results = {**batch_results, **typed_results, **custom_results}
        
        # Analyze results
        analyze_batch_results(all_results)
        
        # Save summary
        save_batch_summary(all_results, "output/batch_processing_summary.json")
        
        print("\n" + "=" * 60)
        print("Batch processing examples completed!")
        print("Check the output directories for results and summaries.")
        
    except Exception as e:
        print(f"\nError running batch processing examples: {e}")
        print("Make sure you have the required document files and configurations.")


if __name__ == "__main__":
    main()