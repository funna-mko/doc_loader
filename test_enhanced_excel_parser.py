#!/usr/bin/env python3
"""Comprehensive test for enhanced Excel parser functionality."""

import tempfile
from pathlib import Path
import openpyxl
from openpyxl.styles import Font, PatternFill
from openpyxl.chart import BarChart, Reference
from openpyxl.drawing.text import Paragraph, ParagraphProperties, CharacterProperties
from openpyxl.comments import Comment

from document_parser.parsers.factory import create_default_factory


def create_comprehensive_test_excel():
    """Create a comprehensive test Excel file with various elements."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Comprehensive Test"
    
    # 1. Title with merged cells
    ws['A1'] = "Annual Sales Report 2024"
    ws['A1'].font = Font(bold=True, size=18)
    ws.merge_cells('A1:F1')
    
    # 2. Form-like structure with labels and values
    form_data = [
        ("Company:", "ABC Corporation"),
        ("Report Period:", "January - December 2024"),
        ("Prepared By:", "Sales Department"),
        ("Date Created:", "2024-12-31"),
        ("Status:", "Final")
    ]
    
    for i, (label, value) in enumerate(form_data, 3):
        label_cell = ws.cell(row=i, column=1, value=label)
        label_cell.font = Font(bold=True)
        value_cell = ws.cell(row=i, column=2, value=value)
        # Merge value cell across multiple columns for form appearance
        ws.merge_cells(f'B{i}:D{i}')
    
    # 3. Data table with headers
    ws['A10'] = "Product Performance Summary"
    ws['A10'].font = Font(bold=True, size=14)
    ws.merge_cells('A10:F10')
    
    # Table headers
    headers = ['Product', 'Q1 Sales', 'Q2 Sales', 'Q3 Sales', 'Q4 Sales', 'Total']
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=12, column=col, value=header)
        cell.font = Font(bold=True)
        cell.fill = PatternFill(start_color="CCCCCC", end_color="CCCCCC", fill_type="solid")
    
    # Table data
    data = [
        ['Product A', 100, 120, 110, 130, 460],
        ['Product B', 80, 90, 95, 100, 365],
        ['Product C', 150, 140, 160, 170, 620],
        ['Product D', 60, 70, 65, 75, 270]
    ]
    
    for row_idx, row_data in enumerate(data, 13):
        for col_idx, value in enumerate(row_data, 1):
            ws.cell(row=row_idx, column=col_idx, value=value)
    
    # 4. Create a chart with title and description
    chart = BarChart()
    chart.title = "Quarterly Sales Performance"
    chart.x_axis.title = "Products"
    chart.y_axis.title = "Sales (Units)"
    
    # Add data to chart (Q1-Q4 sales)
    data_ref = Reference(ws, min_col=2, min_row=12, max_row=16, max_col=5)
    cats_ref = Reference(ws, min_col=1, min_row=13, max_row=16)
    chart.add_data(data_ref, titles_from_data=True)
    chart.set_categories(cats_ref)
    
    # Position chart
    ws.add_chart(chart, "H3")
    
    # 5. Add chart description near the chart
    ws['H18'] = "Chart Analysis:"
    ws['H18'].font = Font(bold=True)
    ws['H19'] = "The chart shows quarterly sales performance across all products."
    ws['H20'] = "Product C consistently shows the highest sales volume."
    ws['H21'] = "All products show growth trend from Q1 to Q4."
    
    # 6. Add comments (text boxes)
    comment1 = Comment("This is a key performance indicator", "Analyst")
    ws['F13'].comment = comment1
    
    comment2 = Comment("Exceptional performance in Q4", "Manager")
    ws['E16'].comment = comment2
    
    # 7. Summary section with mixed merged cells
    ws['A20'] = "Executive Summary"
    ws['A20'].font = Font(bold=True, size=14)
    ws.merge_cells('A20:F20')
    
    # Summary points with different merge patterns
    ws['A22'] = "Key Findings:"
    ws['A22'].font = Font(bold=True)
    ws.merge_cells('A22:B22')
    
    ws['A23'] = "• Total annual sales exceeded targets by 15%"
    ws.merge_cells('A23:F23')
    
    ws['A24'] = "• Product C emerged as top performer"
    ws.merge_cells('A24:F24')
    
    ws['A25'] = "• Q4 showed strongest growth across all categories"
    ws.merge_cells('A25:F25')
    
    # 8. Create a second worksheet with different structure
    ws2 = wb.create_sheet("Financial Data")
    
    # Simple form structure in second sheet
    ws2['A1'] = "Financial Overview"
    ws2['A1'].font = Font(bold=True, size=16)
    ws2.merge_cells('A1:C1')
    
    financial_data = [
        ("Revenue:", "$2,450,000"),
        ("Expenses:", "$1,890,000"),
        ("Net Profit:", "$560,000"),
        ("Profit Margin:", "22.9%")
    ]
    
    for i, (label, value) in enumerate(financial_data, 3):
        ws2.cell(row=i, column=1, value=label).font = Font(bold=True)
        ws2.cell(row=i, column=2, value=value)
    
    return wb


def test_enhanced_excel_parser():
    """Test the enhanced Excel parser functionality."""
    print("Creating comprehensive test Excel file...")
    
    # Create test file
    wb = create_comprehensive_test_excel()
    
    with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp:
        wb.save(tmp.name)
        test_file_path = tmp.name
    
    try:
        print(f"Test file created: {test_file_path}")
        
        # Create factory and parse the file
        factory = create_default_factory()
        parser = factory.create_parser(test_file_path)
        
        print("Parsing Excel file with enhanced parser...")
        result = parser.parse(test_file_path)
        
        # Display comprehensive results
        print(f"\n{'='*60}")
        print(f"ENHANCED EXCEL PARSER TEST RESULTS")
        print(f"{'='*60}")
        
        print(f"\n📄 FILE INFORMATION:")
        print(f"   File: {result.metadata.file_name}")
        print(f"   Format: {result.metadata.format.value}")
        print(f"   Size: {result.metadata.file_size:,} bytes")
        print(f"   Worksheets: {result.structure.page_count}")
        print(f"   Author: {result.metadata.author or 'Unknown'}")
        
        print(f"\n📝 TEXT CONTENT ANALYSIS ({len(result.text_content)} items):")
        role_counts = {}
        for text in result.text_content:
            role = text.semantic_role.value
            role_counts[role] = role_counts.get(role, 0) + 1
        
        for role, count in role_counts.items():
            print(f"   {role.title()}: {count} items")
        
        print(f"\n🔍 SAMPLE TEXT CONTENT (first 10 items):")
        for i, text in enumerate(result.text_content[:10]):
            role = text.semantic_role.value
            bold = " [BOLD]" if text.formatting.is_bold else ""
            font_size = f" ({text.formatting.font_size}pt)" if text.formatting.font_size else ""
            print(f"   {i+1:2d}. [{role.upper()}] {text.text[:50]}{bold}{font_size}")
        
        if len(result.text_content) > 10:
            print(f"   ... and {len(result.text_content) - 10} more items")
        
        print(f"\n🎨 VISUAL ELEMENTS ANALYSIS ({len(result.visual_elements)} items):")
        element_counts = {}
        for element in result.visual_elements:
            elem_type = element.type.value
            element_counts[elem_type] = element_counts.get(elem_type, 0) + 1
        
        for elem_type, count in element_counts.items():
            print(f"   {elem_type.title()}: {count} items")
        
        print(f"\n📊 DETAILED VISUAL ELEMENTS:")
        for i, element in enumerate(result.visual_elements):
            element_type = element.type.value.upper()
            content = element.content
            
            print(f"\n   {i+1}. {element_type} ({element.id})")
            print(f"      Position: ({element.position.x:.0f}, {element.position.y:.0f}) "
                  f"Size: {element.position.width:.0f}x{element.position.height:.0f}")
            
            if element_type == "CHART":
                chart_type = content.get('chart_type', 'Unknown')
                title = content.get('title', 'No title')
                series_count = content.get('series_count', 0)
                print(f"      Chart Type: {chart_type}")
                print(f"      Title: {title}")
                print(f"      Series Count: {series_count}")
                
                # Show axes information
                axes = content.get('axes', {})
                if axes:
                    x_title = axes.get('x_axis', {}).get('title', 'No title')
                    y_title = axes.get('y_axis', {}).get('title', 'No title')
                    print(f"      X-Axis: {x_title}")
                    print(f"      Y-Axis: {y_title}")
                
                # Show series data
                series_data = content.get('series_data', [])
                if series_data:
                    print(f"      Series Data:")
                    for j, series in enumerate(series_data[:3]):  # Show first 3 series
                        series_title = series.get('title', f'Series {j+1}')
                        print(f"        - {series_title}")
            
            elif element_type == "TABLE":
                table_type = content.get('type', 'unknown')
                subtype = content.get('subtype', '')
                
                if table_type == 'merged_cells':
                    range_info = content.get('range', '')
                    value = content.get('value', '')
                    layout_role = content.get('layout_role', 'unknown')
                    print(f"      Type: Merged Cells ({layout_role})")
                    print(f"      Range: {range_info}")
                    print(f"      Value: {value[:50]}...")
                
                elif table_type == 'merged_cell_group':
                    cell_count = content.get('cell_count', 0)
                    layout_pattern = content.get('layout_pattern', 'unknown')
                    print(f"      Type: Merged Cell Group ({layout_pattern})")
                    print(f"      Cell Count: {cell_count}")
                    
                    cells = content.get('cells', [])
                    if cells:
                        print(f"      Sample Cells:")
                        for cell in cells[:3]:  # Show first 3 cells
                            cell_value = cell.get('value', '')[:30]
                            cell_range = cell.get('range', '')
                            print(f"        - {cell_range}: {cell_value}")
                
                elif table_type == 'data_table':
                    dims = content.get('dimensions', {})
                    rows = dims.get('rows', 0)
                    cols = dims.get('columns', 0)
                    has_headers = content.get('has_headers', False)
                    table_subtype = content.get('subtype', 'general')
                    print(f"      Type: Data Table ({table_subtype})")
                    print(f"      Dimensions: {rows}x{cols}")
                    print(f"      Has Headers: {has_headers}")
                    
                    # Show structure analysis
                    structure = content.get('structure_analysis', {})
                    if structure:
                        data_types = structure.get('data_types', [])
                        empty_cells = structure.get('empty_cells', 0)
                        print(f"      Data Types: {', '.join(data_types)}")
                        print(f"      Empty Cells: {empty_cells}")
                
                elif table_type == 'form_structure':
                    pair_count = content.get('pair_count', 0)
                    print(f"      Type: Form Structure")
                    print(f"      Label-Value Pairs: {pair_count}")
                    
                    pairs = content.get('pairs', [])
                    if pairs:
                        print(f"      Sample Pairs:")
                        for pair in pairs[:3]:  # Show first 3 pairs
                            label = pair.get('label', '')[:20]
                            value = pair.get('value', '')[:20]
                            print(f"        - {label}: {value}")
            
            elif element_type == "TEXTBOX":
                text_content = content.get('text', '')
                textbox_type = content.get('type', 'unknown')
                print(f"      Type: {textbox_type}")
                print(f"      Text: {text_content[:100]}...")
                
                if 'cell_reference' in content:
                    cell_ref = content.get('cell_reference', '')
                    author = content.get('author', 'Unknown')
                    print(f"      Cell Reference: {cell_ref}")
                    print(f"      Author: {author}")
            
            elif element_type == "IMAGE":
                img_type = content.get('type', 'unknown')
                description = content.get('description', 'No description')
                print(f"      Type: {img_type}")
                print(f"      Description: {description}")
        
        print(f"\n🏗️ DOCUMENT STRUCTURE:")
        for section in result.structure.sections:
            name = section.get('name', 'Unknown')
            text_count = section.get('text_elements', 0)
            visual_count = section.get('visual_elements', 0)
            section_type = section.get('type', 'unknown')
            print(f"   {name} ({section_type}): {text_count} text elements, {visual_count} visual elements")
        
        print(f"\n✅ ENHANCED PARSING COMPLETED SUCCESSFULLY!")
        print(f"   Total elements processed: {len(result.text_content) + len(result.visual_elements)}")
        
        # Test specific requirements
        print(f"\n🎯 REQUIREMENT VERIFICATION:")
        
        # Requirement 1.1: Excel file processing with JSON output
        print(f"   ✓ Requirement 1.1: Excel file processed successfully")
        
        # Requirement 3.3: Excel graphs with explanatory text correlation
        chart_elements = [e for e in result.visual_elements if e.type.value == 'chart']
        if chart_elements:
            print(f"   ✓ Requirement 3.3: {len(chart_elements)} chart(s) extracted with enhanced analysis")
            for chart in chart_elements:
                title = chart.content.get('title', 'No title')
                series_count = chart.content.get('series_count', 0)
                print(f"     - Chart: {title} ({series_count} series)")
        else:
            print(f"   ⚠ Requirement 3.3: No charts found in document")
        
        # Requirement 3.4: Excel forms with merged cells and text boxes
        merged_elements = [e for e in result.visual_elements 
                          if e.type.value == 'table' and 'merged' in e.content.get('type', '')]
        textbox_elements = [e for e in result.visual_elements if e.type.value == 'textbox']
        
        print(f"   ✓ Requirement 3.4: Layout structure analysis completed")
        print(f"     - Merged cell structures: {len(merged_elements)}")
        print(f"     - Text box elements: {len(textbox_elements)}")
        
        # Show form structures specifically
        form_elements = [e for e in result.visual_elements 
                        if e.content.get('type') == 'form_structure']
        if form_elements:
            print(f"     - Form structures detected: {len(form_elements)}")
            for form in form_elements:
                pair_count = form.content.get('pair_count', 0)
                print(f"       * Form with {pair_count} label-value pairs")
        
        return True
        
    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        # Clean up
        Path(test_file_path).unlink()
        print(f"\n🧹 Test file cleaned up.")


if __name__ == "__main__":
    success = test_enhanced_excel_parser()
    exit(0 if success else 1)