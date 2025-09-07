"""Example demonstrating metadata collection functionality."""

import json
import time
import tempfile
from pathlib import Path

from document_parser.utils.metadata_collector import create_metadata_collector
from document_parser.utils.exceptions import DocumentParserError


def demonstrate_basic_metadata_collection():
    """Demonstrate basic metadata collection features."""
    print("=== Basic Metadata Collection Demo ===")
    
    # Create a metadata collector
    collector = create_metadata_collector("1.0.0")
    print(f"Created collector with operation ID: {collector.operation_id}")
    
    # Create a temporary test file
    with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp:
        tmp.write(b"Sample Excel content for testing")
        test_file = tmp.name
    
    try:
        # Collect file metadata
        print(f"\nCollecting metadata for: {Path(test_file).name}")
        doc_info = collector.collect_file_metadata(test_file)
        
        print(f"File format: {doc_info.format}")
        print(f"File size: {doc_info.size} bytes")
        print(f"Processed at: {doc_info.processed_at}")
        print(f"Processing version: {doc_info.processing_version}")
        
    finally:
        Path(test_file).unlink()


def demonstrate_processing_stages():
    """Demonstrate processing stage tracking."""
    print("\n=== Processing Stages Demo ===")
    
    collector = create_metadata_collector("1.0.0")
    
    # Simulate document parsing stage
    print("Starting document parsing stage...")
    collector.start_stage("document_parsing")
    collector.record_method_used("openpyxl")
    collector.record_method_used("python-docx")
    time.sleep(0.5)  # Simulate processing time
    collector.end_current_stage()
    print("Document parsing completed")
    
    # Simulate visual analysis stage
    print("Starting visual analysis stage...")
    collector.start_stage("visual_analysis")
    collector.record_method_used("opencv")
    collector.record_method_used("pytesseract")
    collector.record_ai_model_used("tesseract-ocr")
    time.sleep(0.3)
    collector.end_current_stage()
    print("Visual analysis completed")
    
    # Simulate AI processing stage
    print("Starting AI processing stage...")
    collector.start_stage("ai_processing")
    collector.record_ai_model_used("spacy")
    collector.record_ai_model_used("transformers")
    collector.record_method_used("nlp_pipeline")
    time.sleep(0.4)
    collector.end_current_stage()
    print("AI processing completed")
    
    # Get processing metadata
    metadata = collector.get_processing_metadata()
    print(f"\nTotal processing time: {metadata.processing_time:.2f} seconds")
    print(f"Methods used: {', '.join(metadata.methods_used)}")
    print(f"AI models used: {', '.join(metadata.ai_models_used)}")
    print(f"Processing stages: {', '.join(metadata.processing_stages)}")


def demonstrate_error_handling():
    """Demonstrate error handling in metadata collection."""
    print("\n=== Error Handling Demo ===")
    
    collector = create_metadata_collector("1.0.0")
    
    # Simulate successful stage
    collector.start_stage("successful_parsing")
    collector.record_method_used("parser")
    time.sleep(0.2)
    collector.end_current_stage()
    
    # Simulate failed stage
    collector.start_stage("failed_analysis")
    collector.record_method_used("analyzer")
    time.sleep(0.1)
    collector.end_current_stage(success=False, error_message="OCR processing failed")
    
    # Simulate recovery stage
    collector.start_stage("fallback_processing")
    collector.record_method_used("fallback_analyzer")
    time.sleep(0.15)
    collector.end_current_stage()
    
    # Get stage summary
    summary = collector.get_stage_summary()
    print(f"Total stages: {summary['total_stages']}")
    print(f"Successful stages: {summary['successful_stages']}")
    print(f"Failed stages: {summary['failed_stages']}")
    print(f"Total duration: {summary['total_duration']:.2f} seconds")
    
    print("\nStage details:")
    for stage in summary['stages']:
        status = "✓" if stage['success'] else "✗"
        print(f"  {status} {stage['name']}: {stage['duration']:.2f}s")
        if not stage['success'] and 'error' in stage:
            print(f"    Error: {stage['error']}")


