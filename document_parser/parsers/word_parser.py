"""Word document parser implementation."""

import uuid
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from pathlib import Path

from docx import Document
from docx.document import Document as DocxDocument
from docx.text.paragraph import Paragraph
from docx.table import Table
from docx.shape import InlineShape
from docx.shared import Inches
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
from docx.enum.style import WD_STYLE_TYPE

from .interface import BaseDocumentParser
from ..models.document import (
    ParsedDocument, DocumentMetadata, DocumentFormat, 
    DocumentStructure, TextContent, VisualElement, VisualElementType,
    BoundingBox, TextFormatting, SemanticRole
)


class WordParser(BaseDocumentParser):
    """Parser for Word documents (.docx, .doc)."""
    
    def get_supported_formats(self) -> List[str]:
        """Get supported Word file formats."""
        return ['.docx']  # Note: .doc requires additional conversion
    
    def parse(self, file_path: str) -> ParsedDocument:
        """
        Parse Word document and extract content including text, images, tables, and shapes.
        
        Args:
            file_path: Path to the Word file to parse
            
        Returns:
            ParsedDocument containing all extracted content and metadata
            
        Raises:
            FileNotFoundError: If the file doesn't exist
            ValueError: If the file format is not supported
            RuntimeError: If parsing fails
        """
        self._validate_file_exists(file_path)
        
        if not self.validate_format(file_path):
            raise ValueError(f"Unsupported file format for Word parser: {file_path}")
        
        try:
            # Load the document
            document = Document(file_path)
            
            # Extract metadata
            metadata = self._extract_metadata(file_path, document)
            
            # Extract content
            text_content = []
            visual_elements = []
            sections = []
            
            # Extract text content from paragraphs
            paragraph_content = self._extract_paragraph_content(document)
            text_content.extend(paragraph_content)
            
            # Extract tables
            table_elements = self._extract_tables(document)
            visual_elements.extend(table_elements)
            
            # Extract images and shapes
            image_elements = self._extract_images_and_shapes(document)
            visual_elements.extend(image_elements)
            
            # Analyze document structure
            structure_info = self._analyze_document_structure(document, text_content)
            sections = structure_info['sections']
            
            # Create document structure
            structure = DocumentStructure(
                sections=sections,
                hierarchy=structure_info['hierarchy'],
                page_count=self._estimate_page_count(document)
            )
            
            return ParsedDocument(
                metadata=metadata,
                text_content=text_content,
                visual_elements=visual_elements,
                structure=structure
            )
            
        except Exception as e:
            raise RuntimeError(f"Failed to parse Word file {file_path}: {str(e)}") from e
    
    def _extract_metadata(self, file_path: str, document: DocxDocument) -> DocumentMetadata:
        """Extract metadata from Word file and document properties."""
        file_path_obj = Path(file_path)
        
        # Get file system metadata
        stat = file_path_obj.stat()
        
        # Extract document properties if available
        core_props = document.core_properties
        author = core_props.author if core_props.author else None
        version = core_props.version if core_props.version else None
        created_date = core_props.created if core_props.created else datetime.fromtimestamp(stat.st_ctime)
        modified_date = core_props.modified if core_props.modified else datetime.fromtimestamp(stat.st_mtime)
        
        return DocumentMetadata(
            file_name=file_path_obj.name,
            format=DocumentFormat.WORD,
            file_size=stat.st_size,
            created_date=created_date,
            modified_date=modified_date,
            author=author,
            version=version
        )
    
    def _extract_paragraph_content(self, document: DocxDocument) -> List[TextContent]:
        """Extract text content from document paragraphs."""
        text_content = []
        
        for para_idx, paragraph in enumerate(document.paragraphs):
            if paragraph.text.strip():
                # Extract paragraph formatting
                formatting = self._extract_paragraph_formatting(paragraph)
                
                # Determine semantic role
                semantic_role = self._determine_paragraph_semantic_role(paragraph, para_idx)
                
                # Calculate approximate position
                position = BoundingBox(
                    x=0.0,
                    y=float(para_idx) * 20.0,  # Approximate line height
                    width=500.0,  # Approximate page width
                    height=20.0   # Approximate paragraph height
                )
                
                text_content.append(TextContent(
                    id=f"paragraph_{para_idx}",
                    text=paragraph.text.strip(),
                    formatting=formatting,
                    position=position,
                    semantic_role=semantic_role
                ))
        
        return text_content
    
    def _extract_paragraph_formatting(self, paragraph: Paragraph) -> TextFormatting:
        """Extract formatting information from a paragraph."""
        # Get the first run's formatting as representative
        font_name = None
        font_size = None
        is_bold = False
        is_italic = False
        color = None
        
        if paragraph.runs:
            first_run = paragraph.runs[0]
            if first_run.font:
                font = first_run.font
                font_name = font.name
                font_size = float(font.size.pt) if font.size else None
                is_bold = font.bold if font.bold is not None else False
                is_italic = font.italic if font.italic is not None else False
                if font.color and hasattr(font.color, 'rgb') and font.color.rgb:
                    color = str(font.color.rgb)
        
        return TextFormatting(
            font_name=font_name,
            font_size=font_size,
            is_bold=is_bold,
            is_italic=is_italic,
            color=color
        )
    
    def _determine_paragraph_semantic_role(self, paragraph: Paragraph, para_idx: int) -> SemanticRole:
        """Determine the semantic role of a paragraph based on its style and formatting."""
        # Check paragraph style
        if paragraph.style:
            style_name = paragraph.style.name.lower()
            
            # Check for title styles
            if 'title' in style_name:
                return SemanticRole.TITLE
            
            # Check for heading styles
            if 'heading' in style_name or style_name.startswith('heading'):
                return SemanticRole.HEADING
            
            # Check for caption styles
            if 'caption' in style_name:
                return SemanticRole.CAPTION
        
        # Check formatting-based heuristics
        formatting = self._extract_paragraph_formatting(paragraph)
        
        # First paragraph with bold formatting might be title
        if para_idx == 0 and formatting.is_bold:
            return SemanticRole.TITLE
        
        # Bold paragraphs might be headings
        if formatting.is_bold and len(paragraph.text.strip()) < 100:
            return SemanticRole.HEADING
        
        # Default to body text
        return SemanticRole.BODY
    
    def _extract_tables(self, document: DocxDocument) -> List[VisualElement]:
        """Extract table structures from the document."""
        table_elements = []
        
        for table_idx, table in enumerate(document.tables):
            # Extract table content
            table_data = self._extract_table_data(table)
            
            # Calculate approximate position
            position = BoundingBox(
                x=0.0,
                y=float(table_idx) * 100.0,  # Approximate spacing
                width=500.0,  # Approximate table width
                height=float(len(table.rows)) * 20.0  # Approximate row height
            )
            
            # Create table content structure
            content = {
                'table_type': 'data_table',
                'rows': len(table.rows),
                'columns': len(table.columns) if table.rows else 0,
                'data': table_data,
                'has_header': self._has_table_header(table),
                'cell_count': len(table.rows) * len(table.columns) if table.rows else 0
            }
            
            table_elements.append(VisualElement(
                id=f"table_{table_idx}",
                type=VisualElementType.TABLE,
                position=position,
                content=content,
                relationships=[]
            ))
        
        return table_elements
    
    def _extract_table_data(self, table: Table) -> List[List[str]]:
        """Extract data from a table."""
        table_data = []
        
        for row in table.rows:
            row_data = []
            for cell in row.cells:
                cell_text = cell.text.strip()
                row_data.append(cell_text)
            table_data.append(row_data)
        
        return table_data
    
    def _has_table_header(self, table: Table) -> bool:
        """Check if the table appears to have a header row."""
        if not table.rows:
            return False
        
        first_row = table.rows[0]
        
        # Check if first row cells have different formatting (bold)
        has_bold_formatting = False
        for cell in first_row.cells:
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    if run.font and run.font.bold:
                        has_bold_formatting = True
                        break
                if has_bold_formatting:
                    break
            if has_bold_formatting:
                break
        
        # If no bold formatting found, check if first row contains typical header words
        if not has_bold_formatting:
            first_row_text = ' '.join([cell.text.strip().lower() for cell in first_row.cells])
            header_indicators = ['parameter', 'name', 'value', 'type', 'description', 'id', 'title']
            for indicator in header_indicators:
                if indicator in first_row_text:
                    return True
        
        return has_bold_formatting
    
    def _extract_images_and_shapes(self, document: DocxDocument) -> List[VisualElement]:
        """Extract images and shape objects from the document."""
        visual_elements = []
        
        # Extract inline images from paragraphs
        for para_idx, paragraph in enumerate(document.paragraphs):
            # Check for inline shapes in paragraph runs
            for run_idx, run in enumerate(paragraph.runs):
                if hasattr(run, '_element') and run._element is not None:
                    # Look for inline shapes (images)
                    inline_shapes = self._find_inline_shapes_in_run(run)
                    for shape_idx, inline_shape in enumerate(inline_shapes):
                        element = self._create_inline_shape_element(
                            inline_shape, para_idx, run_idx, shape_idx
                        )
                        if element:
                            visual_elements.append(element)
        
        # Extract images from document parts (alternative method)
        image_elements = self._extract_document_images(document)
        visual_elements.extend(image_elements)
        
        # Extract text boxes and shapes from document body
        shape_elements = self._extract_document_shapes(document)
        visual_elements.extend(shape_elements)
        
        # Extract drawing objects from headers and footers
        header_footer_elements = self._extract_header_footer_elements(document)
        visual_elements.extend(header_footer_elements)
        
        return visual_elements
    
    def _find_inline_shapes_in_run(self, run) -> List[Any]:
        """Find inline shapes within a text run."""
        inline_shapes = []
        
        try:
            # Access the run's XML element to find inline shapes
            if hasattr(run, '_element'):
                element = run._element
                # Look for drawing elements in the run
                drawings = element.xpath('.//w:drawing')
                for drawing in drawings:
                    inline_shapes.append(drawing)
                
                # Also look for embedded objects
                objects = element.xpath('.//w:object')
                for obj in objects:
                    inline_shapes.append(obj)
                    
                # Look for pictures
                pics = element.xpath('.//pic:pic', namespaces={
                    'pic': 'http://schemas.openxmlformats.org/drawingml/2006/picture'
                })
                for pic in pics:
                    inline_shapes.append(pic)
                    
        except Exception:
            # If extraction fails, continue without error
            pass
        
        return inline_shapes
    
    def _create_inline_shape_element(self, inline_shape, para_idx: int, run_idx: int, shape_idx: int) -> Optional[VisualElement]:
        """Create a VisualElement from an inline shape."""
        try:
            # Calculate approximate position
            position = BoundingBox(
                x=0.0,
                y=float(para_idx) * 20.0,
                width=100.0,  # Default width
                height=100.0  # Default height
            )
            
            # Determine element type and extract content
            element_type = VisualElementType.IMAGE  # Default to image
            content = {
                'shape_type': 'inline_image',
                'description': 'Inline image or shape',
                'paragraph_index': para_idx
            }
            
            return VisualElement(
                id=f"inline_shape_{para_idx}_{run_idx}_{shape_idx}",
                type=element_type,
                position=position,
                content=content,
                relationships=[]
            )
        except Exception:
            return None
    
    def _extract_document_images(self, document: DocxDocument) -> List[VisualElement]:
        """Extract images from document using document parts."""
        image_elements = []
        
        try:
            # Access document parts to find images
            if hasattr(document, 'part') and document.part:
                part = document.part
                if hasattr(part, 'related_parts'):
                    for rel_id, related_part in part.related_parts.items():
                        if hasattr(related_part, 'content_type'):
                            content_type = related_part.content_type
                            if content_type and 'image' in content_type:
                                element = self._create_image_element_from_part(
                                    related_part, rel_id
                                )
                                if element:
                                    image_elements.append(element)
        except Exception:
            # If extraction fails, continue without error
            pass
        
        return image_elements
    
    def _create_image_element_from_part(self, image_part, rel_id: str) -> Optional[VisualElement]:
        """Create a VisualElement from an image part."""
        try:
            # Extract image information
            content_type = getattr(image_part, 'content_type', 'unknown')
            
            # Determine image format from content type
            image_format = 'unknown'
            if 'jpeg' in content_type:
                image_format = 'jpeg'
            elif 'png' in content_type:
                image_format = 'png'
            elif 'gif' in content_type:
                image_format = 'gif'
            
            position = BoundingBox(
                x=0.0,
                y=0.0,
                width=200.0,  # Default width
                height=150.0  # Default height
            )
            
            content = {
                'image_format': image_format,
                'content_type': content_type,
                'relationship_id': rel_id,
                'size_bytes': len(image_part.blob) if hasattr(image_part, 'blob') else 0
            }
            
            return VisualElement(
                id=f"image_{rel_id}",
                type=VisualElementType.IMAGE,
                position=position,
                content=content,
                relationships=[]
            )
        except Exception:
            return None
    
    def _extract_document_shapes(self, document: DocxDocument) -> List[VisualElement]:
        """Extract text boxes and other shapes from the document."""
        shape_elements = []
        
        try:
            # Access the document's XML to find shape elements
            if hasattr(document, 'element') and document.element is not None:
                body = document.element.body
                
                # Look for text boxes and shapes in the document body
                shapes = body.xpath('.//w:txbxContent', namespaces={
                    'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
                })
                
                for shape_idx, shape in enumerate(shapes):
                    element = self._create_textbox_element(shape, shape_idx)
                    if element:
                        shape_elements.append(element)
                
                # Look for drawing shapes
                drawings = body.xpath('.//w:drawing', namespaces={
                    'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
                })
                
                for drawing_idx, drawing in enumerate(drawings):
                    element = self._create_drawing_element(drawing, drawing_idx)
                    if element:
                        shape_elements.append(element)
                        
        except Exception:
            # If extraction fails, continue without error
            pass
        
        return shape_elements
    
    def _create_textbox_element(self, textbox_xml, shape_idx: int) -> Optional[VisualElement]:
        """Create a VisualElement from a text box XML element."""
        try:
            # Extract text content from text box
            text_content = ""
            paragraphs = textbox_xml.xpath('.//w:p', namespaces={
                'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
            })
            
            for para in paragraphs:
                text_runs = para.xpath('.//w:t', namespaces={
                    'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
                })
                para_text = ''.join([run.text for run in text_runs if run.text])
                if para_text.strip():
                    text_content += para_text.strip() + " "
            
            if text_content.strip():
                position = BoundingBox(
                    x=0.0,
                    y=float(shape_idx) * 50.0,
                    width=200.0,
                    height=50.0
                )
                
                content = {
                    'shape_type': 'textbox',
                    'text_content': text_content.strip(),
                    'description': 'Text box content'
                }
                
                return VisualElement(
                    id=f"textbox_{shape_idx}",
                    type=VisualElementType.SHAPE,
                    position=position,
                    content=content,
                    relationships=[]
                )
        except Exception:
            pass
        
        return None
    
    def _create_drawing_element(self, drawing_xml, drawing_idx: int) -> Optional[VisualElement]:
        """Create a VisualElement from a drawing XML element."""
        try:
            position = BoundingBox(
                x=0.0,
                y=float(drawing_idx) * 100.0,
                width=150.0,
                height=100.0
            )
            
            content = {
                'shape_type': 'drawing',
                'description': 'Drawing or shape object',
                'drawing_index': drawing_idx
            }
            
            return VisualElement(
                id=f"drawing_{drawing_idx}",
                type=VisualElementType.SHAPE,
                position=position,
                content=content,
                relationships=[]
            )
        except Exception:
            pass
        
        return None
    
    def _extract_header_footer_elements(self, document: DocxDocument) -> List[VisualElement]:
        """Extract visual elements from headers and footers."""
        elements = []
        
        try:
            # Access document sections to get headers and footers
            if hasattr(document, 'sections'):
                for section_idx, section in enumerate(document.sections):
                    # Extract from header
                    if hasattr(section, 'header'):
                        header_elements = self._extract_elements_from_part(
                            section.header, f"header_{section_idx}"
                        )
                        elements.extend(header_elements)
                    
                    # Extract from footer
                    if hasattr(section, 'footer'):
                        footer_elements = self._extract_elements_from_part(
                            section.footer, f"footer_{section_idx}"
                        )
                        elements.extend(footer_elements)
        except Exception:
            # If extraction fails, continue without error
            pass
        
        return elements
    
    def _extract_elements_from_part(self, part, part_name: str) -> List[VisualElement]:
        """Extract visual elements from a document part (header/footer)."""
        elements = []
        
        try:
            if hasattr(part, 'paragraphs'):
                for para_idx, paragraph in enumerate(part.paragraphs):
                    # Look for images in header/footer paragraphs
                    for run in paragraph.runs:
                        if hasattr(run, '_element'):
                            drawings = run._element.xpath('.//w:drawing')
                            for drawing_idx, drawing in enumerate(drawings):
                                element = VisualElement(
                                    id=f"{part_name}_drawing_{para_idx}_{drawing_idx}",
                                    type=VisualElementType.IMAGE,
                                    position=BoundingBox(x=0.0, y=0.0, width=100.0, height=50.0),
                                    content={
                                        'location': part_name,
                                        'description': f'Image in {part_name}'
                                    },
                                    relationships=[]
                                )
                                elements.append(element)
        except Exception:
            pass
        
        return elements
    
    def _analyze_document_structure(self, document: DocxDocument, text_content: List[TextContent]) -> Dict[str, Any]:
        """Analyze the logical structure of the document."""
        sections = []
        hierarchy = {'headings': [], 'paragraphs': len(document.paragraphs)}
        
        # Analyze headings and create sections
        current_section = None
        heading_count = 0
        
        for idx, text_element in enumerate(text_content):
            if text_element.semantic_role == SemanticRole.TITLE:
                sections.append({
                    'name': 'Document Title',
                    'type': 'title',
                    'start_index': idx,
                    'text_preview': text_element.text[:50] + '...' if len(text_element.text) > 50 else text_element.text
                })
            elif text_element.semantic_role == SemanticRole.HEADING:
                heading_count += 1
                if current_section:
                    current_section['end_index'] = idx - 1
                
                current_section = {
                    'name': f'Section {heading_count}',
                    'type': 'section',
                    'start_index': idx,
                    'heading_text': text_element.text,
                    'text_preview': text_element.text[:50] + '...' if len(text_element.text) > 50 else text_element.text
                }
                sections.append(current_section)
                hierarchy['headings'].append(text_element.text)
        
        # Close the last section
        if current_section:
            current_section['end_index'] = len(text_content) - 1
        
        # If no sections were found, create a default section
        if not sections:
            sections.append({
                'name': 'Document Content',
                'type': 'content',
                'start_index': 0,
                'end_index': len(text_content) - 1,
                'text_preview': 'Document content'
            })
        
        return {
            'sections': sections,
            'hierarchy': hierarchy
        }
    
    def _estimate_page_count(self, document: DocxDocument) -> int:
        """Estimate the number of pages in the document."""
        # Simple estimation based on paragraph count
        # In practice, this would require more sophisticated calculation
        # considering page breaks, formatting, etc.
        
        paragraph_count = len(document.paragraphs)
        table_count = len(document.tables)
        
        # Rough estimation: ~25 paragraphs per page, tables count as 5 paragraphs each
        estimated_content_units = paragraph_count + (table_count * 5)
        estimated_pages = max(1, estimated_content_units // 25)
        
        return estimated_pages