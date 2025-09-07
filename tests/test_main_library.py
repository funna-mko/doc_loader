"""Tests for the main DocumentParserLibrary class."""

import json
import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

from document_parser import DocumentParserLibrary, parse_document, create_sample_config
from document_parser.models.document import ParsedDocument, DocumentMetadata, DocumentFormat
from document_parser.models.analysis import FormattedOutput, ErrorResponse
from document_parser.models.config import ExtractionConfig
from document_parser.utils.exceptions import DocumentParserError, ConfigurationError


class TestDocumentParserLibrary:
    """Test cases for DocumentParserLibrary class."""
    
    def test_initialization(self):
        """Test library initialization."""
        library = DocumentParserLibrary()
        
        assert library.parser_factory is not None
        assert library.ai_engine is not None
        assert library.json_formatter is not None
        assert library.error_handler is not None
    
    def test_get_supported_formats(self):
        """Test getting supported formats."""
        library = DocumentParserLibrary()
        formats = library.get_supported_formats()
        
        assert isinstance(formats, dict)
        assert 'excel' in formats
        assert 'word' in formats
        assert 'pdf' in formats
        
        # Check that extensions are lists
        for format_name, extensions in formats.items():
            assert isinstance(extensions, list)
            assert len(extensions) > 0
    
    def test_get_processing_capabilities(self):
        """Test getting processing capabilities."""
        library = DocumentParserLibrary()
        capabilities = library.get_processing_capabilities()
        
        assert isinstance(capabilities, dict)
        assert 'library_version' in capabilities
        assert 'supported_formats' in capabilities
        assert 'ai_capabilities' in capabilities
        assert 'features' in capabilities
        
        # Check features
        features = capabilities['features']
        expected_features = [
            'semantic_extraction',
            'visual_element_analysis',
            'element_correlation',
            'multilingual_support',
            'batch_processing',
            'error_recovery',
            'confidence_scoring'
        ]
        
        for feature in expected_features:
            assert feature in features
            assert isinstance(features[feature], bool)
    
    def test_default_configuration(self):
        """Test default configuration creation."""
        library = DocumentParserLibrary()
        config = library._get_default_configuration()
        
        assert isinstance(config, ExtractionConfig)
        assert len(config.target_fields) > 0
        assert config.confidence_threshold == 0.5
        assert config.fallback_strategy == "partial"
    
    def test_validate_configuration_with_dict(self):
        """Test configuration validation with dictionary."""
        library = DocumentParserLibrary()
        
        valid_config = {
            "target_fields": [
                {
                    "name": "title",
                    "type": "string",
                    "required": True,
                    "description": "Document title",
                    "extraction_hints": ["title"]
                }
            ],
            "confidence_threshold": 0.7
        }
        
        is_valid, error_msg = library.validate_configuration(config=valid_config)
        assert is_valid is True
        assert error_msg is None
    
    def test_validate_configuration_invalid(self):
        """Test configuration validation with invalid config."""
        library = DocumentParserLibrary()
        
        invalid_config = {
            "target_fields": [
                {
                    "name": "title",
                    "type": "invalid_type",  # Invalid type
                    "required": True,
                    "description": "Document title"
                }
            ]
        }
        
        is_valid, error_msg = library.validate_configuration(config=invalid_config)
        assert is_valid is False
        assert error_msg is not None
        assert "invalid_type" in error_msg.lower()
    
    @patch('document_parser.document_parser_library.Path')
    def test_parse_document_file_not_found(self, mock_path):
        """Test parsing non-existent file."""
        mock_path.return_value.exists.return_value = False
        
        library = DocumentParserLibrary()
        result = library.parse_document("non_existent.xlsx")
        
        assert isinstance(result, ErrorResponse)
        assert "not found" in result.message.lower()
    
    @patch('document_parser.document_parser_library.DocumentParserLibrary._parse_document')
    @patch('document_parser.document_parser_library.Path')
    def test_parse_document_success(self, mock_path, mock_parse):
        """Test successful document parsing."""
        # Setup mocks
        mock_path.return_value.exists.return_value = True
        
        mock_parsed_doc = Mock(spec=ParsedDocument)
        mock_parsed_doc.metadata = Mock()
        mock_parsed_doc.metadata.format = DocumentFormat.EXCEL
        mock_parsed_doc.metadata.file_name = "test.xlsx"
        mock_parse.return_value = mock_parsed_doc
        
        library = DocumentParserLibrary()
        
        # Mock AI engine and formatter
        mock_semantic_info = Mock()
        library.ai_engine.extract_semantic_info = Mock(return_value=mock_semantic_info)
        
        mock_formatted_output = Mock(spec=FormattedOutput)
        mock_formatted_output.metadata = Mock()
        library.json_formatter.format = Mock(return_value=mock_formatted_output)
        
        result = library.parse_document("test.xlsx")
        
        assert isinstance(result, Mock)  # Should be the mocked FormattedOutput
        mock_parse.assert_called_once_with("test.xlsx")
        library.ai_engine.extract_semantic_info.assert_called_once()
        library.json_formatter.format.assert_called_once()
    
    def test_parse_multiple_documents(self):
        """Test batch processing of multiple documents."""
        library = DocumentParserLibrary()
        
        # Mock the parse_document method to return different results
        def mock_parse_document(file_path, *args, **kwargs):
            if "success" in file_path:
                mock_result = Mock(spec=FormattedOutput)
                mock_result.extracted_data = {"title": f"Title from {file_path}"}
                return mock_result
            else:
                mock_result = Mock(spec=ErrorResponse)
                mock_result.error_code = "TEST_ERROR"
                mock_result.message = f"Error processing {file_path}"
                return mock_result
        
        library.parse_document = Mock(side_effect=mock_parse_document)
        
        file_paths = ["success1.xlsx", "error1.xlsx", "success2.docx"]
        results = library.parse_multiple_documents(file_paths)
        
        assert len(results) == 3
        assert all(file_path in results for file_path in file_paths)
        
        # Check that parse_document was called for each file
        assert library.parse_document.call_count == 3
    
    def test_create_sample_configuration(self, tmp_path):
        """Test creating sample configuration file."""
        library = DocumentParserLibrary()
        config_path = tmp_path / "sample_config.json"
        
        library.create_sample_configuration(str(config_path))
        
        assert config_path.exists()
        
        # Verify the content is valid JSON
        with open(config_path, 'r', encoding='utf-8') as f:
            config_data = json.load(f)
        
        assert "target_fields" in config_data
        assert isinstance(config_data["target_fields"], list)
        assert len(config_data["target_fields"]) > 0


