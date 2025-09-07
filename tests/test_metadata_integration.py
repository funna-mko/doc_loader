"""Integration tests for metadata collection with other components."""

import tempfile
import time
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from document_parser.utils.metadata_collector import create_metadata_collector
from document_parser.models.analysis import ProcessingMetadata, DocumentInfo
from document_parser.models.document import DocumentMetadata, DocumentFormat
from document_parser.utils.exceptions import DocumentParserError


class TestMetadataIntegrationWithParsers:
    """Test metadata collection integration with document parsers."""
    
    def test_metadata_with_excel_parser_simulation(self):
        """Test metadata collection during Excel parsing simulation."""
        collector = create_metadata_collector("1.0.0")
        
        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp:
            tmp.write(b"Excel test content")
            file_path = tmp.name
        
        try:
            # Collect file metadata
            doc_info = collector.collect_file_metadata(file_path)
            assert doc_info.format == "excel"
            
            # Simulate Excel parsing stages
            collector.start_stage("excel_file_loading")
            collector.record_method_used("openpyxl")
            time.sleep(0.1)
            collector.end_current_stage()
            
            collector.start_stage("worksheet_analysis")
            collector.record_method_used("openpyxl.worksheet")
            time.sleep(0.1)
            collector.end_current_stage()
            
            collector.start_stage("cell_extraction")
            collector.record_method_used("openpyxl.cell")
            time.sleep(0.1)
            collector.end_current_stage()
            
            collector.start_stage("chart_extraction")
            collector.record_method_used("openpyxl.chart")
            time.sleep(0.1)
            collector.end_current_stage()
            
            # Get final metadata
            metadata = collector.get_processing_metadata()
            
            assert len(metadata.processing_stages) == 4
            assert "excel_file_loading" in metadata.processing_stages
            assert "worksheet_analysis" in metadata.processing_stages
            assert "cell_extraction" in metadata.processing_stages
            assert "chart_extraction" in metadata.processing_stages
            assert len(metadata.methods_used) == 4
            assert all("openpyxl" in method for method in metadata.methods_used)
            
        finally:
            Path(file_path).unlink()
    
    def test_metadata_with_visual_analysis_simulation(self):
        """Test metadata collection during visual analysis simulation."""
        collector = create_metadata_collector("1.0.0")
        
        # Simulate visual analysis workflow
        collector.start_stage("image_preprocessing")
        collector.record_method_used("opencv")
        collector.record_method_used("pillow")
        time.sleep(0.1)
        collector.end_current_stage()
        
        collector.start_stage("ocr_processing")
        collector.record_method_used("pytesseract")
        collector.record_ai_model_used("tesseract")
        time.sleep(0.15)
        collector.end_current_stage()
        
        collector.start_stage("image_analysis")
        collector.record_method_used("opencv.contours")
        collector.record_method_used("opencv.morphology")
        time.sleep(0.12)
        collector.end_current_stage()
        
        collector.start_stage("element_detection")
        collector.record_ai_model_used("yolo")
        collector.record_method_used("object_detection")
        time.sleep(0.08)
        collector.end_current_stage()
        
        metadata = collector.get_processing_metadata()
        
        assert len(metadata.processing_stages) == 4
        assert len(metadata.methods_used) == 6
        assert len(metadata.ai_models_used) == 2
        assert "tesseract" in metadata.ai_models_used
        assert "yolo" in metadata.ai_models_used
    
    def test_metadata_with_ai_processing_simulation(self):
        """Test metadata collection during AI processing simulation."""
        collector = create_metadata_collector("1.0.0")
        
        # Simulate AI processing workflow
        collector.start_stage("text_preprocessing")
        collector.record_method_used("spacy.tokenizer")
        collector.record_ai_model_used("spacy")
        time.sleep(0.1)
        collector.end_current_stage()
        
        collector.start_stage("semantic_analysis")
        collector.record_method_used("nlp_pipeline")
        collector.record_ai_model_used("transformers")
        collector.record_ai_model_used("bert")
        time.sleep(0.2)
        collector.end_current_stage()
        
        collector.start_stage("entity_extraction")
        collector.record_method_used("named_entity_recognition")
        collector.record_ai_model_used("spacy.ner")
        time.sleep(0.15)
        collector.end_current_stage()
        
        collector.start_stage("relationship_analysis")
        collector.record_method_used("dependency_parsing")
        collector.record_ai_model_used("spacy.parser")
        time.sleep(0.1)
        collector.end_current_stage()
        
        metadata = collector.get_processing_metadata()
        
        assert len(metadata.processing_stages) == 4
        assert "semantic_analysis" in metadata.processing_stages
        assert "entity_extraction" in metadata.processing_stages
        assert len(metadata.ai_models_used) >= 4
        assert "transformers" in metadata.ai_models_used
        assert "bert" in metadata.ai_models_used


