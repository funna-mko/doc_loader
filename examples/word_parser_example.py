"""Example demonstrating Word parser functionality."""

import tempfile
from pathlib import Path
from docx import Document as DocxDocument
from docx.shared import Inches

from document_parser.parsers.word_parser import WordParser
from document_parser.models.document import SemanticRole, VisualElementType


def create_sample_word_document():
    """Create a sample Word document for demonstration."""
    with tempfile.NamedTemporaryFile(suffix='.docx', delete=False) as tmp:
        tmp.close()
        
        # Create a comprehensive Word document
        doc = DocxDocument()
        
        # Add document title
        title = doc.add_paragraph('System Requirements Document')
        title.style = 'Title'
        
        # Add introduction section
        intro_heading = doc.add_paragraph('1. Introduction')
        intro_heading.style = 'Heading 1'
        
        doc.add_paragraph(
            'This document outlines the system requirements for the new '
            'document processing application. The system will handle multiple '
            'file formats and extract structured information.'
        )
        
        # Add requirements section
        req_heading = doc.add_paragraph('2. Functional Requirements')
        req_heading.style = 'Heading 1'
        
        doc.add_paragraph(
            'The system must support the following file formats:'
        )
        
        # Add a list of requirements
        doc.add_paragraph('• Excel files (.xlsx)')
        doc.add_paragraph('• Word documents (.docx)')
        doc.add_paragraph('• PDF files (.pdf)')
        
        # Add technical specifications table
        tech_heading = doc.add_paragraph('3. Technical Specifications')
        tech_heading.style = 'Heading 1'
        
        doc.add_paragraph('The following table shows the technical parameters:')
        
        # Create specifications table
        table = doc.add_table(rows=5, cols=3)
        table.style = 'Table Grid'
        
        # Add headers
        headers = ['Parameter', 'Value', 'Description']
        for i, header in enumerate(headers):
            cell = table.cell(0, i)
            cell.text = header
            # Make header bold
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.font.bold = True
        
        # Add data
        data = [
            ['Max File Size', '100MB', 'Maximum supported file size'],
            ['Processing Time', '< 30s', 'Maximum processing time per file'],
            ['Supported Languages', 'EN, JP', 'Languages for text extraction'],
            ['Output Format', 'JSON', 'Structured output format']
        ]
        
        for row_idx, row_data in enumerate(data, 1):
            for col_idx, cell_data in enumerate(row_data):
                table.cell(row_idx, col_idx).text = cell_data
        
        # Add architecture section
        arch_heading = doc.add_paragraph('4. System Architecture')
        arch_heading.style = 'Heading 1'
        
        doc.add_paragraph(
            'The system follows a modular architecture with the following components:'
        )
        
        # Add subsection
        parser_heading = doc.add_paragraph('4.1 Parser Components')
        parser_heading.style = 'Heading 2'
        
        doc.add_paragraph(
            'Each file format has a dedicated parser that handles format-specific '
            'extraction logic. The parsers implement a common interface for '
            'consistent processing.'
        )
        
        # Add conclusion
        conclusion_heading = doc.add_paragraph('5. Conclusion')
        conclusion_heading.style = 'Heading 1'
        
        doc.add_paragraph(
            'This document provides the foundation for implementing a robust '
            'document processing system that can handle various file formats '
            'and extract meaningful information.'
        )
        
        doc.save(tmp.name)
        return tmp.name


def demonstrate_word_parsing():
    """Demonstrate Word document parsing capabilities."""
    print("=== Word Parser Demonstration ===\n")
    
    # Create sample document
    print("Creating sample Word document...")
    doc_path = create_sample_word_document()
    
    try:
        # Initialize parser
        parser = WordParser()
        print(f"Supported formats: {parser.get_supported_formats()}")
        
        # Parse the document
        print(f"\nParsing document: {Path(doc_path).name}")
        result = parser.parse(doc_path)
        
        # Display metadata
        print("\n--- Document Metadata ---")
        print(f"File name: {result.metadata.file_name}")
        print(f"Format: {result.metadata.format}")
        print(f"File size: {result.metadata.file_size} bytes")
        print(f"Created: {result.metadata.created_date}")
        print(f"Modified: {result.metadata.modified_date}")
        if result.metadata.author:
            print(f"Author: {result.metadata.author}")
        
        # Display document structure
        print("\n--- Document Structure ---")
        print(f"Estimated pages: {result.structure.page_count}")
        print(f"Total sections: {len(result.structure.sections)}")
        print(f"Total paragraphs: {result.structure.hierarchy.get('paragraphs', 0)}")
        print(f"Headings found: {len(result.structure.hierarchy.get('headings', []))}")
        
        # Display sections
        print("\n--- Document Sections ---")
        for i, section in enumerate(result.structure.sections):
            print(f"{i+1}. {section['name']} ({section['type']})")
            if 'heading_text' in section:
                print(f"   Heading: {section['heading_text']}")
            print(f"   Preview: {section['text_preview']}")
        
        # Display text content by semantic role
        print("\n--- Text Content Analysis ---")
        
        # Group by semantic role
        content_by_role = {}
        for text_element in result.text_content:
            role = text_element.semantic_role
            if role not in content_by_role:
                content_by_role[role] = []
            content_by_role[role].append(text_element)
        
        for role, elements in content_by_role.items():
            print(f"\n{role.value.upper()} ({len(elements)} items):")
            for element in elements[:3]:  # Show first 3 items
                preview = element.text[:80] + "..." if len(element.text) > 80 else element.text
                print(f"  - {preview}")
            if len(elements) > 3:
                print(f"  ... and {len(elements) - 3} more")
        
        # Display visual elements
        print("\n--- Visual Elements ---")
        print(f"Total visual elements: {len(result.visual_elements)}")
        
        # Group by type
        elements_by_type = {}
        for element in result.visual_elements:
            elem_type = element.type
            if elem_type not in elements_by_type:
                elements_by_type[elem_type] = []
            elements_by_type[elem_type].append(element)
        
        for elem_type, elements in elements_by_type.items():
            print(f"\n{elem_type.value.upper()} ({len(elements)} items):")
            for element in elements:
                print(f"  - ID: {element.id}")
                if elem_type == VisualElementType.TABLE:
                    content = element.content
                    print(f"    Rows: {content.get('rows', 'N/A')}, "
                          f"Columns: {content.get('columns', 'N/A')}")
                    print(f"    Has header: {content.get('has_header', 'N/A')}")
                    if 'data' in content and content['data']:
                        print(f"    Sample data: {content['data'][0][:2]}...")  # First row, first 2 cells
                elif elem_type == VisualElementType.SHAPE:
                    content = element.content
                    print(f"    Type: {content.get('shape_type', 'N/A')}")
                    if 'text_content' in content:
                        preview = content['text_content'][:50] + "..." if len(content['text_content']) > 50 else content['text_content']
                        print(f"    Text: {preview}")
        
        print("\n=== Parsing Complete ===")
        
    finally:
        # Clean up
        Path(doc_path).unlink()


if __name__ == "__main__":
    demonstrate_word_parsing()