class TestConvenienceFunctions:
    """Test cases for convenience functions."""
    
    @patch('document_parser.document_parser_library.DocumentParserLibrary')
    def test_parse_document_convenience(self, mock_library_class):
        """Test parse_document convenience function."""
        mock_library = Mock()
        mock_result = Mock(spec=FormattedOutput)
        mock_library.parse_document.return_value = mock_result
        mock_library_class.return_value = mock_library
        
        result = parse_document("test.xlsx", config_path="config.json")
        
        mock_library_class.assert_called_once()
        mock_library.parse_document.assert_called_once_with(
            "test.xlsx", "config.json", None, None
        )
        assert result == mock_result
    
    @patch('document_parser.document_parser_library.DocumentParserLibrary')
    def test_create_sample_config_convenience(self, mock_library_class):
        """Test create_sample_config convenience function."""
        mock_library = Mock()
        mock_library_class.return_value = mock_library
        
        create_sample_config("config.json")
        
        mock_library_class.assert_called_once()
        mock_library.create_sample_configuration.assert_called_once_with("config.json")


class TestErrorHandling:
    """Test cases for error handling scenarios."""
    
    def test_parse_document_with_processing_error(self):
        """Test handling of processing errors."""
        library = DocumentParserLibrary()
        
        # Mock components to raise an error
        library._parse_document = Mock(side_effect=DocumentParserError("Test error"))
        
        result = library.parse_document("test.xlsx")
        
        assert isinstance(result, ErrorResponse)
        assert "Test error" in result.message
    
    def test_load_configuration_error_handling(self):
        """Test configuration loading error handling."""
        library = DocumentParserLibrary()
        
        # Test with invalid configuration
        invalid_config = "not a dict"
        
        with pytest.raises(ConfigurationError):
            library._load_configuration(None, invalid_config)
    
    def test_save_output_creates_directory(self, tmp_path):
        """Test that save_output creates necessary directories."""
        library = DocumentParserLibrary()
        
        # Create a mock FormattedOutput
        mock_output = Mock()
        mock_output.model_dump.return_value = {"test": "data"}
        
        output_path = tmp_path / "nested" / "directory" / "output.json"
        
        library._save_output(mock_output, str(output_path))
        
        assert output_path.exists()
        assert output_path.parent.exists()
        
        # Verify content
        with open(output_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        assert data == {"test": "data"}


class TestIntegration:
    """Integration test cases."""
    
    def test_library_initialization_with_custom_config(self):
        """Test library initialization with custom AI configuration."""
        from document_parser.ai.processing_engine import AIProcessingConfig
        
        ai_config = AIProcessingConfig(
            enable_element_correlation=False,
            enable_advanced_nlp=True,
            confidence_threshold=0.9
        )
        
        library = DocumentParserLibrary(ai_config=ai_config)
        
        assert library.ai_engine.config.enable_element_correlation is False
        assert library.ai_engine.config.enable_advanced_nlp is True
        assert library.ai_engine.config.confidence_threshold == 0.9
    
    def test_end_to_end_workflow_mock(self):
        """Test complete workflow with mocked components."""
        library = DocumentParserLibrary()
        
        # Mock all components
        mock_parsed_doc = Mock()
        mock_parsed_doc.metadata.format = DocumentFormat.EXCEL
        mock_parsed_doc.metadata.file_name = "test.xlsx"
        
        mock_semantic_info = Mock()
        mock_formatted_output = Mock()
        mock_formatted_output.metadata = Mock()
        mock_formatted_output.extracted_data = {"title": "Test Document"}
        
        library._parse_document = Mock(return_value=mock_parsed_doc)
        library.ai_engine.extract_semantic_info = Mock(return_value=mock_semantic_info)
        library.json_formatter.format = Mock(return_value=mock_formatted_output)
        
        # Test the workflow
        result = library.parse_document("test.xlsx")
        
        # Verify all components were called
        library._parse_document.assert_called_once()
        library.ai_engine.extract_semantic_info.assert_called_once()
        library.json_formatter.format.assert_called_once()
        
        # Verify result
        assert hasattr(result, 'extracted_data')
        assert result.extracted_data["title"] == "Test Document"