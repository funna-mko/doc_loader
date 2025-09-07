"""PDF document parser implementation."""

import uuid
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from pathlib import Path
import io

import PyPDF2
import pdfplumber
from pdf2image import convert_from_path
from PIL import Image

from .interface import BaseDocumentParser
from ..models.document import (
    ParsedDocument, DocumentMetadata, DocumentFormat, 
    DocumentStructure, TextContent, VisualElement, VisualElementType,
    BoundingBox, TextFormatting, SemanticRole
)


class PDFParser(BaseDocumentParser):
    """Parser for PDF documents (.pdf)."""
    
    def get_supported_formats(self) -> List[str]:
        """Get supported PDF file formats."""
        return ['.pdf']
    
    def parse(self, file_path: str) -> ParsedDocument:
        """
        Parse PDF document and extract content including text, images, and layout information.
        
        Args:
            file_path: Path to the PDF file to parse
            
        Returns:
            ParsedDocument containing all extracted content and metadata
            
        Raises:
            FileNotFoundError: If the file doesn't exist
            ValueError: If the file format is not supported
            RuntimeError: If parsing fails
        """
        self._validate_file_exists(file_path)
        
        if not self.validate_format(file_path):
            raise ValueError(f"Unsupported file format for PDF parser: {file_path}")
        
        try:
            # Extract metadata using PyPDF2
            metadata = self._extract_metadata(file_path)
            
            # Extract content using pdfplumber for better text and layout extraction
            text_content = []
            visual_elements = []
            sections = []
            
            with pdfplumber.open(file_path) as pdf:
                for page_num, page in enumerate(pdf.pages):
                    # Extract text content with layout information
                    page_text_content = self._extract_text_content(page, page_num)
                    text_content.extend(page_text_content)
                    
                    # Extract visual elements (tables, images, figures)
                    page_visual_elements = self._extract_visual_elements(page, page_num)
                    visual_elements.extend(page_visual_elements)
                    
                    # Create section for this page
                    sections.append({
                        'name': f'Page {page_num + 1}',
                        'type': 'page',
                        'page_number': page_num + 1,
                        'text_elements': len(page_text_content),
                        'visual_elements': len(page_visual_elements)
                    })
            
            # Convert PDF pages to images for image analysis
            page_images = self._convert_to_images(file_path)
            
            # Add image representations of pages as visual elements
            for page_num, page_image in enumerate(page_images):
                image_element = self._create_page_image_element(page_image, page_num)
                visual_elements.append(image_element)
            
            # Create document structure
            structure = DocumentStructure(
                sections=sections,
                hierarchy={'pages': len(sections), 'total_text_elements': len(text_content)},
                page_count=len(sections)
            )
            
            return ParsedDocument(
                metadata=metadata,
                text_content=text_content,
                visual_elements=visual_elements,
                structure=structure
            )
            
        except Exception as e:
            raise RuntimeError(f"Failed to parse PDF file {file_path}: {str(e)}") from e
    
    def _extract_metadata(self, file_path: str) -> DocumentMetadata:
        """Extract metadata from PDF file using PyPDF2."""
        file_path_obj = Path(file_path)
        
        # Get file system metadata
        stat = file_path_obj.stat()
        
        # Extract PDF metadata
        author = None
        version = None
        created_date = datetime.fromtimestamp(stat.st_ctime)
        modified_date = datetime.fromtimestamp(stat.st_mtime)
        
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                if pdf_reader.metadata:
                    metadata = pdf_reader.metadata
                    author = metadata.get('/Author', None)
                    
                    # Extract creation date if available
                    if '/CreationDate' in metadata:
                        creation_date_str = metadata['/CreationDate']
                        try:
                            # PDF date format: D:YYYYMMDDHHmmSSOHH'mm'
                            if creation_date_str.startswith('D:'):
                                date_part = creation_date_str[2:16]  # Extract YYYYMMDDHHMMSS
                                created_date = datetime.strptime(date_part, '%Y%m%d%H%M%S')
                        except (ValueError, TypeError):
                            pass  # Use file system date as fallback
                    
                    # Extract modification date if available
                    if '/ModDate' in metadata:
                        mod_date_str = metadata['/ModDate']
                        try:
                            if mod_date_str.startswith('D:'):
                                date_part = mod_date_str[2:16]
                                modified_date = datetime.strptime(date_part, '%Y%m%d%H%M%S')
                        except (ValueError, TypeError):
                            pass  # Use file system date as fallback
                    
                    # Extract version/producer information
                    version = metadata.get('/Producer', None)
        
        except Exception:
            # If metadata extraction fails, use file system metadata
            pass
        
        return DocumentMetadata(
            file_name=file_path_obj.name,
            format=DocumentFormat.PDF,
            file_size=stat.st_size,
            created_date=created_date,
            modified_date=modified_date,
            author=author,
            version=version
        )
    
    def _extract_text_content(self, page: Any, page_num: int) -> List[TextContent]:
        """Extract text content from a PDF page with layout information."""
        text_content = []
        
        # Extract text with character-level positioning
        chars = page.chars
        
        if not chars:
            return text_content
        
        # Group characters into words and lines
        text_blocks = self._group_characters_into_blocks(chars)
        
        for block_idx, text_block in enumerate(text_blocks):
            if text_block['text'].strip():
                # Determine semantic role based on formatting and position
                semantic_role = self._determine_text_semantic_role(text_block, page_num, block_idx)
                
                # Extract formatting information
                formatting = self._extract_text_formatting(text_block)
                
                # Create bounding box
                position = BoundingBox(
                    x=text_block['x0'],
                    y=text_block['top'],
                    width=text_block['x1'] - text_block['x0'],
                    height=text_block['bottom'] - text_block['top']
                )
                
                text_content.append(TextContent(
                    id=f"page_{page_num}_text_{block_idx}",
                    text=text_block['text'].strip(),
                    formatting=formatting,
                    position=position,
                    semantic_role=semantic_role
                ))
        
        return text_content
    
    def _group_characters_into_blocks(self, chars: List[Dict]) -> List[Dict[str, Any]]:
        """Group individual characters into meaningful text blocks."""
        if not chars:
            return []
        
        # Sort characters by position (top to bottom, left to right)
        sorted_chars = sorted(chars, key=lambda c: (c['top'], c['x0']))
        
        text_blocks = []
        current_block = None
        
        for char in sorted_chars:
            # Start new block if this is the first character or if there's a significant gap
            if (current_block is None or 
                abs(char['top'] - current_block['top']) > 5 or  # Different line
                char['x0'] - current_block['x1'] > 10):  # Significant horizontal gap
                
                # Finalize previous block
                if current_block:
                    text_blocks.append(current_block)
                
                # Start new block
                current_block = {
                    'text': char['text'],
                    'x0': char['x0'],
                    'x1': char['x1'],
                    'top': char['top'],
                    'bottom': char['bottom'],
                    'fontname': char.get('fontname', ''),
                    'size': char.get('size', 12),
                    'chars': [char]
                }
            else:
                # Add to current block
                current_block['text'] += char['text']
                current_block['x1'] = char['x1']
                current_block['bottom'] = max(current_block['bottom'], char['bottom'])
                current_block['chars'].append(char)
        
        # Add the last block
        if current_block:
            text_blocks.append(current_block)
        
        return text_blocks
    
    def _determine_text_semantic_role(self, text_block: Dict[str, Any], page_num: int, block_idx: int) -> SemanticRole:
        """Determine the semantic role of a text block based on formatting and position."""
        text = text_block['text'].strip()
        font_size = text_block.get('size', 12)
        font_name = text_block.get('fontname', '').lower()
        
        # Check for title characteristics (large font, first page, top position)
        if (page_num == 0 and block_idx < 3 and 
            font_size > 16 and len(text) < 100):
            return SemanticRole.TITLE
        
        # Check for heading characteristics (bold font, larger size)
        if ('bold' in font_name or font_size > 14) and len(text) < 200:
            return SemanticRole.HEADING
        
        # Check for caption characteristics (small font, contains "Figure", "Table", etc.)
        if (font_size < 10 or 
            any(keyword in text.lower() for keyword in ['figure', 'table', 'chart', 'image'])):
            return SemanticRole.CAPTION
        
        # Default to body text
        return SemanticRole.BODY
    
    def _extract_text_formatting(self, text_block: Dict[str, Any]) -> TextFormatting:
        """Extract formatting information from a text block."""
        font_name = text_block.get('fontname', '')
        font_size = text_block.get('size', 12)
        
        # Determine if text is bold or italic based on font name
        is_bold = 'bold' in font_name.lower()
        is_italic = 'italic' in font_name.lower() or 'oblique' in font_name.lower()
        
        return TextFormatting(
            font_name=font_name,
            font_size=float(font_size),
            is_bold=is_bold,
            is_italic=is_italic,
            color=None  # Color information not easily available in pdfplumber
        )
    
    def _extract_visual_elements(self, page: Any, page_num: int) -> List[VisualElement]:
        """Extract visual elements like tables and figures from a PDF page."""
        visual_elements = []
        
        # Extract tables
        tables = page.find_tables()
        for table_idx, table in enumerate(tables):
            table_element = self._create_table_element(table, page_num, table_idx)
            visual_elements.append(table_element)
        
        # Extract images/figures (detected as non-text rectangular regions)
        figures = self._detect_figures(page, page_num)
        visual_elements.extend(figures)
        
        # Extract lines and shapes that might represent diagrams
        lines = page.lines
        if lines:
            diagram_element = self._create_diagram_element(lines, page_num)
            if diagram_element:
                visual_elements.append(diagram_element)
        
        return visual_elements
    
    def _create_table_element(self, table: Any, page_num: int, table_idx: int) -> VisualElement:
        """Create a VisualElement for a detected table."""
        # Extract table data
        table_data = table.extract()
        
        # Calculate table bounding box
        bbox = table.bbox
        position = BoundingBox(
            x=bbox[0],
            y=bbox[1],
            width=bbox[2] - bbox[0],
            height=bbox[3] - bbox[1]
        )
        
        # Analyze table structure
        rows = len(table_data) if table_data else 0
        cols = len(table_data[0]) if table_data and table_data[0] else 0
        
        content = {
            'table_type': 'extracted_table',
            'rows': rows,
            'columns': cols,
            'data': table_data,
            'has_header': self._table_has_header(table_data),
            'cell_count': rows * cols
        }
        
        return VisualElement(
            id=f"page_{page_num}_table_{table_idx}",
            type=VisualElementType.TABLE,
            position=position,
            content=content,
            relationships=[]
        )
    
    def _table_has_header(self, table_data: List[List[str]]) -> bool:
        """Determine if a table has a header row."""
        if not table_data or len(table_data) < 2:
            return False
        
        first_row = table_data[0]
        second_row = table_data[1]
        
        # Check if first row has typical header patterns
        header_indicators = ['header', 'name', 'id', 'type', 'date', 'status']
        has_header_words = any(
            any(indicator in str(cell).lower() for indicator in header_indicators)
            for cell in first_row if cell
        )
        
        # Simple heuristic: if first row contains more text and second row contains more numbers
        first_row_text_count = sum(1 for cell in first_row if cell and not str(cell).isdigit())
        second_row_text_count = sum(1 for cell in second_row if cell and not str(cell).isdigit())
        
        # Return True if has header words OR first row has significantly more text
        return has_header_words or (first_row_text_count > second_row_text_count)
    
    def _detect_figures(self, page: Any, page_num: int) -> List[VisualElement]:
        """Detect figure/image regions in the PDF page."""
        figures = []
        
        # Get page dimensions
        page_width = page.width
        page_height = page.height
        
        # Look for rectangular regions that might contain figures
        # This is a simplified approach - in practice, you'd use more sophisticated detection
        
        # Extract rectangles and curves that might indicate figures
        rects = page.rects
        curves = page.curves
        
        if rects or curves:
            # Group nearby rectangles and curves as potential figures
            figure_regions = self._group_graphic_elements(rects, curves)
            
            for fig_idx, region in enumerate(figure_regions):
                if self._is_significant_figure_region(region, page_width, page_height):
                    figure_element = self._create_figure_element(region, page_num, fig_idx)
                    figures.append(figure_element)
        
        return figures
    
    def _group_graphic_elements(self, rects: List[Dict], curves: List[Dict]) -> List[Dict[str, Any]]:
        """Group rectangles and curves into potential figure regions."""
        all_elements = []
        
        # Add rectangles
        for rect in rects:
            all_elements.append({
                'type': 'rect',
                'bbox': (rect['x0'], rect['top'], rect['x1'], rect['bottom']),
                'element': rect
            })
        
        # Add curves
        for curve in curves:
            all_elements.append({
                'type': 'curve',
                'bbox': (curve['x0'], curve['top'], curve['x1'], curve['bottom']),
                'element': curve
            })
        
        # Simple grouping: elements that are close together
        groups = []
        for element in all_elements:
            added_to_group = False
            for group in groups:
                if self._elements_are_close(element, group):
                    group['elements'].append(element)
                    group['bbox'] = self._expand_bbox(group['bbox'], element['bbox'])
                    added_to_group = True
                    break
            
            if not added_to_group:
                groups.append({
                    'elements': [element],
                    'bbox': element['bbox']
                })
        
        return groups
    
    def _elements_are_close(self, element: Dict, group: Dict, threshold: float = 50.0) -> bool:
        """Check if an element is close enough to a group to be included."""
        elem_bbox = element['bbox']
        group_bbox = group['bbox']
        
        # Calculate distance between bounding boxes
        elem_center_x = (elem_bbox[0] + elem_bbox[2]) / 2
        elem_center_y = (elem_bbox[1] + elem_bbox[3]) / 2
        group_center_x = (group_bbox[0] + group_bbox[2]) / 2
        group_center_y = (group_bbox[1] + group_bbox[3]) / 2
        
        distance = ((elem_center_x - group_center_x) ** 2 + (elem_center_y - group_center_y) ** 2) ** 0.5
        
        return distance < threshold
    
    def _expand_bbox(self, bbox1: Tuple[float, float, float, float], 
                    bbox2: Tuple[float, float, float, float]) -> Tuple[float, float, float, float]:
        """Expand bbox1 to include bbox2."""
        return (
            min(bbox1[0], bbox2[0]),  # x0
            min(bbox1[1], bbox2[1]),  # top
            max(bbox1[2], bbox2[2]),  # x1
            max(bbox1[3], bbox2[3])   # bottom
        )
    
    def _is_significant_figure_region(self, region: Dict[str, Any], page_width: float, page_height: float) -> bool:
        """Check if a region is significant enough to be considered a figure."""
        bbox = region['bbox']
        width = bbox[2] - bbox[0]
        height = bbox[3] - bbox[1]
        
        # Minimum size requirements
        min_width = page_width * 0.1  # At least 10% of page width
        min_height = page_height * 0.05  # At least 5% of page height
        
        return width >= min_width and height >= min_height and len(region['elements']) > 1
    
    def _create_figure_element(self, region: Dict[str, Any], page_num: int, fig_idx: int) -> VisualElement:
        """Create a VisualElement for a detected figure region."""
        bbox = region['bbox']
        position = BoundingBox(
            x=bbox[0],
            y=bbox[1],
            width=bbox[2] - bbox[0],
            height=bbox[3] - bbox[1]
        )
        
        content = {
            'figure_type': 'graphic_region',
            'element_count': len(region['elements']),
            'elements': [elem['type'] for elem in region['elements']],
            'description': f'Graphic region with {len(region["elements"])} elements'
        }
        
        return VisualElement(
            id=f"page_{page_num}_figure_{fig_idx}",
            type=VisualElementType.IMAGE,
            position=position,
            content=content,
            relationships=[]
        )
    
    def _create_diagram_element(self, lines: List[Dict], page_num: int) -> Optional[VisualElement]:
        """Create a VisualElement for line-based diagrams."""
        if len(lines) < 3:  # Need at least a few lines to be considered a diagram
            return None
        
        # Calculate bounding box of all lines
        x_coords = []
        y_coords = []
        
        for line in lines:
            x_coords.extend([line['x0'], line['x1']])
            y_coords.extend([line['top'], line['bottom']])
        
        if not x_coords or not y_coords:
            return None
        
        position = BoundingBox(
            x=min(x_coords),
            y=min(y_coords),
            width=max(x_coords) - min(x_coords),
            height=max(y_coords) - min(y_coords)
        )
        
        content = {
            'diagram_type': 'line_diagram',
            'line_count': len(lines),
            'description': f'Diagram with {len(lines)} lines'
        }
        
        return VisualElement(
            id=f"page_{page_num}_diagram",
            type=VisualElementType.SHAPE,
            position=position,
            content=content,
            relationships=[]
        )
    
    def _convert_to_images(self, file_path: str) -> List[Image.Image]:
        """Convert PDF pages to images using pdf2image."""
        try:
            # Convert PDF to images (limit to first 10 pages to avoid memory issues)
            images = convert_from_path(file_path, first_page=1, last_page=10)
            return images
        except Exception as e:
            # If conversion fails, return empty list
            print(f"Warning: Failed to convert PDF to images: {e}")
            return []
    
    def _create_page_image_element(self, page_image: Image.Image, page_num: int) -> VisualElement:
        """Create a VisualElement for a page image."""
        # Get image dimensions
        width, height = page_image.size
        
        position = BoundingBox(
            x=0.0,
            y=0.0,
            width=float(width),
            height=float(height)
        )
        
        content = {
            'image_type': 'page_image',
            'format': 'PIL_Image',
            'dimensions': (width, height),
            'page_number': page_num + 1,
            'description': f'Page {page_num + 1} as image for OCR/visual analysis'
        }
        
        return VisualElement(
            id=f"page_{page_num}_image",
            type=VisualElementType.IMAGE,
            position=position,
            content=content,
            relationships=[]
        )