class TestMetadataIntegrationWithErrorHandling:
    """Test metadata collection integration with error handling."""
    
    def test_metadata_with_partial_failures(self):
        """Test metadata collection when some stages fail."""
        collector = create_metadata_collector("1.0.0")
        
        # Successful stage
        collector.start_stage("document_loading")
        collector.record_method_used("file_reader")
        time.sleep(0.1)
        collector.end_current_stage()
        
        # Failed stage
        collector.start_stage("ocr_processing")
        collector.record_method_used("pytesseract")
        collector.record_ai_model_used("tesseract")
        time.sleep(0.05)
        collector.end_current_stage(success=False, error_message="OCR failed: low image quality")
        
        # Recovery stage
        collector.start_stage("fallback_text_extraction")
        collector.record_method_used("simple_text_extractor")
        time.sleep(0.08)
        collector.end_current_stage()
        
        # Another failed stage
        collector.start_stage("advanced_analysis")
        collector.record_ai_model_used("custom_model")
        time.sleep(0.03)
        collector.end_current_stage(success=False, error_message="Model not available")
        
        summary = collector.get_stage_summary()
        
        assert summary["total_stages"] == 4
        assert summary["successful_stages"] == 2
        assert summary["failed_stages"] == 2
        
        # Check that failed stages have error information
        failed_stages = [s for s in summary["stages"] if not s["success"]]
        assert len(failed_stages) == 2
        assert any("OCR failed" in s.get("error", "") for s in failed_stages)
        assert any("Model not available" in s.get("error", "") for s in failed_stages)
    
    def test_metadata_with_exception_handling(self):
        """Test metadata collection when exceptions occur."""
        collector = create_metadata_collector("1.0.0")
        
        collector.start_stage("risky_operation")
        collector.record_method_used("risky_method")
        
        try:
            # Simulate an exception during processing
            time.sleep(0.05)
            raise ValueError("Simulated processing error")
        except ValueError as e:
            collector.end_current_stage(success=False, error_message=str(e))
        
        # Continue with recovery
        collector.start_stage("error_recovery")
        collector.record_method_used("recovery_method")
        time.sleep(0.1)
        collector.end_current_stage()
        
        summary = collector.get_stage_summary()
        
        assert summary["total_stages"] == 2
        assert summary["successful_stages"] == 1
        assert summary["failed_stages"] == 1
        
        failed_stage = next(s for s in summary["stages"] if not s["success"])
        assert "Simulated processing error" in failed_stage["error"]


class TestMetadataIntegrationWithOutputFormatting:
    """Test metadata collection integration with output formatting."""
    
    def test_metadata_in_formatted_output(self):
        """Test that metadata is properly included in formatted output."""
        collector = create_metadata_collector("1.0.0")
        
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp:
            tmp.write(b"PDF test content")
            file_path = tmp.name
        
        try:
            # Collect file metadata
            doc_info = collector.collect_file_metadata(file_path)
            
            # Simulate processing
            collector.start_stage("pdf_parsing")
            collector.record_method_used("PyPDF2")
            time.sleep(0.1)
            collector.end_current_stage()
            
            collector.start_stage("text_extraction")
            collector.record_method_used("pdfplumber")
            time.sleep(0.1)
            collector.end_current_stage()
            
            # Get processing metadata
            processing_metadata = collector.get_processing_metadata()
            
            # Verify that all components are present for output formatting
            assert isinstance(doc_info, DocumentInfo)
            assert isinstance(processing_metadata, ProcessingMetadata)
            
            # Verify doc_info has all required fields
            assert doc_info.file_name is not None
            assert doc_info.format == "pdf"
            assert doc_info.size > 0
            assert doc_info.processed_at is not None
            assert doc_info.processing_version == "1.0.0"
            
            # Verify processing_metadata has all required fields
            assert processing_metadata.processing_time >= 0
            assert len(processing_metadata.methods_used) == 2
            assert processing_metadata.ai_models_used == []
            assert len(processing_metadata.processing_stages) == 2
            assert processing_metadata.timestamp is not None
            assert processing_metadata.version == "1.0.0"
            
        finally:
            Path(file_path).unlink()


