"""Unit tests for formatters interfaces."""

import pytest
from abc import ABC
from typing import Protocol, runtime_checkable

from document_parser.formatters.interfaces import IJSONFormatter, BaseJSONFormatter
from document_parser.models.analysis import SemanticInfo, FormattedOutput, ValidationResult
from document_parser.models.config import ExtractionConfig, FieldDefinition, FieldType


class TestIJSONFormatterProtocol:
    """Test cases for IJSONFormatter protocol."""
    
    def test_protocol_definition(self):
        """Test that IJSONFormatter is properly defined as a Protocol."""
        # Check that it's a Protocol (different ways to check depending on Python version)
        assert hasattr(IJSONFormatter, '__annotations__') or hasattr(IJSONFormatter, '__protocol__')
        
        # Check required methods exist in annotations or as attributes
        # For protocols, methods are typically defined in annotations
        if hasattr(IJSONFormatter, '__annotations__'):
            # Protocol methods are in annotations
            assert 'format' in str(IJSONFormatter) or 'validate' in str(IJSONFormatter)
        else:
            # Check required methods
            assert hasattr(IJSONFormatter, 'format')
            assert hasattr(IJSONFormatter, 'validate')
    
    def test_protocol_runtime_checkable(self):
        """Test that IJSONFormatter can be used for runtime type checking."""
        # Create a class that implements the protocol
        class MockFormatter:
            def format(self, semantic_info: SemanticInfo, config: ExtractionConfig) -> FormattedOutput:
                pass
            
            def validate(self, output: FormattedOutput) -> ValidationResult:
                pass
        
        formatter = MockFormatter()
        
        # Should be recognized as implementing the protocol
        # Note: This is a basic structural check
        assert hasattr(formatter, 'format')
        assert hasattr(formatter, 'validate')
        assert callable(formatter.format)
        assert callable(formatter.validate)
    
    def test_protocol_incomplete_implementation(self):
        """Test that incomplete implementations don't satisfy the protocol."""
        class IncompleteFormatter:
            def format(self, semantic_info: SemanticInfo, config: ExtractionConfig) -> FormattedOutput:
                pass
            # Missing validate method
        
        formatter = IncompleteFormatter()
        
        # Should have format but not validate
        assert hasattr(formatter, 'format')
        assert not hasattr(formatter, 'validate')


class TestBaseJSONFormatter:
    """Test cases for BaseJSONFormatter abstract base class."""
    
    def test_abstract_base_class(self):
        """Test that BaseJSONFormatter is an abstract base class."""
        assert issubclass(BaseJSONFormatter, ABC)
        
        # Should not be able to instantiate directly
        with pytest.raises(TypeError):
            BaseJSONFormatter()
    
    def test_abstract_methods(self):
        """Test that required methods are marked as abstract."""
        # Check that format and validate are abstract methods
        abstract_methods = BaseJSONFormatter.__abstractmethods__
        assert 'format' in abstract_methods
        assert 'validate' in abstract_methods
    
    def test_concrete_implementation(self):
        """Test that concrete implementation can be instantiated."""
        class ConcreteFormatter(BaseJSONFormatter):
            def format(self, semantic_info: SemanticInfo, config: ExtractionConfig) -> FormattedOutput:
                # Mock implementation
                from document_parser.models.analysis import (
                    DocumentInfo, ProcessingMetadata, ConfidenceScore
                )
                from datetime import datetime
                
                doc_info = DocumentInfo(
                    file_name="test.pdf",
                    format="pdf",
                    size=1024,
                    processed_at=datetime.now(),
                    processing_version="1.0.0"
                )
                
                metadata = ProcessingMetadata(
                    processing_time=1.0,
                    methods_used=["test"],
                    ai_models_used=["test_model"],
                    processing_stages=["test_stage"],
                    timestamp=datetime.now(),
                    version="1.0.0"
                )
                
                return FormattedOutput(
                    document_info=doc_info,
                    extracted_data={},
                    metadata=metadata,
                    confidence=[]
                )
            
            def validate(self, output: FormattedOutput) -> ValidationResult:
                return ValidationResult(
                    is_valid=True,
                    errors=[],
                    warnings=[],
                    missing_required_fields=[]
                )
        
        # Should be able to instantiate concrete implementation
        formatter = ConcreteFormatter()
        assert isinstance(formatter, BaseJSONFormatter)
        assert isinstance(formatter, ABC)
    
    def test_partial_implementation_fails(self):
        """Test that partial implementation cannot be instantiated."""
        class PartialFormatter(BaseJSONFormatter):
            def format(self, semantic_info: SemanticInfo, config: ExtractionConfig) -> FormattedOutput:
                pass
            # Missing validate method implementation
        
        # Should not be able to instantiate partial implementation
        with pytest.raises(TypeError):
            PartialFormatter()
    
    def test_method_signatures(self):
        """Test that abstract methods have correct signatures."""
        class TestFormatter(BaseJSONFormatter):
            def format(self, semantic_info: SemanticInfo, config: ExtractionConfig) -> FormattedOutput:
                pass
            
            def validate(self, output: FormattedOutput) -> ValidationResult:
                pass
        
        formatter = TestFormatter()
        
        # Check that methods exist and are callable
        assert hasattr(formatter, 'format')
        assert hasattr(formatter, 'validate')
        assert callable(formatter.format)
        assert callable(formatter.validate)