def demonstrate_traceability():
    """Demonstrate traceability information collection."""
    print("\n=== Traceability Demo ===")
    
    collector = create_metadata_collector("1.0.0")
    
    # Create a test file
    with tempfile.NamedTemporaryFile(suffix='.docx', delete=False) as tmp:
        tmp.write(b"Sample Word document content")
        test_file = tmp.name
    
    try:
        # Simulate processing
        collector.start_stage("document_analysis")
        collector.record_method_used("python-docx")
        collector.record_ai_model_used("spacy")
        time.sleep(0.3)
        collector.end_current_stage()
        
        # Get traceability information
        traceability = collector.get_traceability_info(test_file)
        
        print(f"Operation ID: {traceability.operation_id}")
        print(f"Input file: {Path(traceability.input_file).name}")
        print(f"Processing version: {traceability.processing_version}")
        print(f"Total processing time: {traceability.total_processing_time:.2f}s")
        print(f"System platform: {traceability.system_info['platform']}")
        print(f"Python version: {traceability.system_info['python_version']}")
        
        print(f"\nProcessing stages ({len(traceability.stages)}):")
        for stage in traceability.stages:
            print(f"  - {stage.name}: {stage.duration:.2f}s")
            if stage.methods_used:
                print(f"    Methods: {', '.join(stage.methods_used)}")
            if stage.ai_models_used:
                print(f"    AI Models: {', '.join(stage.ai_models_used)}")
        
    finally:
        Path(test_file).unlink()


def demonstrate_traceability_export():
    """Demonstrate exporting traceability logs."""
    print("\n=== Traceability Export Demo ===")
    
    collector = create_metadata_collector("1.0.0")
    
    # Create test files
    with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as input_tmp:
        input_tmp.write(b"Sample PDF content")
        input_file = input_tmp.name
    
    with tempfile.NamedTemporaryFile(suffix='.json', delete=False) as output_tmp:
        output_file = output_tmp.name
    
    try:
        # Simulate complex processing workflow
        collector.start_stage("pdf_parsing")
        collector.record_method_used("PyPDF2")
        collector.record_method_used("pdfplumber")
        time.sleep(0.2)
        collector.end_current_stage()
        
        collector.start_stage("image_extraction")
        collector.record_method_used("pdf2image")
        collector.record_method_used("opencv")
        time.sleep(0.3)
        collector.end_current_stage()
        
        collector.start_stage("ocr_processing")
        collector.record_method_used("pytesseract")
        collector.record_ai_model_used("tesseract")
        time.sleep(0.4)
        collector.end_current_stage()
        
        collector.start_stage("semantic_analysis")
        collector.record_ai_model_used("spacy")
        collector.record_ai_model_used("transformers")
        collector.record_method_used("nlp_pipeline")
        time.sleep(0.5)
        collector.end_current_stage()
        
        # Export traceability log
        collector.export_traceability_log(output_file, input_file)
        print(f"Traceability log exported to: {Path(output_file).name}")
        
        # Read and display the exported log
        with open(output_file, 'r', encoding='utf-8') as f:
            log_data = json.load(f)
        
        print(f"\nExported log summary:")
        print(f"Operation ID: {log_data['operation_id']}")
        print(f"Total processing time: {log_data['total_processing_time']:.2f}s")
        print(f"Number of stages: {len(log_data['stages'])}")
        
        print(f"\nStage breakdown:")
        for stage in log_data['stages']:
            print(f"  {stage['name']}: {stage['duration']:.2f}s")
            if stage['methods_used']:
                print(f"    Methods: {', '.join(stage['methods_used'])}")
            if stage['ai_models_used']:
                print(f"    AI Models: {', '.join(stage['ai_models_used'])}")
        
    finally:
        Path(input_file).unlink()
        Path(output_file).unlink()


def demonstrate_error_scenarios():
    """Demonstrate error handling scenarios."""
    print("\n=== Error Scenarios Demo ===")
    
    collector = create_metadata_collector("1.0.0")
    
    # Test with nonexistent file
    try:
        collector.collect_file_metadata("/nonexistent/file.xlsx")
    except DocumentParserError as e:
        print(f"Expected error for nonexistent file: {e}")
    
    # Test export to invalid path
    try:
        collector.export_traceability_log("/invalid/path/log.json", "input.xlsx")
    except DocumentParserError as e:
        print(f"Expected error for invalid export path: {e}")


def main():
    """Run all metadata collection demonstrations."""
    print("Document Parser Library - Metadata Collection Examples")
    print("=" * 60)
    
    try:
        demonstrate_basic_metadata_collection()
        demonstrate_processing_stages()
        demonstrate_error_handling()
        demonstrate_traceability()
        demonstrate_traceability_export()
        demonstrate_error_scenarios()
        
        print("\n" + "=" * 60)
        print("All metadata collection examples completed successfully!")
        
    except Exception as e:
        print(f"\nError running examples: {e}")
        raise


if __name__ == "__main__":
    main()