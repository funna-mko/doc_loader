"""
Performance Integration Tests for Document Parser Library.

This module contains performance tests that measure processing speed,
memory usage, and scalability of the document processing pipeline.
"""

import time
import tempfile
import threading
from pathlib import Path
from typing import List, Dict, Any
from unittest.mock import patch, MagicMock
from concurrent.futures import ThreadPoolExecutor, as_completed

import pytest

# Try to import psutil, skip tests if not available
try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False
    psutil = None

from document_parser.parsers.factory import DocumentParserFactory, create_default_factory
from document_parser.ai.processing_engine import AIProcessingEngine
from document_parser.formatters.json_formatter import JSONFormatter
from document_parser.utils.config_loader import ConfigLoader
from document_parser.utils.metadata_collector import create_metadata_collector
from document_parser.models.config import ExtractionConfig, FieldDefinition, FieldType, FallbackStrategy
from document_parser.models.document import DocumentFormat
from document_parser.models.analysis import SemanticInfo


class PerformanceMonitor:
    """Utility class for monitoring performance metrics."""
    
    def __init__(self):
        self.start_time = None
        self.end_time = None
        self.start_memory = None
        self.end_memory = None
        self.peak_memory = None
        
    def start(self):
        """Start performance monitoring."""
        self.start_time = time.time()
        if PSUTIL_AVAILABLE:
            self.start_memory = psutil.Process().memory_info().rss / 1024 / 1024  # MB
            self.peak_memory = self.start_memory
        else:
            # Fallback values when psutil is not available
            self.start_memory = 50.0  # Mock value in MB
            self.peak_memory = self.start_memory
        
    def update_peak_memory(self):
        """Update peak memory usage."""
        if PSUTIL_AVAILABLE:
            current_memory = psutil.Process().memory_info().rss / 1024 / 1024  # MB
            if current_memory > self.peak_memory:
                self.peak_memory = current_memory
        else:
            # Mock memory increase for testing
            self.peak_memory += 5.0
    
    def stop(self):
        """Stop performance monitoring and return metrics."""
        self.end_time = time.time()
        if PSUTIL_AVAILABLE:
            self.end_memory = psutil.Process().memory_info().rss / 1024 / 1024  # MB
        else:
            # Mock end memory value
            self.end_memory = self.start_memory + 10.0
        
        return {
            'processing_time': self.end_time - self.start_time,
            'memory_start': self.start_memory,
            'memory_end': self.end_memory,
            'memory_peak': self.peak_memory,
            'memory_delta': self.end_memory - self.start_memory
        }


