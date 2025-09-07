#!/usr/bin/env python3
"""Integration test for Excel parser functionality."""

import tempfile
from pathlib import Path
import openpyxl
from openpyxl.styles import Font
from openpyxl.chart import BarChart, Reference

from document_parser.parsers.factory import create_default_factory


def create_test_excel_file():
    """Create a comprehensive test Excel file."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Test Data"
    
    # Add title
    ws['A1'] = "Sales Report 2024"
    ws['A1'].font = Font(bold=True, size=16)
    ws.merge_cells('A1:D1')
    
    # Add headers
    headers = ['Product', 'Q1', 'Q2', 'Q3']
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=3, column=col, value=header)
        cell.font = Font(bold=True)
    
    # Add data
    data = [
        ['Product A', 100, 120, 110],
        ['Product B', 80, 90, 95],
        ['Product C', 150, 140, 160]
    ]
    
    for row_idx, row_data in enumerate(data, 4):
        for col_idx, value in enumerate(row_data, 1):
            ws.cell(row=row_idx, column=col_idx, value=value)
    
    # Create a chart
    chart = BarChart()
    chart.title = "Quarterly Sales"
    chart.x_axis.title = "Products"
    chart.y_axis.title = "Sales"
    
    # Add data to chart
    data_ref = Reference(ws, min_col=2, min_row=3, max_row=6, max_col=4)
    cats_ref = Reference(ws, min_col=1, min_row=4, max_row=6)
    chart.add_data(data_ref, titles_from_data=True)
    chart.set_categories(cats_ref)
    
    # Add chart to worksheet
    ws.add_chart(chart, "F3")
    
    return wb


def main():
    """Test the Excel parser integration."""
    print("Creating test Excel file...")
    
    # Create test file
    wb = create_test_excel_file()
    
    with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp:
        wb.save(tmp.name)
        test_file_path = tmp.name
    
    try:
        print(f"Test file created: {test_file_path}")
        
        # Create factory and parse the file
        factory = create_default_factory()
        parser = factory.create_parser(test_file_path)
        
        print("Parsing Excel file...")
        result = parser.parse(test_file_path)
        
        # Display results
        print(f"\n=== PARSING RESULTS ===")
        print(f"File: {result.metadata.file_name}")
        print(f"Format: {result.metadata.format.value}")
        print(f"Size: {result.metadata.file_size} bytes")
        print(f"Worksheets: {result.structure.page_count}")
        
        print(f"\n=== TEXT CONTENT ({len(result.text_content)} items) ===")
        for i, text in enumerate(result.text_content[:10]):  # Show first 10
            role = text.semantic_role.value
            bold = " (BOLD)" if text.formatting.is_bold else ""
            print(f"{i+1}. [{role}] {text.text}{bold}")
        
        if len(result.text_content) > 10:
            print(f"... and {len(result.text_content) - 10} more items")
        
        print(f"\n=== VISUAL ELEMENTS ({len(result.visual_elements)} items) ===")
        for i, element in enumerate(result.visual_elements):
            element_type = element.type.value
            content_info = ""
            
            if element_type == "chart":
                chart_type = element.content.get('chart_type', 'Unknown')
                title = element.content.get('title', 'No title')
                content_info = f" - {chart_type}, Title: {title}"
            elif element_type == "table":
                table_type = element.content.get('type', 'Unknown')
                if table_type == 'merged_cells':
                    range_info = element.content.get('range', '')
                    content_info = f" - Merged cells: {range_info}"
                elif table_type == 'data_table':
                    dims = element.content.get('dimensions', {})
                    rows = dims.get('rows', 0)
                    cols = dims.get('columns', 0)
                    content_info = f" - Data table: {rows}x{cols}"
            
            print(f"{i+1}. {element_type.upper()}{content_info}")
        
        print(f"\n=== STRUCTURE ===")
        for section in result.structure.sections:
            print(f"Sheet: {section['name']} - {section['text_elements']} text, {section['visual_elements']} visual")
        
        print(f"\nParsing completed successfully!")
        
    finally:
        # Clean up
        Path(test_file_path).unlink()
        print(f"Test file cleaned up.")


if __name__ == "__main__":
    main()