"""Tests for PDF parser implementation."""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from document_parser.parsers.pdf_parser import PDFParser
from document_parser.models.document import (
    DocumentFormat, DocumentMetadata, ParsedDocument,
    TextContent, VisualElement, VisualElementType, SemanticRole
)


class TestPDFParser:
    """Test cases for PDFParser class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.parser = PDFParser()
        self.test_file_path = "test_document.pdf"
    
    def test_get_supported_formats(self):
        """Test that PDF parser returns correct supported formats."""
        formats = self.parser.get_supported_formats()
        assert formats == ['.pdf']
    
    def test_validate_format_valid_pdf(self):
        """Test format validation for valid PDF file."""
        with patch('pathlib.Path.exists', return_value=True):
            assert self.parser.validate_format("document.pdf") is True
            assert self.parser.validate_format("DOCUMENT.PDF") is True
    
    def test_validate_format_invalid_extension(self):
        """Test format validation for invalid file extensions."""
        with patch('pathlib.Path.exists', return_value=True):
            assert self.parser.validate_format("document.txt") is False
            assert self.parser.validate_format("document.docx") is False
    
    def test_validate_format_nonexistent_file(self):
        """Test format validation for non-existent file."""
        with patch('pathlib.Path.exists', return_value=False):
            assert self.parser.validate_format("nonexistent.pdf") is False
    
    @patch('document_parser.parsers.pdf_parser.pdfplumber.open')
    @patch('document_parser.parsers.pdf_parser.convert_from_path')
    @patch('builtins.open')
    @patch('pathlib.Path.exists')
    @patch('pathlib.Path.stat')
    def test_parse_basic_pdf(self, mock_stat, mock_exists, mock_open_file, 
                           mock_convert, mock_pdfplumber_open):
        """Test basic PDF parsing functionality."""
        # Setup mocks
        mock_exists.return_value = True
        mock_stat.return_value = Mock(st_size=1024, st_ctime=1640995200, st_mtime=1640995200)
        
        # Mock PyPDF2 reader
        mock_pdf_reader = Mock()
        mock_pdf_reader.metadata = {
            '/Author': 'Test Author',
            '/Producer': 'Test Producer',
            '/CreationDate': 'D:20220101120000',
            '/ModDate': 'D:20220101120000'
        }
        
        with patch('document_parser.parsers.pdf_parser.PyPDF2.PdfReader', return_value=mock_pdf_reader):
            # Mock pdfplumber
            mock_page = Mock()
            mock_page.chars = [
                {
                    'text': 'T', 'x0': 100, 'x1': 110, 'top': 100, 'bottom': 120,
                    'fontname': 'Arial-Bold', 'size': 16
                },
                {
                    'text': 'e', 'x0': 110, 'x1': 118, 'top': 100, 'bottom': 120,
                    'fontname': 'Arial-Bold', 'size': 16
                },
                {
                    'text': 's', 'x0': 118, 'x1': 125, 'top': 100, 'bottom': 120,
                    'fontname': 'Arial-Bold', 'size': 16
                },
                {
                    'text': 't', 'x0': 125, 'x1': 130, 'top': 100, 'bottom': 120,
                    'fontname': 'Arial-Bold', 'size': 16
                }
            ]
            mock_page.width = 612
            mock_page.height = 792
            mock_page.find_tables.return_value = []
            mock_page.lines = []
            mock_page.rects = []
            mock_page.curves = []
            
            mock_pdf = Mock()
            mock_pdf.pages = [mock_page]
            mock_pdfplumber_open.return_value.__enter__.return_value = mock_pdf
            
            # Mock pdf2image
            mock_image = Mock()
            mock_image.size = (612, 792)
            mock_convert.return_value = [mock_image]
            
            # Execute parse
            result = self.parser.parse(self.test_file_path)
            
            # Verify result structure
            assert isinstance(result, ParsedDocument)
            assert result.metadata.format == DocumentFormat.PDF
            assert result.metadata.author == 'Test Author'
            assert len(result.text_content) > 0
            assert len(result.visual_elements) > 0  # Should include page image
            assert result.structure.page_count == 1
    
    @patch('document_parser.parsers.pdf_parser.pdfplumber.open')
    @patch('document_parser.parsers.pdf_parser.convert_from_path')
    @patch('builtins.open')
    @patch('pathlib.Path.exists')
    @patch('pathlib.Path.stat')
    def test_parse_pdf_with_tables(self, mock_stat, mock_exists, mock_open_file,
                                  mock_convert, mock_pdfplumber_open):
        """Test PDF parsing with tables."""
        # Setup mocks
        mock_exists.return_value = True
        mock_stat.return_value = Mock(st_size=1024, st_ctime=1640995200, st_mtime=1640995200)
        
        # Mock PyPDF2 reader
        mock_pdf_reader = Mock()
        mock_pdf_reader.metadata = {}
        
        with patch('document_parser.parsers.pdf_parser.PyPDF2.PdfReader', return_value=mock_pdf_reader):
            # Mock table
            mock_table = Mock()
            mock_table.bbox = (100, 200, 400, 350)
            mock_table.extract.return_value = [
                ['Header 1', 'Header 2', 'Header 3'],
                ['Row 1 Col 1', 'Row 1 Col 2', 'Row 1 Col 3'],
                ['Row 2 Col 1', 'Row 2 Col 2', 'Row 2 Col 3']
            ]
            
            # Mock page
            mock_page = Mock()
            mock_page.chars = []
            mock_page.width = 612
            mock_page.height = 792
            mock_page.find_tables.return_value = [mock_table]
            mock_page.lines = []
            mock_page.rects = []
            mock_page.curves = []
            
            mock_pdf = Mock()
            mock_pdf.pages = [mock_page]
            mock_pdfplumber_open.return_value.__enter__.return_value = mock_pdf
            
            # Mock pdf2image
            mock_convert.return_value = []
            
            # Execute parse
            result = self.parser.parse(self.test_file_path)
            
            # Verify table extraction
            table_elements = [ve for ve in result.visual_elements if ve.type == VisualElementType.TABLE]
            assert len(table_elements) == 1
            
            table_element = table_elements[0]
            assert table_element.content['rows'] == 3
            assert table_element.content['columns'] == 3
            assert table_element.content['has_header'] is True
    
    def test_group_characters_into_blocks(self):
        """Test character grouping functionality."""
        chars = [
            {'text': 'H', 'x0': 100, 'x1': 110, 'top': 100, 'bottom': 120, 'fontname': 'Arial', 'size': 12},
            {'text': 'e', 'x0': 110, 'x1': 118, 'top': 100, 'bottom': 120, 'fontname': 'Arial', 'size': 12},
            {'text': 'l', 'x0': 118, 'x1': 122, 'top': 100, 'bottom': 120, 'fontname': 'Arial', 'size': 12},
            {'text': 'l', 'x0': 122, 'x1': 126, 'top': 100, 'bottom': 120, 'fontname': 'Arial', 'size': 12},
            {'text': 'o', 'x0': 126, 'x1': 134, 'top': 100, 'bottom': 120, 'fontname': 'Arial', 'size': 12},
            # Second word on same line
            {'text': 'W', 'x0': 150, 'x1': 162, 'top': 100, 'bottom': 120, 'fontname': 'Arial', 'size': 12},
            {'text': 'o', 'x0': 162, 'x1': 170, 'top': 100, 'bottom': 120, 'fontname': 'Arial', 'size': 12},
            {'text': 'r', 'x0': 170, 'x1': 175, 'top': 100, 'bottom': 120, 'fontname': 'Arial', 'size': 12},
            {'text': 'l', 'x0': 175, 'x1': 179, 'top': 100, 'bottom': 120, 'fontname': 'Arial', 'size': 12},
            {'text': 'd', 'x0': 179, 'x1': 187, 'top': 100, 'bottom': 120, 'fontname': 'Arial', 'size': 12},
        ]
        
        blocks = self.parser._group_characters_into_blocks(chars)
        
        # Should group into two blocks due to gap between "Hello" and "World"
        assert len(blocks) == 2
        assert blocks[0]['text'] == 'Hello'
        assert blocks[1]['text'] == 'World'
    
    def test_determine_text_semantic_role(self):
        """Test semantic role determination for text blocks."""
        # Title block (large font, first page, early position)
        title_block = {
            'text': 'Document Title',
            'size': 18,
            'fontname': 'Arial-Bold'
        }
        role = self.parser._determine_text_semantic_role(title_block, 0, 0)
        assert role == SemanticRole.TITLE
        
        # Heading block (bold font, medium size)
        heading_block = {
            'text': 'Chapter 1: Introduction',
            'size': 14,
            'fontname': 'Arial-Bold'
        }
        role = self.parser._determine_text_semantic_role(heading_block, 0, 5)
        assert role == SemanticRole.HEADING
        
        # Caption block (small font, contains "Figure")
        caption_block = {
            'text': 'Figure 1: Sample diagram showing the process flow',
            'size': 9,
            'fontname': 'Arial'
        }
        role = self.parser._determine_text_semantic_role(caption_block, 1, 10)
        assert role == SemanticRole.CAPTION
        
        # Body text (normal font, regular size)
        body_block = {
            'text': 'This is regular body text in the document.',
            'size': 12,
            'fontname': 'Arial'
        }
        role = self.parser._determine_text_semantic_role(body_block, 1, 15)
        assert role == SemanticRole.BODY
    
    def test_table_has_header(self):
        """Test table header detection."""
        # Table with header (first row has more text, second row has numbers)
        table_with_header = [
            ['Name', 'Age', 'Department'],
            ['John', '25', 'Engineering'],
            ['Jane', '30', 'Marketing']
        ]
        assert self.parser._table_has_header(table_with_header) is True
        
        # Table without clear header (all numeric data)
        table_without_header = [
            ['123', '456', '789'],
            ['111', '222', '333'],
            ['444', '555', '666']
        ]
        assert self.parser._table_has_header(table_without_header) is False
        
        # Empty or single row table
        assert self.parser._table_has_header([]) is False
        assert self.parser._table_has_header([['Single', 'Row']]) is False
    
    def test_extract_text_formatting(self):
        """Test text formatting extraction."""
        # Bold text
        bold_block = {
            'fontname': 'Arial-Bold',
            'size': 14
        }
        formatting = self.parser._extract_text_formatting(bold_block)
        assert formatting.is_bold is True
        assert formatting.is_italic is False
        assert formatting.font_size == 14.0
        
        # Italic text
        italic_block = {
            'fontname': 'Arial-Italic',
            'size': 12
        }
        formatting = self.parser._extract_text_formatting(italic_block)
        assert formatting.is_bold is False
        assert formatting.is_italic is True
        
        # Regular text
        regular_block = {
            'fontname': 'Arial',
            'size': 12
        }
        formatting = self.parser._extract_text_formatting(regular_block)
        assert formatting.is_bold is False
        assert formatting.is_italic is False
    
    def test_parse_file_not_found(self):
        """Test parsing non-existent file raises FileNotFoundError."""
        with patch('pathlib.Path.exists', return_value=False):
            with pytest.raises(FileNotFoundError):
                self.parser.parse("nonexistent.pdf")
    
    def test_parse_invalid_format(self):
        """Test parsing invalid format raises ValueError."""
        with patch('pathlib.Path.exists', return_value=True):
            with pytest.raises(ValueError, match="Unsupported file format"):
                self.parser.parse("document.txt")
    
    @patch('document_parser.parsers.pdf_parser.pdfplumber.open')
    @patch('pathlib.Path.exists')
    def test_parse_corrupted_pdf(self, mock_exists, mock_pdfplumber_open):
        """Test parsing corrupted PDF raises RuntimeError."""
        mock_exists.return_value = True
        mock_pdfplumber_open.side_effect = Exception("Corrupted PDF")
        
        with pytest.raises(RuntimeError, match="Failed to parse PDF file"):
            self.parser.parse(self.test_file_path)