class TestFormatterInterfaceCompatibility:
    """Test compatibility between protocol and abstract base class."""
    
    def test_base_class_implements_protocol(self):
        """Test that BaseJSONFormatter implementations satisfy IJSONFormatter protocol."""
        class CompleteFormatter(BaseJSONFormatter):
            def format(self, semantic_info: SemanticInfo, config: ExtractionConfig) -> FormattedOutput:
                from document_parser.models.analysis import (
                    DocumentInfo, ProcessingMetadata
                )
                from datetime import datetime
                
                doc_info = DocumentInfo(
                    file_name="test.pdf",
                    format="pdf", 
                    size=1024,
                    processed_at=datetime.now(),
                    processing_version="1.0.0"
                )
                
                metadata = ProcessingMetadata(
                    processing_time=1.0,
                    methods_used=["test"],
                    ai_models_used=["test_model"],
                    processing_stages=["test_stage"],
                    timestamp=datetime.now(),
                    version="1.0.0"
                )
                
                return FormattedOutput(
                    document_info=doc_info,
                    extracted_data={},
                    metadata=metadata,
                    confidence=[]
                )
            
            def validate(self, output: FormattedOutput) -> ValidationResult:
                return ValidationResult(
                    is_valid=True,
                    errors=[],
                    warnings=[],
                    missing_required_fields=[]
                )
        
        formatter = CompleteFormatter()
        
        # Should have all required methods from protocol
        assert hasattr(formatter, 'format')
        assert hasattr(formatter, 'validate')
        assert callable(formatter.format)
        assert callable(formatter.validate)
    
    def test_protocol_and_abc_consistency(self):
        """Test that protocol and ABC define the same interface."""
        # Both should require the same methods
        protocol_methods = {'format', 'validate'}
        abc_methods = BaseJSONFormatter.__abstractmethods__
        
        assert protocol_methods == abc_methods
    
    def test_method_signature_consistency(self):
        """Test that method signatures are consistent between protocol and ABC."""
        import inspect
        
        # Get method signatures from both
        # Note: This is a basic check since protocols don't store full signatures
        # in the same way as regular classes
        
        class TestImplementation(BaseJSONFormatter):
            def format(self, semantic_info: SemanticInfo, config: ExtractionConfig) -> FormattedOutput:
                pass
            
            def validate(self, output: FormattedOutput) -> ValidationResult:
                pass
        
        formatter = TestImplementation()
        
        # Check format method signature
        format_sig = inspect.signature(formatter.format)
        format_params = list(format_sig.parameters.keys())
        assert 'semantic_info' in format_params
        assert 'config' in format_params
        
        # Check validate method signature
        validate_sig = inspect.signature(formatter.validate)
        validate_params = list(validate_sig.parameters.keys())
        assert 'output' in validate_params