class TestPerformanceIntegration:
    """Performance integration tests.
    
    Note: If psutil is not available, memory measurements will use mock values.
    """
    
    @pytest.fixture
    def basic_config(self):
        """Create basic extraction configuration."""
        return ExtractionConfig(
            target_fields=[
                FieldDefinition(
                    name="document_title",
                    type=FieldType.STRING,
                    required=True,
                    description="Document title",
                    extraction_hints=["title", "heading"]
                ),
                FieldDefinition(
                    name="document_purpose",
                    type=FieldType.STRING,
                    required=False,
                    description="Document purpose",
                    extraction_hints=["purpose", "objective"]
                ),
                FieldDefinition(
                    name="functional_overview",
                    type=FieldType.ARRAY,
                    required=False,
                    description="Functional overview",
                    extraction_hints=["function", "feature"]
                )
            ],
            confidence_threshold=0.7,
            fallback_strategy=FallbackStrategy.PARTIAL
        )
    
    def create_large_mock_document(self, format: DocumentFormat, size_mb: float = 1.0):
        """Create a large mock document for performance testing."""
        from document_parser.models.document import (
            ParsedDocument, DocumentMetadata, DocumentStructure,
            TextContent, TextFormatting, BoundingBox, SemanticRole
        )
        from datetime import datetime
        
        # Calculate number of text elements needed for target size
        # Assume each text element is roughly 1KB
        num_elements = int(size_mb * 1024)
        
        metadata = DocumentMetadata(
            file_name=f"large_test_{format.value}.{format.value}",
            format=format,
            file_size=int(size_mb * 1024 * 1024),
            created_date=datetime.now(),
            modified_date=datetime.now()
        )
        
        text_content = []
        for i in range(num_elements):
            text_content.append(
                TextContent(
                    id=f"text_{i}",
                    text=f"This is text element {i} with some content for performance testing. " * 10,
                    formatting=TextFormatting(font_size=12),
                    position=BoundingBox(0, i * 20, 400, 15),
                    semantic_role=SemanticRole.BODY
                )
            )
        
        # Add a title element
        text_content.insert(0, TextContent(
            id="title",
            text="Large Document Performance Test",
            formatting=TextFormatting(font_size=18, is_bold=True),
            position=BoundingBox(0, 0, 400, 25),
            semantic_role=SemanticRole.BODY
        ))
        
        structure = DocumentStructure(
            sections=[],
            hierarchy={},
            page_count=max(1, num_elements // 50)  # Assume 50 elements per page
        )
        
        return ParsedDocument(
            metadata=metadata,
            text_content=text_content,
            visual_elements=[],
            structure=structure
        )
    
    def test_single_document_processing_performance(self, basic_config):
        """Test performance of processing a single document."""
        monitor = PerformanceMonitor()
        monitor.start()
        
        # Create components
        parser_factory = create_default_factory()
        ai_engine = AIProcessingEngine()
        formatter = JSONFormatter()
        metadata_collector = create_metadata_collector("1.0.0")
        
        # Create mock file
        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp:
            tmp.write(b'PK\x03\x04')  # ZIP header
            file_path = tmp.name
        
        try:
            # Process document
            parser = parser_factory.create_parser(file_path)
            
            with patch.object(parser, 'parse') as mock_parse:
                mock_parse.return_value = self.create_large_mock_document(DocumentFormat.EXCEL, 0.5)
                parsed_doc = parser.parse(file_path)
                monitor.update_peak_memory()
            
            with patch.object(ai_engine, 'extract_semantic_info') as mock_ai:
                mock_ai.return_value = SemanticInfo(
                    document_title="Large Document Performance Test",
                    document_purpose="Performance testing",
                    functional_overview=["Feature 1", "Feature 2"]
                )
                semantic_info = ai_engine.extract_semantic_info(parsed_doc, basic_config)
                monitor.update_peak_memory()
            
            # Format output
            doc_info = metadata_collector.collect_file_metadata(file_path)
            processing_metadata = metadata_collector.get_processing_metadata()
            formatted_output = formatter.format(semantic_info, basic_config)
            monitor.update_peak_memory()
            
            # Stop monitoring and check performance
            metrics = monitor.stop()
            
            # Performance assertions
            assert metrics['processing_time'] < 5.0
        
        finally:
            # Clean up temporary file
            Path(file_path).unlink(missing_ok=True)
    
    def test_large_document_processing_performance(self, basic_config):
        """Test performance with large documents."""
        monitor = PerformanceMonitor()
        monitor.start()
        
        # Create components
        ai_engine = AIProcessingEngine()
        formatter = JSONFormatter()
        metadata_collector = create_metadata_collector("1.0.0")
        
        # Create large mock document (5MB equivalent)
        large_doc = self.create_large_mock_document(DocumentFormat.EXCEL, 5.0)
        monitor.update_peak_memory()
        
        with patch.object(ai_engine, 'extract_semantic_info') as mock_ai:
            mock_ai.return_value = SemanticInfo(
                document_title="Large Document Performance Test",
                document_purpose="Testing large document processing",
                functional_overview=["Large scale processing", "Memory efficiency"]
            )
            
            semantic_info = ai_engine.extract_semantic_info(large_doc, basic_config)
            monitor.update_peak_memory()
        
        # Create mock file info for formatting
        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp:
            tmp.write(b'PK\x03\x04')
            file_path = tmp.name
        
        try:
            doc_info = metadata_collector.collect_file_metadata(file_path)
            processing_metadata = metadata_collector.get_processing_metadata()
            formatted_output = formatter.format(semantic_info, basic_config)
            monitor.update_peak_memory()
            
            metrics = monitor.stop()
            
            # Performance assertions for large documents
            assert metrics['processing_time'] < 15.0
        
        finally:
            # Clean up temporary file
            Path(file_path).unlink(missing_ok=True)
    
    def test_concurrent_document_processing(self, basic_config):
        """Test performance of concurrent document processing."""
        num_documents = 5
        results = []
        start_time = time.time()
        
        def process_document(doc_id: int) -> Dict[str, Any]:
            """Process a single document and return metrics."""
            monitor = PerformanceMonitor()
            monitor.start()
            
            # Create components
            parser_factory = create_default_factory()
            ai_engine = AIProcessingEngine()
            formatter = JSONFormatter()
            metadata_collector = create_metadata_collector("1.0.0")
            
            # Create mock file
            with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp:
                tmp.write(b'PK\x03\x04')
                file_path = tmp.name
            
            try:
                parser = parser_factory.create_parser(file_path)
                
                with patch.object(parser, 'parse') as mock_parse:
                    mock_parse.return_value = self.create_large_mock_document(DocumentFormat.EXCEL, 0.5)
                    parsed_doc = parser.parse(file_path)
                
                with patch.object(ai_engine, 'extract_semantic_info') as mock_ai:
                    mock_ai.return_value = SemanticInfo(
                        document_title=f"Concurrent Test Document {doc_id}",
                        document_purpose="Concurrent processing test",
                        functional_overview=[f"Feature {doc_id}"]
                    )
                    semantic_info = ai_engine.extract_semantic_info(parsed_doc, basic_config)
                
                doc_info = metadata_collector.collect_file_metadata(file_path)
                processing_metadata = metadata_collector.get_processing_metadata()
                formatted_output = formatter.format(semantic_info, basic_config)
                
                metrics = monitor.stop()
                metrics['doc_id'] = doc_id
                metrics['success'] = True
                return metrics
                
            except Exception as e:
                metrics = monitor.stop()
                metrics['doc_id'] = doc_id
                metrics['success'] = False
                metrics['error'] = str(e)
                return metrics
            finally:
                Path(file_path).unlink(missing_ok=True)
        
        # Process documents concurrently
        with ThreadPoolExecutor(max_workers=3) as executor:
            futures = [executor.submit(process_document, i) for i in range(num_documents)]
            
            for future in as_completed(futures):
                results.append(future.result())
        
        total_time = time.time() - start_time
        
        # Analyze results
        successful_results = [r for r in results if r['success']]
        assert len(successful_results) == num_documents, "Not all documents processed successfully"
        
        # Performance assertions
        avg_processing_time = sum(r['processing_time'] for r in successful_results) / len(successful_results)
        max_processing_time = max(r['processing_time'] for r in successful_results)
        
        assert total_time < 20.0, f"Concurrent processing took too long: {total_time:.2f}s"
        assert avg_processing_time < 8.0, f"Average processing time too high: {avg_processing_time:.2f}s"
        assert max_processing_time < 12.0, f"Max processing time too high: {max_processing_time:.2f}s"
    
    def test_memory_efficiency_with_multiple_documents(self, basic_config):
        """Test memory efficiency when processing multiple documents sequentially."""
        monitor = PerformanceMonitor()
        monitor.start()
        
        num_documents = 10
        memory_snapshots = []
        
        # Create components once
        parser_factory = create_default_factory()
        ai_engine = AIProcessingEngine()
        formatter = JSONFormatter()
        
        for i in range(num_documents):
            # Create new metadata collector for each document
            metadata_collector = create_metadata_collector("1.0.0")
            
            # Create mock file
            with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp:
                tmp.write(b'PK\x03\x04')
                file_path = tmp.name
            
            try:
                parser = parser_factory.create_parser(file_path)
                
                with patch.object(parser, 'parse') as mock_parse:
                    mock_parse.return_value = self.create_large_mock_document(DocumentFormat.EXCEL, 0.3)
                    parsed_doc = parser.parse(file_path)
                
                with patch.object(ai_engine, 'extract_semantic_info') as mock_ai:
                    mock_ai.return_value = SemanticInfo(
                        document_title=f"Memory Test Document {i}",
                        document_purpose="Memory efficiency test"
                    )
                    semantic_info = ai_engine.extract_semantic_info(parsed_doc, basic_config)
                
                doc_info = metadata_collector.collect_file_metadata(file_path)
                processing_metadata = metadata_collector.get_processing_metadata()
                formatted_output = formatter.format(semantic_info, basic_config)
                
                # Take memory snapshot
                current_memory = psutil.Process().memory_info().rss / 1024 / 1024  # MB
                memory_snapshots.append(current_memory)
                monitor.update_peak_memory()
                
                # Clean up references to help garbage collection
                del parsed_doc, semantic_info, formatted_output, metadata_collector
                
            finally:
                Path(file_path).unlink(missing_ok=True)
        
        metrics = monitor.stop()
        
        # Analyze memory usage patterns
        memory_growth = memory_snapshots[-1] - memory_snapshots[0]
        max_memory_increase = max(memory_snapshots) - memory_snapshots[0]
        
        # Memory efficiency assertions
        assert memory_growth < 50, f"Memory grew too much over multiple documents: {memory_growth:.2f}MB"
        assert max_memory_increase < 100, f"Peak memory increase too high: {max_memory_increase:.2f}MB"
        
        # Check for memory leaks (memory should not continuously grow)
        if len(memory_snapshots) >= 5:
            recent_avg = sum(memory_snapshots[-3:]) / 3
            early_avg = sum(memory_snapshots[:3]) / 3
            growth_rate = (recent_avg - early_avg) / len(memory_snapshots)
            assert growth_rate < 5, f"Potential memory leak detected: {growth_rate:.2f}MB per document"
    
    def test_configuration_complexity_performance(self):
        """Test performance impact of complex extraction configurations."""
        # Simple configuration
        simple_config = ExtractionConfig(
            target_fields=[
                FieldDefinition(
                    name="title",
                    type=FieldType.STRING,
                    required=True,
                    description="Title",
                    extraction_hints=["title"]
                )
            ],
            confidence_threshold=0.7,
            fallback_strategy=FallbackStrategy.PARTIAL
        )
        
        # Complex configuration
        complex_config = ExtractionConfig(
            target_fields=[
                FieldDefinition(
                    name=f"field_{i}",
                    type=FieldType.STRING,
                    required=False,
                    description=f"Field {i}",
                    extraction_hints=[f"hint_{j}" for j in range(10)]
                ) for i in range(20)
            ],
            confidence_threshold=0.8,
            fallback_strategy=FallbackStrategy.PARTIAL
        )
        
        def process_with_config(config: ExtractionConfig) -> float:
            """Process document with given configuration and return processing time."""
            start_time = time.time()
            
            ai_engine = AIProcessingEngine()
            formatter = JSONFormatter()
            metadata_collector = create_metadata_collector("1.0.0")
            
            # Create mock document
            mock_doc = self.create_large_mock_document(DocumentFormat.EXCEL, 0.5)
            
            with patch.object(ai_engine, 'extract_semantic_info') as mock_ai:
                mock_ai.return_value = SemanticInfo(
                    document_title="Configuration Performance Test",
                    custom_fields={f"field_{i}": f"value_{i}" for i in range(10)}
                )
                semantic_info = ai_engine.extract_semantic_info(mock_doc, config)
            
            # Create mock file for formatting
            with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp:
                tmp.write(b'PK\x03\x04')
                file_path = tmp.name
            
            try:
                doc_info = metadata_collector.collect_file_metadata(file_path)
                processing_metadata = metadata_collector.get_processing_metadata()
                formatted_output = formatter.format(semantic_info, config)
                
                return time.time() - start_time
            finally:
                Path(file_path).unlink(missing_ok=True)
        
        # Test both configurations
        simple_time = process_with_config(simple_config)
        complex_time = process_with_config(complex_config)
        
        # Performance assertions
        assert simple_time < 3.0, f"Simple configuration took too long: {simple_time:.2f}s"
        assert complex_time < 8.0, f"Complex configuration took too long: {complex_time:.2f}s"
        
        # Complex configuration should not be more than 3x slower than simple
        performance_ratio = complex_time / simple_time
        assert performance_ratio < 3.0, f"Complex config too much slower than simple: {performance_ratio:.2f}x"
    
    def test_error_handling_performance_impact(self, basic_config):
        """Test that error handling doesn't significantly impact performance."""
        monitor = PerformanceMonitor()
        
        def process_with_errors():
            """Process document with simulated errors."""
            monitor.start()
            
            ai_engine = AIProcessingEngine()
            formatter = JSONFormatter()
            
            mock_doc = self.create_large_mock_document(DocumentFormat.EXCEL, 0.5)
            
            # Simulate processing with some failures
            with patch.object(ai_engine, 'extract_semantic_info') as mock_ai:
                # Simulate partial failure in AI processing
                mock_ai.return_value = SemanticInfo(
                    document_title="Error Test Document",
                    document_purpose=None,  # Simulate missing extraction
                    custom_fields={"processing_errors": ["Failed to extract purpose"]}
                )
                semantic_info = ai_engine.extract_semantic_info(mock_doc, basic_config)
            
            # Continue processing despite errors
            with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp:
                tmp.write(b'PK\x03\x04')
                file_path = tmp.name
            
            try:
                metadata_collector = create_metadata_collector("1.0.0")
                doc_info = metadata_collector.collect_file_metadata(file_path)
                processing_metadata = metadata_collector.get_processing_metadata()
                formatted_output = formatter.format(semantic_info, basic_config)
                
                return monitor.stop()
            finally:
                Path(file_path).unlink(missing_ok=True)
        
        def process_without_errors():
            """Process document without errors."""
            monitor.start()
            
            ai_engine = AIProcessingEngine()
            formatter = JSONFormatter()
            
            mock_doc = self.create_large_mock_document(DocumentFormat.EXCEL, 0.5)
            
            with patch.object(ai_engine, 'extract_semantic_info') as mock_ai:
                mock_ai.return_value = SemanticInfo(
                    document_title="Success Test Document",
                    document_purpose="Testing successful processing"
                )
                semantic_info = ai_engine.extract_semantic_info(mock_doc, basic_config)
            
            with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp:
                tmp.write(b'PK\x03\x04')
                file_path = tmp.name
            
            try:
                metadata_collector = create_metadata_collector("1.0.0")
                doc_info = metadata_collector.collect_file_metadata(file_path)
                processing_metadata = metadata_collector.get_processing_metadata()
                formatted_output = formatter.format(semantic_info, basic_config)
                
                return monitor.stop()
            finally:
                Path(file_path).unlink(missing_ok=True)
        
        # Test both scenarios
        error_metrics = process_with_errors()
        success_metrics = process_without_errors()
        
        # Error handling should not significantly impact performance
        performance_impact = error_metrics['processing_time'] / success_metrics['processing_time']
        assert performance_impact < 1.5, f"Error handling has too much performance impact: {performance_impact:.2f}x"
        
        # Both should complete in reasonable time
        assert error_metrics['processing_time'] < 5.0, f"Error case took too long: {error_metrics['processing_time']:.2f}s"
        assert success_metrics['processing_time'] < 5.0, f"Success case took too long: {success_metrics['processing_time']:.2f}s"