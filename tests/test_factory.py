"""Tests for document parser factory."""

import pytest
import tempfile
from pathlib import Path

from document_parser.parsers.factory import DocumentParserFactory, create_default_factory
from document_parser.parsers.excel_parser import ExcelParser
from document_parser.parsers.word_parser import WordParser
from document_parser.parsers.pdf_parser import PDFParser
from document_parser.models.document import DocumentFormat


class TestDocumentParserFactory:
    """Test cases for DocumentParserFactory."""
    
    def test_factory_initialization(self):
        """Test factory can be initialized."""
        factory = DocumentParserFactory()
        assert factory is not None
    
    def test_register_parser(self):
        """Test parser registration."""
        factory = DocumentParserFactory()
        factory.register_parser(DocumentFormat.EXCEL, ExcelParser)
        
        # Create a temporary Excel file to test
        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp:
            tmp.write(b'dummy content')
            tmp_path = tmp.name
        
        try:
            parser = factory.create_parser(tmp_path)
            assert isinstance(parser, ExcelParser)
        finally:
            Path(tmp_path).unlink()
    
    def test_detect_format_excel(self):
        """Test Excel format detection."""
        factory = DocumentParserFactory()
        
        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp:
            tmp.write(b'dummy content')
            tmp_path = tmp.name
        
        try:
            format_type = factory.detect_format(tmp_path)
            assert format_type == DocumentFormat.EXCEL
        finally:
            Path(tmp_path).unlink()
    
    def test_detect_format_word(self):
        """Test Word format detection."""
        factory = DocumentParserFactory()
        
        with tempfile.NamedTemporaryFile(suffix='.docx', delete=False) as tmp:
            tmp.write(b'dummy content')
            tmp_path = tmp.name
        
        try:
            format_type = factory.detect_format(tmp_path)
            assert format_type == DocumentFormat.WORD
        finally:
            Path(tmp_path).unlink()
    
    def test_detect_format_pdf(self):
        """Test PDF format detection."""
        factory = DocumentParserFactory()
        
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp:
            tmp.write(b'dummy content')
            tmp_path = tmp.name
        
        try:
            format_type = factory.detect_format(tmp_path)
            assert format_type == DocumentFormat.PDF
        finally:
            Path(tmp_path).unlink()
    
    def test_detect_format_unsupported(self):
        """Test unsupported format detection."""
        factory = DocumentParserFactory()
        
        with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as tmp:
            tmp.write(b'dummy content')
            tmp_path = tmp.name
        
        try:
            with pytest.raises(ValueError, match="Unsupported file format"):
                factory.detect_format(tmp_path)
        finally:
            Path(tmp_path).unlink()
    
    def test_detect_format_nonexistent_file(self):
        """Test format detection with nonexistent file."""
        factory = DocumentParserFactory()
        
        with pytest.raises(FileNotFoundError):
            factory.detect_format("nonexistent_file.xlsx")
    
    def test_create_default_factory(self):
        """Test default factory creation with all parsers."""
        factory = create_default_factory()
        
        supported_formats = factory.get_supported_formats()
        assert DocumentFormat.EXCEL in supported_formats
        assert DocumentFormat.WORD in supported_formats
        assert DocumentFormat.PDF in supported_formats
    
    def test_is_supported(self):
        """Test file support checking."""
        factory = create_default_factory()
        
        # Test supported formats
        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp:
            tmp.write(b'dummy content')
            tmp_path = tmp.name
        
        try:
            assert factory.is_supported(tmp_path) is True
        finally:
            Path(tmp_path).unlink()
        
        # Test unsupported format
        with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as tmp:
            tmp.write(b'dummy content')
            tmp_path = tmp.name
        
        try:
            assert factory.is_supported(tmp_path) is False
        finally:
            Path(tmp_path).unlink()
    
    def test_get_supported_formats(self):
        """Test getting supported formats."""
        factory = create_default_factory()
        formats = factory.get_supported_formats()
        
        assert DocumentFormat.EXCEL in formats
        assert DocumentFormat.WORD in formats
        assert DocumentFormat.PDF in formats
        
        assert '.xlsx' in formats[DocumentFormat.EXCEL]
        assert '.docx' in formats[DocumentFormat.WORD]
        assert '.pdf' in formats[DocumentFormat.PDF]