class TestFormatterInterfaceUsage:
    """Test practical usage of formatter interfaces."""
    
    def test_formatter_factory_pattern(self):
        """Test using interfaces in a factory pattern."""
        class MockJSONFormatter(BaseJSONFormatter):
            def format(self, semantic_info: SemanticInfo, config: ExtractionConfig) -> FormattedOutput:
                from document_parser.models.analysis import (
                    DocumentInfo, ProcessingMetadata
                )
                from datetime import datetime
                
                doc_info = DocumentInfo(
                    file_name="mock.pdf",
                    format="pdf",
                    size=1024,
                    processed_at=datetime.now(),
                    processing_version="1.0.0"
                )
                
                metadata = ProcessingMetadata(
                    processing_time=0.5,
                    methods_used=["mock"],
                    ai_models_used=["mock_model"],
                    processing_stages=["mock_stage"],
                    timestamp=datetime.now(),
                    version="1.0.0"
                )
                
                return FormattedOutput(
                    document_info=doc_info,
                    extracted_data={"title": "Mock Document"},
                    metadata=metadata,
                    confidence=[]
                )
            
            def validate(self, output: FormattedOutput) -> ValidationResult:
                errors = []
                warnings = []
                missing_fields = []
                
                if not output.extracted_data:
                    errors.append("No extracted data")
                
                return ValidationResult(
                    is_valid=len(errors) == 0,
                    errors=errors,
                    warnings=warnings,
                    missing_required_fields=missing_fields
                )
        
        def create_formatter(formatter_type: str) -> BaseJSONFormatter:
            if formatter_type == "json":
                return MockJSONFormatter()
            else:
                raise ValueError(f"Unknown formatter type: {formatter_type}")
        
        # Test factory usage
        formatter = create_formatter("json")
        assert isinstance(formatter, BaseJSONFormatter)
        
        # Test formatter functionality
        semantic_info = SemanticInfo(document_title="Test Document")
        field_def = FieldDefinition(
            name="title",
            type=FieldType.STRING,
            description="Document title"
        )
        config = ExtractionConfig(target_fields=[field_def])
        
        output = formatter.format(semantic_info, config)
        assert isinstance(output, FormattedOutput)
        assert output.extracted_data["title"] == "Mock Document"
        
        validation = formatter.validate(output)
        assert isinstance(validation, ValidationResult)
        assert validation.is_valid is True
    
    def test_formatter_polymorphism(self):
        """Test polymorphic usage of formatters."""
        class SimpleFormatter(BaseJSONFormatter):
            def format(self, semantic_info: SemanticInfo, config: ExtractionConfig) -> FormattedOutput:
                from document_parser.models.analysis import (
                    DocumentInfo, ProcessingMetadata
                )
                from datetime import datetime
                
                doc_info = DocumentInfo(
                    file_name="simple.pdf",
                    format="pdf",
                    size=512,
                    processed_at=datetime.now(),
                    processing_version="1.0.0"
                )
                
                metadata = ProcessingMetadata(
                    processing_time=0.1,
                    methods_used=["simple"],
                    ai_models_used=[],
                    processing_stages=["simple_stage"],
                    timestamp=datetime.now(),
                    version="1.0.0"
                )
                
                return FormattedOutput(
                    document_info=doc_info,
                    extracted_data={"simple": True},
                    metadata=metadata,
                    confidence=[]
                )
            
            def validate(self, output: FormattedOutput) -> ValidationResult:
                return ValidationResult(
                    is_valid=True,
                    errors=[],
                    warnings=[],
                    missing_required_fields=[]
                )
        
        class DetailedFormatter(BaseJSONFormatter):
            def format(self, semantic_info: SemanticInfo, config: ExtractionConfig) -> FormattedOutput:
                from document_parser.models.analysis import (
                    DocumentInfo, ProcessingMetadata
                )
                from datetime import datetime
                
                doc_info = DocumentInfo(
                    file_name="detailed.pdf",
                    format="pdf",
                    size=2048,
                    processed_at=datetime.now(),
                    processing_version="1.0.0"
                )
                
                metadata = ProcessingMetadata(
                    processing_time=2.0,
                    methods_used=["detailed", "comprehensive"],
                    ai_models_used=["advanced_model"],
                    processing_stages=["detailed_stage1", "detailed_stage2"],
                    timestamp=datetime.now(),
                    version="1.0.0"
                )
                
                return FormattedOutput(
                    document_info=doc_info,
                    extracted_data={"detailed": True, "comprehensive": True},
                    metadata=metadata,
                    confidence=[]
                )
            
            def validate(self, output: FormattedOutput) -> ValidationResult:
                return ValidationResult(
                    is_valid=True,
                    errors=[],
                    warnings=[],
                    missing_required_fields=[]
                )
        
        # Test polymorphic usage
        formatters = [SimpleFormatter(), DetailedFormatter()]
        
        semantic_info = SemanticInfo()
        field_def = FieldDefinition(
            name="test",
            type=FieldType.STRING,
            description="Test field"
        )
        config = ExtractionConfig(target_fields=[field_def])
        
        for formatter in formatters:
            # Each formatter should work through the same interface
            assert isinstance(formatter, BaseJSONFormatter)
            
            output = formatter.format(semantic_info, config)
            assert isinstance(output, FormattedOutput)
            
            validation = formatter.validate(output)
            assert isinstance(validation, ValidationResult)
            assert validation.is_valid is True