class TestMetadataIntegrationWithConfiguration:
    """Test metadata collection integration with configuration systems."""
    
    def test_metadata_with_different_configurations(self):
        """Test metadata collection with different processing configurations."""
        # Test with basic configuration
        basic_collector = create_metadata_collector("1.0.0")
        basic_collector.start_stage("basic_processing")
        basic_collector.record_method_used("basic_method")
        time.sleep(0.05)
        basic_collector.end_current_stage()
        
        basic_metadata = basic_collector.get_processing_metadata()
        
        # Test with advanced configuration
        advanced_collector = create_metadata_collector("2.0.0")
        advanced_collector.start_stage("advanced_processing")
        advanced_collector.record_method_used("advanced_method")
        advanced_collector.record_ai_model_used("advanced_model")
        time.sleep(0.05)
        advanced_collector.end_current_stage()
        
        advanced_metadata = advanced_collector.get_processing_metadata()
        
        # Verify different configurations produce different metadata
        assert basic_metadata.version == "1.0.0"
        assert advanced_metadata.version == "2.0.0"
        assert basic_metadata.ai_models_used == []
        assert len(advanced_metadata.ai_models_used) == 1
        assert "advanced_model" in advanced_metadata.ai_models_used


class TestMetadataPerformanceAndScalability:
    """Test metadata collection performance and scalability."""
    
    def test_metadata_with_many_stages(self):
        """Test metadata collection with many processing stages."""
        collector = create_metadata_collector("1.0.0")
        
        # Create many stages to test scalability
        num_stages = 50
        for i in range(num_stages):
            collector.start_stage(f"stage_{i}")
            collector.record_method_used(f"method_{i}")
            if i % 5 == 0:  # Add AI model every 5th stage
                collector.record_ai_model_used(f"ai_model_{i}")
            time.sleep(0.001)  # Very small delay
            collector.end_current_stage()
        
        metadata = collector.get_processing_metadata()
        summary = collector.get_stage_summary()
        
        assert len(metadata.processing_stages) == num_stages
        assert len(metadata.methods_used) == num_stages
        assert len(metadata.ai_models_used) == 10  # Every 5th stage
        assert summary["total_stages"] == num_stages
        assert summary["successful_stages"] == num_stages
        assert summary["failed_stages"] == 0
    
    def test_metadata_memory_efficiency(self):
        """Test that metadata collection doesn't consume excessive memory."""
        collector = create_metadata_collector("1.0.0")
        
        # Create stages with large method lists
        for i in range(10):
            collector.start_stage(f"memory_test_stage_{i}")
            
            # Add many methods and models
            for j in range(20):
                collector.record_method_used(f"method_{i}_{j}")
                collector.record_ai_model_used(f"model_{i}_{j}")
            
            time.sleep(0.001)
            collector.end_current_stage()
        
        # Verify that duplicate methods/models are not stored multiple times
        metadata = collector.get_processing_metadata()
        
        # Should have 200 unique methods (10 stages * 20 methods each)
        assert len(metadata.methods_used) == 200
        # Should have 200 unique AI models (10 stages * 20 models each)
        assert len(metadata.ai_models_used) == 200
        
        # Verify no duplicates
        assert len(set(metadata.methods_used)) == len(metadata.methods_used)
        assert len(set(metadata.ai_models_used)) == len(metadata.ai_models_used)