"""Tests for individual parser implementations."""

import pytest
import tempfile
from pathlib import Path

from document_parser.parsers.excel_parser import ExcelParser
from document_parser.parsers.word_parser import WordParser
from document_parser.parsers.pdf_parser import PDFParser
from document_parser.models.document import DocumentFormat


class TestExcelParser:
    """Test cases for ExcelParser."""
    
    def test_supported_formats(self):
        """Test Excel parser supported formats."""
        parser = ExcelParser()
        formats = parser.get_supported_formats()
        
        assert '.xlsx' in formats
        assert '.xls' in formats
        assert '.xlsm' in formats
    
    def test_validate_format(self):
        """Test Excel format validation."""
        parser = ExcelParser()
        
        # Create a real Excel file for testing
        import openpyxl
        wb = openpyxl.Workbook()
        
        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp:
            wb.save(tmp.name)
            tmp_path = tmp.name
        
        try:
            assert parser.validate_format(tmp_path) is True
        finally:
            Path(tmp_path).unlink()
    
    def test_parse_basic(self):
        """Test basic Excel parsing with real Excel file."""
        parser = ExcelParser()
        
        # Create a real Excel file with content
        import openpyxl
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Test Sheet"
        
        # Add some test data
        ws['A1'] = "Title"
        ws['A2'] = "Name"
        ws['B2'] = "Value"
        ws['A3'] = "Item 1"
        ws['B3'] = 100
        ws['A4'] = "Item 2"
        ws['B4'] = 200
        
        # Make title bold
        from openpyxl.styles import Font
        ws['A1'].font = Font(bold=True, size=14)
        
        # Merge some cells
        ws.merge_cells('A1:B1')
        
        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp:
            wb.save(tmp.name)
            tmp_path = tmp.name
        
        try:
            result = parser.parse(tmp_path)
            
            # Test metadata
            assert result.metadata.format == DocumentFormat.EXCEL
            assert result.metadata.file_name == Path(tmp_path).name
            assert result.metadata.file_size > 0
            
            # Test structure
            assert result.structure.page_count == 1
            assert len(result.structure.sections) == 1
            assert result.structure.sections[0]['name'] == "Test Sheet"
            
            # Test text content extraction
            assert len(result.text_content) > 0
            
            # Find title text
            title_texts = [tc for tc in result.text_content if tc.text == "Title"]
            assert len(title_texts) == 1
            assert title_texts[0].formatting.is_bold is True
            
            # Test visual elements (merged cells should be detected)
            table_elements = [ve for ve in result.visual_elements if ve.type.value == "table"]
            assert len(table_elements) > 0
            
            # Check for merged cell element
            merged_elements = [ve for ve in table_elements if ve.content.get('type') == 'merged_cells']
            assert len(merged_elements) > 0
            
        finally:
            Path(tmp_path).unlink()
    
    def test_parse_with_charts_and_images(self):
        """Test Excel parsing with charts (if available)."""
        parser = ExcelParser()
        
        # Create Excel file with chart
        import openpyxl
        from openpyxl.chart import BarChart, Reference
        
        wb = openpyxl.Workbook()
        ws = wb.active
        
        # Add data for chart
        data = [
            ['Category', 'Value'],
            ['A', 10],
            ['B', 20],
            ['C', 30]
        ]
        
        for row in data:
            ws.append(row)
        
        # Create chart
        chart = BarChart()
        chart.title = "Test Chart"
        
        # Add data to chart
        data_ref = Reference(ws, min_col=2, min_row=1, max_row=4, max_col=2)
        cats_ref = Reference(ws, min_col=1, min_row=2, max_row=4, max_col=1)
        chart.add_data(data_ref, titles_from_data=True)
        chart.set_categories(cats_ref)
        
        # Add chart to worksheet
        ws.add_chart(chart, "D2")
        
        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp:
            wb.save(tmp.name)
            tmp_path = tmp.name
        
        try:
            result = parser.parse(tmp_path)
            
            # Test that charts are detected
            chart_elements = [ve for ve in result.visual_elements if ve.type.value == "chart"]
            assert len(chart_elements) > 0
            
            # Check chart content
            chart_element = chart_elements[0]
            assert 'chart_type' in chart_element.content
            assert chart_element.content.get('title') is not None
            
        finally:
            Path(tmp_path).unlink()
    
    def test_parse_error_handling(self):
        """Test error handling for invalid files."""
        parser = ExcelParser()
        
        # Test with non-existent file
        with pytest.raises(FileNotFoundError):
            parser.parse("non_existent_file.xlsx")
        
        # Test with invalid format
        with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as tmp:
            tmp.write(b'not an excel file')
            tmp_path = tmp.name
        
        try:
            with pytest.raises(ValueError):
                parser.parse(tmp_path)
        finally:
            Path(tmp_path).unlink()
        
        # Test with corrupted Excel file
        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp:
            tmp.write(b'corrupted excel content')
            tmp_path = tmp.name
        
        try:
            with pytest.raises(RuntimeError):
                parser.parse(tmp_path)
        finally:
            Path(tmp_path).unlink()


class TestWordParser:
    """Test cases for WordParser."""
    
    def test_supported_formats(self):
        """Test Word parser supported formats."""
        parser = WordParser()
        formats = parser.get_supported_formats()
        
        assert '.docx' in formats
        # Note: .doc format requires additional conversion and is not currently supported
    
    def test_validate_format(self):
        """Test Word format validation."""
        parser = WordParser()
        
        with tempfile.NamedTemporaryFile(suffix='.docx', delete=False) as tmp:
            tmp.write(b'dummy content')
            tmp_path = tmp.name
        
        try:
            assert parser.validate_format(tmp_path) is True
        finally:
            Path(tmp_path).unlink()
    
    def test_parse_basic(self):
        """Test basic Word parsing with a real document."""
        from docx import Document as DocxDocument
        
        parser = WordParser()
        
        # Create a proper Word document
        with tempfile.NamedTemporaryFile(suffix='.docx', delete=False) as tmp:
            tmp.close()  # Close the file so docx can write to it
            
            # Create a simple document
            doc = DocxDocument()
            doc.add_paragraph('Test paragraph')
            doc.save(tmp.name)
            
            tmp_path = tmp.name
        
        try:
            result = parser.parse(tmp_path)
            assert result.metadata.format == DocumentFormat.WORD
            assert result.metadata.file_name == Path(tmp_path).name
            assert len(result.text_content) > 0
            assert result.text_content[0].text == 'Test paragraph'
        finally:
            Path(tmp_path).unlink()


class TestPDFParser:
    """Test cases for PDFParser."""
    
    def test_supported_formats(self):
        """Test PDF parser supported formats."""
        parser = PDFParser()
        formats = parser.get_supported_formats()
        
        assert '.pdf' in formats
    
    def test_validate_format(self):
        """Test PDF format validation."""
        parser = PDFParser()
        
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp:
            tmp.write(b'dummy content')
            tmp_path = tmp.name
        
        try:
            assert parser.validate_format(tmp_path) is True
        finally:
            Path(tmp_path).unlink()
    
    def test_parse_basic(self):
        """Test basic PDF parsing error handling for invalid PDF."""
        parser = PDFParser()
        
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp:
            tmp.write(b'dummy content')  # Not a valid PDF
            tmp_path = tmp.name
        
        try:
            # Should raise RuntimeError for invalid PDF content
            with pytest.raises(RuntimeError, match="Failed to parse PDF file"):
                parser.parse(tmp_path)
        finally:
            Path(tmp_path).unlink()