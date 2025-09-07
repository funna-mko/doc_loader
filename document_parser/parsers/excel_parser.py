"""Excel document parser implementation."""

import uuid
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from pathlib import Path

import openpyxl
from openpyxl.workbook import Workbook
from openpyxl.worksheet.worksheet import Worksheet
from openpyxl.drawing.image import Image as OpenpyxlImage
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.cell.cell import MergedCell

from .interface import BaseDocumentParser
from ..models.document import (
    ParsedDocument, DocumentMetadata, DocumentFormat, 
    DocumentStructure, TextContent, VisualElement, VisualElementType,
    BoundingBox, TextFormatting, SemanticRole
)


class ExcelParser(BaseDocumentParser):
    """Parser for Excel documents (.xlsx, .xls, .xlsm)."""
    
    def get_supported_formats(self) -> List[str]:
        """Get supported Excel file formats."""
        return ['.xlsx', '.xls', '.xlsm']
    
    def parse(self, file_path: str) -> ParsedDocument:
        """
        Parse Excel document and extract content including cells, images, charts, and text boxes.
        
        Args:
            file_path: Path to the Excel file to parse
            
        Returns:
            ParsedDocument containing all extracted content and metadata
            
        Raises:
            FileNotFoundError: If the file doesn't exist
            ValueError: If the file format is not supported
            RuntimeError: If parsing fails
        """
        self._validate_file_exists(file_path)
        
        if not self.validate_format(file_path):
            raise ValueError(f"Unsupported file format for Excel parser: {file_path}")
        
        try:
            # Load the workbook
            workbook = openpyxl.load_workbook(file_path, data_only=False)
            
            # Extract metadata
            metadata = self._extract_metadata(file_path, workbook)
            
            # Extract content from all worksheets
            text_content = []
            visual_elements = []
            sections = []
            
            for sheet_name in workbook.sheetnames:
                worksheet = workbook[sheet_name]
                
                # Extract text content from cells
                sheet_text_content = self._extract_text_content(worksheet, sheet_name)
                text_content.extend(sheet_text_content)
                
                # Extract visual elements (images, charts, text boxes)
                sheet_visual_elements = self._extract_visual_elements(worksheet, sheet_name)
                visual_elements.extend(sheet_visual_elements)
                
                # Extract tables and merged cell structures
                table_elements = self._extract_table_structures(worksheet, sheet_name)
                visual_elements.extend(table_elements)
                
                # Create section for this worksheet
                sections.append({
                    'name': sheet_name,
                    'type': 'worksheet',
                    'text_elements': len(sheet_text_content),
                    'visual_elements': len(sheet_visual_elements) + len(table_elements)
                })
            
            # Create document structure
            structure = DocumentStructure(
                sections=sections,
                hierarchy={'worksheets': workbook.sheetnames},
                page_count=len(workbook.sheetnames)
            )
            
            return ParsedDocument(
                metadata=metadata,
                text_content=text_content,
                visual_elements=visual_elements,
                structure=structure
            )
            
        except Exception as e:
            raise RuntimeError(f"Failed to parse Excel file {file_path}: {str(e)}") from e
    
    def _extract_metadata(self, file_path: str, workbook: Workbook) -> DocumentMetadata:
        """Extract metadata from Excel file and workbook properties."""
        file_path_obj = Path(file_path)
        
        # Get file system metadata
        stat = file_path_obj.stat()
        
        # Extract workbook properties if available
        props = workbook.properties
        author = props.creator if props and props.creator else None
        version = props.version if props and props.version else None
        created_date = props.created if props and props.created else datetime.fromtimestamp(stat.st_ctime)
        modified_date = props.modified if props and props.modified else datetime.fromtimestamp(stat.st_mtime)
        
        return DocumentMetadata(
            file_name=file_path_obj.name,
            format=DocumentFormat.EXCEL,
            file_size=stat.st_size,
            created_date=created_date,
            modified_date=modified_date,
            author=author,
            version=version
        )
    
    def _extract_text_content(self, worksheet: Worksheet, sheet_name: str) -> List[TextContent]:
        """Extract text content from worksheet cells."""
        text_content = []
        
        # Get the used range of the worksheet
        if worksheet.max_row == 1 and worksheet.max_column == 1:
            # Empty worksheet
            return text_content
        
        for row in worksheet.iter_rows(min_row=1, max_row=worksheet.max_row,
                                     min_col=1, max_col=worksheet.max_column):
            for cell in row:
                if cell.value is not None and not isinstance(cell, MergedCell):
                    # Extract text content
                    text_value = str(cell.value).strip()
                    if text_value:
                        # Get cell formatting
                        formatting = self._extract_cell_formatting(cell)
                        
                        # Determine semantic role based on formatting and position
                        semantic_role = self._determine_semantic_role(cell, formatting)
                        
                        # Calculate position (approximate)
                        position = BoundingBox(
                            x=float(cell.column - 1) * 64,  # Approximate column width
                            y=float(cell.row - 1) * 20,     # Approximate row height
                            width=64.0,
                            height=20.0
                        )
                        
                        text_content.append(TextContent(
                            id=f"{sheet_name}_cell_{cell.coordinate}",
                            text=text_value,
                            formatting=formatting,
                            position=position,
                            semantic_role=semantic_role
                        ))
        
        return text_content
    
    def _extract_cell_formatting(self, cell) -> TextFormatting:
        """Extract formatting information from a cell."""
        font = cell.font
        
        return TextFormatting(
            font_name=font.name if font else None,
            font_size=font.size if font else None,
            is_bold=font.bold if font and font.bold else False,
            is_italic=font.italic if font and font.italic else False,
            color=font.color.rgb if font and font.color and hasattr(font.color, 'rgb') else None
        )
    
    def _determine_semantic_role(self, cell, formatting: TextFormatting) -> SemanticRole:
        """Determine the semantic role of a cell based on its content and formatting."""
        # Check if it's likely a title (bold, larger font, in top rows)
        if formatting.is_bold and cell.row <= 3:
            return SemanticRole.TITLE
        
        # Check if it's a heading (bold, not in first few rows)
        if formatting.is_bold:
            return SemanticRole.HEADING
        
        # Check if it's likely a label (first column, bold or specific formatting)
        if cell.column == 1 and formatting.is_bold:
            return SemanticRole.LABEL
        
        # Default to body text
        return SemanticRole.BODY
    
    def _extract_visual_elements(self, worksheet: Worksheet, sheet_name: str) -> List[VisualElement]:
        """Extract visual elements like images, charts, and text boxes from worksheet."""
        visual_elements = []
        
        # Extract images
        if hasattr(worksheet, '_images'):
            for idx, image in enumerate(worksheet._images):
                visual_elements.append(self._create_image_element(image, sheet_name, idx))
        
        # Extract charts
        if hasattr(worksheet, '_charts'):
            for idx, chart in enumerate(worksheet._charts):
                visual_elements.append(self._create_chart_element(chart, sheet_name, idx))
        
        # Enhanced extraction of drawing objects (text boxes, shapes, etc.)
        drawing_elements = self._extract_drawing_objects(worksheet, sheet_name)
        visual_elements.extend(drawing_elements)
        
        return visual_elements
    
    def _create_image_element(self, image: OpenpyxlImage, sheet_name: str, idx: int) -> VisualElement:
        """Create a VisualElement for an image."""
        # Get image position and size
        position = BoundingBox(
            x=float(getattr(image.anchor, 'col', 0)) * 64,
            y=float(getattr(image.anchor, 'row', 0)) * 20,
            width=float(getattr(image, 'width', 100)),
            height=float(getattr(image, 'height', 100))
        )
        
        # Extract image content information
        content = {
            'format': getattr(image, 'format', 'unknown'),
            'path': getattr(image, 'path', None),
            'description': getattr(image, 'description', ''),
            'size': (getattr(image, 'width', 0), getattr(image, 'height', 0))
        }
        
        return VisualElement(
            id=f"{sheet_name}_image_{idx}",
            type=VisualElementType.IMAGE,
            position=position,
            content=content,
            relationships=[]
        )
    
    def _create_chart_element(self, chart: Any, sheet_name: str, idx: int) -> VisualElement:
        """Create a VisualElement for a chart with enhanced analysis."""
        # Get chart position and size from anchor
        anchor = getattr(chart, 'anchor', None)
        if anchor:
            try:
                # Extract position from anchor object - handle different anchor types
                from_marker = getattr(anchor, '_from', None)
                to_marker = getattr(anchor, 'to', None)
                
                if from_marker:
                    from_col = getattr(from_marker, 'col', 0)
                    from_row = getattr(from_marker, 'row', 0)
                else:
                    from_col = from_row = 0
                
                if to_marker:
                    to_col = getattr(to_marker, 'col', from_col + 6)
                    to_row = getattr(to_marker, 'row', from_row + 15)
                else:
                    to_col = from_col + 6
                    to_row = from_row + 15
                
                position = BoundingBox(
                    x=float(from_col) * 64,
                    y=float(from_row) * 20,
                    width=float(to_col - from_col) * 64,
                    height=float(to_row - from_row) * 20
                )
            except Exception:
                # Fallback to default position if anchor parsing fails
                position = BoundingBox(x=0.0, y=0.0, width=400.0, height=300.0)
        else:
            # Default position if anchor is not available
            position = BoundingBox(x=0.0, y=0.0, width=400.0, height=300.0)
        
        # Extract enhanced chart content information
        chart_title = ""
        if hasattr(chart, 'title') and chart.title:
            title_obj = chart.title
            if hasattr(title_obj, 'tx') and title_obj.tx:
                if hasattr(title_obj.tx, 'rich') and title_obj.tx.rich:
                    # Extract text from rich text object
                    rich = title_obj.tx.rich
                    if hasattr(rich, 'p') and rich.p:
                        for paragraph in rich.p:
                            if hasattr(paragraph, 'r') and paragraph.r:
                                for run in paragraph.r:
                                    if hasattr(run, 't'):
                                        chart_title += run.t
        
        content = {
            'chart_type': chart.__class__.__name__,
            'title': chart_title or 'Untitled Chart',
            'series_count': len(getattr(chart, 'series', [])),
            'style': getattr(chart, 'style', None),
            'legend': self._extract_chart_legend(chart),
            'axes': self._extract_chart_axes(chart)
        }
        
        # Enhanced series data extraction
        if hasattr(chart, 'series') and chart.series:
            series_data = []
            for series_idx, series in enumerate(chart.series):
                series_info = {
                    'index': series_idx,
                    'title': self._extract_series_title(series),
                    'values_range': str(getattr(series, 'val', '')),
                    'categories_range': str(getattr(series, 'cat', '')),
                    'data_points': self._extract_series_data_points(series)
                }
                series_data.append(series_info)
            content['series_data'] = series_data
        
        # Find related text elements (captions, descriptions near the chart)
        related_elements = self._find_chart_related_text(chart, sheet_name, position)
        
        return VisualElement(
            id=f"{sheet_name}_chart_{idx}",
            type=VisualElementType.CHART,
            position=position,
            content=content,
            relationships=related_elements
        )
    
    def _create_shape_element(self, shape: Any, sheet_name: str, idx: str) -> VisualElement:
        """Create a VisualElement for a shape or text box."""
        # Determine element type
        element_type = VisualElementType.TEXTBOX if 'text' in str(type(shape)).lower() else VisualElementType.SHAPE
        
        # Get shape position (approximate)
        position = BoundingBox(
            x=0.0,  # Default position - would need more complex extraction
            y=0.0,
            width=100.0,
            height=50.0
        )
        
        # Extract shape content
        content = {
            'shape_type': str(type(shape).__name__),
            'text': getattr(shape, 'text', ''),
            'style': str(getattr(shape, 'style', ''))
        }
        
        return VisualElement(
            id=f"{sheet_name}_shape_{idx}",
            type=element_type,
            position=position,
            content=content,
            relationships=[]
        )
    
    def _extract_table_structures(self, worksheet: Worksheet, sheet_name: str) -> List[VisualElement]:
        """Extract table structures including merged cells and layout information."""
        table_elements = []
        
        # Enhanced merged cell analysis
        merged_ranges = list(worksheet.merged_cells.ranges)
        
        if merged_ranges:
            # Group merged cells by proximity to detect form-like structures
            merged_groups = self._group_merged_cells(merged_ranges)
            
            for group_idx, group in enumerate(merged_groups):
                if len(group) == 1:
                    # Single merged cell
                    merged_range = group[0]
                    element = self._create_single_merged_cell_element(merged_range, worksheet, sheet_name, group_idx)
                    table_elements.append(element)
                else:
                    # Group of merged cells - likely a form structure
                    element = self._create_merged_cell_group_element(group, worksheet, sheet_name, group_idx)
                    table_elements.append(element)
        
        # Extract table-like structures (contiguous data ranges)
        table_ranges = self._detect_table_ranges(worksheet)
        
        for idx, table_range in enumerate(table_ranges):
            element = self._create_data_table_element(table_range, worksheet, sheet_name, idx)
            table_elements.append(element)
        
        # Detect form-like structures (label-value pairs)
        form_structures = self._detect_form_structures(worksheet, sheet_name)
        table_elements.extend(form_structures)
        
        return table_elements
    
    def _detect_table_ranges(self, worksheet: Worksheet) -> List[Tuple[int, int, int, int]]:
        """Detect contiguous data ranges that form table-like structures."""
        table_ranges = []
        
        if worksheet.max_row <= 1 or worksheet.max_column <= 1:
            return table_ranges
        
        # Simple heuristic: look for rectangular regions with data
        # This is a basic implementation - could be enhanced with more sophisticated detection
        
        visited = set()
        
        for row in range(1, worksheet.max_row + 1):
            for col in range(1, worksheet.max_column + 1):
                if (row, col) in visited:
                    continue
                
                cell = worksheet.cell(row=row, column=col)
                if cell.value is not None:
                    # Found start of potential table, expand to find boundaries
                    table_range = self._expand_table_range(worksheet, row, col, visited)
                    if table_range and self._is_valid_table_range(table_range):
                        table_ranges.append(table_range)
        
        return table_ranges
    
    def _expand_table_range(self, worksheet: Worksheet, start_row: int, start_col: int, 
                          visited: set) -> Optional[Tuple[int, int, int, int]]:
        """Expand from a starting cell to find the full table range."""
        min_row = max_row = start_row
        min_col = max_col = start_col
        
        # Expand right to find table width
        col = start_col
        while col <= worksheet.max_column:
            cell = worksheet.cell(row=start_row, column=col)
            if cell.value is None:
                break
            max_col = col
            col += 1
        
        # Expand down to find table height
        row = start_row
        while row <= worksheet.max_row:
            # Check if this row has data in the table columns
            has_data = False
            for c in range(min_col, max_col + 1):
                cell = worksheet.cell(row=row, column=c)
                if cell.value is not None:
                    has_data = True
                    break
            
            if not has_data:
                break
            max_row = row
            row += 1
        
        # Mark cells as visited
        for r in range(min_row, max_row + 1):
            for c in range(min_col, max_col + 1):
                visited.add((r, c))
        
        return (min_row, min_col, max_row, max_col)
    
    def _is_valid_table_range(self, table_range: Tuple[int, int, int, int]) -> bool:
        """Check if a range represents a valid table (minimum size requirements)."""
        min_row, min_col, max_row, max_col = table_range
        
        # Require at least 2x2 for a table
        rows = max_row - min_row + 1
        cols = max_col - min_col + 1
        
        return rows >= 2 and cols >= 2
    
    def _has_table_headers(self, worksheet: Worksheet, min_row: int, min_col: int, max_col: int) -> bool:
        """Check if the first row of a table appears to contain headers."""
        # Simple heuristic: check if first row cells are formatted differently (bold) or contain text
        for col in range(min_col, max_col + 1):
            cell = worksheet.cell(row=min_row, column=col)
            if cell.font and cell.font.bold:
                return True
            if cell.value and isinstance(cell.value, str) and not cell.value.isdigit():
                return True
        
        return False
    
    def _extract_chart_legend(self, chart: Any) -> Dict[str, Any]:
        """Extract legend information from chart."""
        legend_info = {
            'has_legend': False,
            'position': None,
            'entries': []
        }
        
        if hasattr(chart, 'legend') and chart.legend:
            legend_info['has_legend'] = True
            legend = chart.legend
            if hasattr(legend, 'position'):
                legend_info['position'] = str(legend.position)
        
        return legend_info
    
    def _extract_chart_axes(self, chart: Any) -> Dict[str, Any]:
        """Extract axes information from chart."""
        axes_info = {
            'x_axis': {'title': '', 'type': ''},
            'y_axis': {'title': '', 'type': ''}
        }
        
        # Extract X-axis information
        if hasattr(chart, 'x_axis') and chart.x_axis:
            x_axis = chart.x_axis
            if hasattr(x_axis, 'title') and x_axis.title:
                axes_info['x_axis']['title'] = str(x_axis.title)
            axes_info['x_axis']['type'] = x_axis.__class__.__name__
        
        # Extract Y-axis information
        if hasattr(chart, 'y_axis') and chart.y_axis:
            y_axis = chart.y_axis
            if hasattr(y_axis, 'title') and y_axis.title:
                axes_info['y_axis']['title'] = str(y_axis.title)
            axes_info['y_axis']['type'] = y_axis.__class__.__name__
        
        return axes_info
    
    def _extract_series_title(self, series: Any) -> str:
        """Extract title from a chart series."""
        if hasattr(series, 'title') and series.title:
            title_obj = series.title
            if hasattr(title_obj, 'strRef') and title_obj.strRef:
                return str(title_obj.strRef)
            elif hasattr(title_obj, 'v') and title_obj.v:
                return str(title_obj.v)
        return f"Series {getattr(series, 'idx', 'Unknown')}"
    
    def _extract_series_data_points(self, series: Any) -> List[Dict[str, Any]]:
        """Extract data points from a chart series."""
        data_points = []
        
        try:
            # Try to extract values from the series
            if hasattr(series, 'val') and series.val:
                val_obj = series.val
                if hasattr(val_obj, 'numRef') and val_obj.numRef:
                    num_ref = val_obj.numRef
                    if hasattr(num_ref, 'f'):
                        # Safely extract cache count
                        cache_count = 0
                        if hasattr(num_ref, 'numCache') and num_ref.numCache:
                            num_cache = num_ref.numCache
                            if hasattr(num_cache, 'pt') and num_cache.pt:
                                cache_count = len(num_cache.pt)
                        
                        data_points.append({
                            'type': 'range_reference',
                            'formula': str(num_ref.f),
                            'cache_count': cache_count
                        })
        except Exception:
            # If extraction fails, return empty list
            pass
        
        return data_points
    
    def _find_chart_related_text(self, chart: Any, sheet_name: str, chart_position: BoundingBox) -> List[str]:
        """Find text elements that are related to the chart (captions, descriptions)."""
        # This is a placeholder for more sophisticated relationship detection
        # In a full implementation, this would analyze nearby text elements
        # and determine if they are captions or descriptions for the chart
        related_elements = []
        
        # For now, we'll return an empty list but the structure is in place
        # for future enhancement with AI-based relationship detection
        
        return related_elements
    
    def _extract_drawing_objects(self, worksheet: Worksheet, sheet_name: str) -> List[VisualElement]:
        """Enhanced extraction of drawing objects including text boxes and shapes."""
        drawing_elements = []
        
        # Check for drawing objects in the worksheet
        if hasattr(worksheet, '_drawing') and worksheet._drawing:
            drawing = worksheet._drawing
            
            # Extract from drawing anchors and shapes
            if hasattr(drawing, 'anchors'):
                for idx, anchor in enumerate(drawing.anchors):
                    element = self._process_drawing_anchor(anchor, sheet_name, idx)
                    if element:
                        drawing_elements.append(element)
            
            # Also check for shapes directly
            if hasattr(drawing, '_shapes'):
                for idx, shape in enumerate(drawing._shapes):
                    element = self._create_enhanced_shape_element(shape, sheet_name, f"shape_{idx}")
                    if element:
                        drawing_elements.append(element)
        
        # Extract text boxes from worksheet comments (alternative location)
        if hasattr(worksheet, '_comments') and worksheet._comments:
            for idx, (cell_ref, comment) in enumerate(worksheet._comments.items()):
                element = self._create_comment_element(comment, cell_ref, sheet_name, idx)
                if element:
                    drawing_elements.append(element)
        
        return drawing_elements
    
    def _process_drawing_anchor(self, anchor: Any, sheet_name: str, idx: int) -> Optional[VisualElement]:
        """Process a drawing anchor to extract visual element information."""
        try:
            # Get position information from anchor
            position = self._extract_anchor_position(anchor)
            
            # Determine the type of drawing object
            if hasattr(anchor, 'pic') and anchor.pic:
                # This is an image
                return self._create_anchor_image_element(anchor.pic, position, sheet_name, idx)
            elif hasattr(anchor, 'sp') and anchor.sp:
                # This is a shape or text box
                return self._create_anchor_shape_element(anchor.sp, position, sheet_name, idx)
            elif hasattr(anchor, 'grpSp') and anchor.grpSp:
                # This is a group of shapes
                return self._create_group_shape_element(anchor.grpSp, position, sheet_name, idx)
            
        except Exception as e:
            # Log error but continue processing
            print(f"Warning: Failed to process drawing anchor {idx}: {e}")
        
        return None
    
    def _extract_anchor_position(self, anchor: Any) -> BoundingBox:
        """Extract position information from a drawing anchor."""
        # Default position
        position = BoundingBox(x=0.0, y=0.0, width=100.0, height=100.0)
        
        try:
            # Try to extract from two-cell anchor
            if hasattr(anchor, 'from_') and hasattr(anchor, 'to'):
                from_marker = anchor.from_
                to_marker = anchor.to
                
                from_col = getattr(from_marker, 'col', 0)
                from_row = getattr(from_marker, 'row', 0)
                to_col = getattr(to_marker, 'col', from_col + 1)
                to_row = getattr(to_marker, 'row', from_row + 1)
                
                position = BoundingBox(
                    x=float(from_col) * 64,
                    y=float(from_row) * 20,
                    width=float(to_col - from_col) * 64,
                    height=float(to_row - from_row) * 20
                )
            # Try to extract from one-cell anchor with extent
            elif hasattr(anchor, 'from_') and hasattr(anchor, 'ext'):
                from_marker = anchor.from_
                from_col = getattr(from_marker, 'col', 0)
                from_row = getattr(from_marker, 'row', 0)
                
                ext = anchor.ext
                width = getattr(ext, 'cx', 100) / 9525  # Convert EMU to approximate pixels
                height = getattr(ext, 'cy', 100) / 9525
                
                position = BoundingBox(
                    x=float(from_col) * 64,
                    y=float(from_row) * 20,
                    width=float(width),
                    height=float(height)
                )
        except Exception:
            # Use default position if extraction fails
            pass
        
        return position
    
    def _create_anchor_shape_element(self, shape: Any, position: BoundingBox, sheet_name: str, idx: int) -> VisualElement:
        """Create a VisualElement from an anchor shape object."""
        # Extract text content from shape
        text_content = ""
        if hasattr(shape, 'txBody') and shape.txBody:
            text_content = self._extract_shape_text(shape.txBody)
        
        # Determine if this is a text box or other shape
        element_type = VisualElementType.TEXTBOX if text_content else VisualElementType.SHAPE
        
        # Extract shape properties
        content = {
            'shape_type': getattr(shape, 'name', 'Unknown Shape'),
            'text': text_content,
            'has_text': bool(text_content),
            'style_info': self._extract_shape_style(shape)
        }
        
        return VisualElement(
            id=f"{sheet_name}_anchor_shape_{idx}",
            type=element_type,
            position=position,
            content=content,
            relationships=[]
        )
    
    def _extract_shape_text(self, text_body: Any) -> str:
        """Extract text content from a shape's text body."""
        text_content = ""
        
        try:
            if hasattr(text_body, 'p') and text_body.p:
                for paragraph in text_body.p:
                    if hasattr(paragraph, 'r') and paragraph.r:
                        for run in paragraph.r:
                            if hasattr(run, 't') and run.t:
                                text_content += run.t
                    # Add paragraph break
                    text_content += "\n"
        except Exception:
            pass
        
        return text_content.strip()
    
    def _extract_shape_style(self, shape: Any) -> Dict[str, Any]:
        """Extract style information from a shape."""
        style_info = {}
        
        try:
            if hasattr(shape, 'spPr') and shape.spPr:
                sp_pr = shape.spPr
                
                # Extract fill information
                if hasattr(sp_pr, 'solidFill'):
                    style_info['fill_type'] = 'solid'
                elif hasattr(sp_pr, 'gradFill'):
                    style_info['fill_type'] = 'gradient'
                elif hasattr(sp_pr, 'noFill'):
                    style_info['fill_type'] = 'none'
                
                # Extract line information
                if hasattr(sp_pr, 'ln') and sp_pr.ln:
                    style_info['has_border'] = True
                    if hasattr(sp_pr.ln, 'w'):
                        style_info['border_width'] = sp_pr.ln.w
        except Exception:
            pass
        
        return style_info
    
    def _create_anchor_image_element(self, pic: Any, position: BoundingBox, sheet_name: str, idx: int) -> VisualElement:
        """Create a VisualElement from an anchor picture object."""
        content = {
            'type': 'embedded_image',
            'description': getattr(pic, 'desc', ''),
            'name': getattr(pic, 'name', f'Image_{idx}')
        }
        
        # Try to extract image properties
        if hasattr(pic, 'blipFill') and pic.blipFill:
            blip_fill = pic.blipFill
            if hasattr(blip_fill, 'blip') and blip_fill.blip:
                content['embed_id'] = getattr(blip_fill.blip, 'embed', '')
        
        return VisualElement(
            id=f"{sheet_name}_anchor_image_{idx}",
            type=VisualElementType.IMAGE,
            position=position,
            content=content,
            relationships=[]
        )
    
    def _create_group_shape_element(self, group: Any, position: BoundingBox, sheet_name: str, idx: int) -> VisualElement:
        """Create a VisualElement from a group shape."""
        content = {
            'type': 'shape_group',
            'child_count': len(getattr(group, 'sp', [])) if hasattr(group, 'sp') else 0,
            'description': 'Group of shapes'
        }
        
        return VisualElement(
            id=f"{sheet_name}_group_{idx}",
            type=VisualElementType.SHAPE,
            position=position,
            content=content,
            relationships=[]
        )
    
    def _create_comment_element(self, comment: Any, cell_ref: str, sheet_name: str, idx: int) -> VisualElement:
        """Create a VisualElement from a worksheet comment."""
        # Extract comment text
        comment_text = str(comment.text) if hasattr(comment, 'text') else ""
        
        # Get approximate position based on cell reference
        try:
            from openpyxl.utils import coordinate_to_tuple
            row, col = coordinate_to_tuple(cell_ref)
            position = BoundingBox(
                x=float(col - 1) * 64,
                y=float(row - 1) * 20,
                width=200.0,  # Default comment width
                height=100.0   # Default comment height
            )
        except Exception:
            position = BoundingBox(x=0.0, y=0.0, width=200.0, height=100.0)
        
        content = {
            'type': 'comment',
            'text': comment_text,
            'cell_reference': cell_ref,
            'author': getattr(comment, 'author', 'Unknown')
        }
        
        return VisualElement(
            id=f"{sheet_name}_comment_{idx}",
            type=VisualElementType.TEXTBOX,
            position=position,
            content=content,
            relationships=[f"{sheet_name}_cell_{cell_ref}"]
        )
    
    def _create_enhanced_shape_element(self, shape: Any, sheet_name: str, idx: str) -> Optional[VisualElement]:
        """Create an enhanced VisualElement for a shape with better analysis."""
        try:
            # Determine element type based on shape properties
            element_type = VisualElementType.SHAPE
            text_content = ""
            
            # Try to extract text if it's a text box
            if hasattr(shape, 'text') and shape.text:
                text_content = str(shape.text)
                element_type = VisualElementType.TEXTBOX
            
            # Get shape position (approximate)
            position = BoundingBox(x=0.0, y=0.0, width=100.0, height=50.0)
            
            # Extract enhanced shape content
            content = {
                'shape_type': str(type(shape).__name__),
                'text': text_content,
                'has_text': bool(text_content),
                'properties': self._extract_shape_properties(shape)
            }
            
            return VisualElement(
                id=f"{sheet_name}_enhanced_shape_{idx}",
                type=element_type,
                position=position,
                content=content,
                relationships=[]
            )
        except Exception as e:
            print(f"Warning: Failed to create enhanced shape element: {e}")
            return None
    
    def _extract_shape_properties(self, shape: Any) -> Dict[str, Any]:
        """Extract detailed properties from a shape object."""
        properties = {}
        
        # Extract basic properties
        for attr in ['name', 'id', 'hidden', 'locked']:
            if hasattr(shape, attr):
                properties[attr] = getattr(shape, attr)
        
        return properties
    
    def _group_merged_cells(self, merged_ranges: List[Any]) -> List[List[Any]]:
        """Group merged cells by proximity to detect form-like structures."""
        if not merged_ranges:
            return []
        
        groups = []
        remaining_ranges = merged_ranges.copy()
        
        while remaining_ranges:
            current_group = [remaining_ranges.pop(0)]
            
            # Find nearby merged cells
            i = 0
            while i < len(remaining_ranges):
                current_range = remaining_ranges[i]
                is_nearby = False
                
                for group_range in current_group:
                    if self._are_ranges_nearby(group_range, current_range):
                        is_nearby = True
                        break
                
                if is_nearby:
                    current_group.append(remaining_ranges.pop(i))
                else:
                    i += 1
            
            groups.append(current_group)
        
        return groups
    
    def _are_ranges_nearby(self, range1: Any, range2: Any, max_distance: int = 3) -> bool:
        """Check if two merged cell ranges are nearby (within max_distance cells)."""
        bounds1 = range1.bounds
        bounds2 = range2.bounds
        
        # Check if ranges are within max_distance cells of each other
        col_distance = min(abs(bounds1[0] - bounds2[2]), abs(bounds2[0] - bounds1[2]))
        row_distance = min(abs(bounds1[1] - bounds2[3]), abs(bounds2[1] - bounds1[3]))
        
        return col_distance <= max_distance and row_distance <= max_distance
    
    def _create_single_merged_cell_element(self, merged_range: Any, worksheet: Worksheet, 
                                         sheet_name: str, idx: int) -> VisualElement:
        """Create a VisualElement for a single merged cell."""
        min_col, min_row, max_col, max_row = merged_range.bounds
        
        position = BoundingBox(
            x=float(min_col - 1) * 64,
            y=float(min_row - 1) * 20,
            width=float(max_col - min_col + 1) * 64,
            height=float(max_row - min_row + 1) * 20
        )
        
        # Get the value and formatting from the top-left cell
        top_left_cell = worksheet.cell(row=min_row, column=min_col)
        merged_value = str(top_left_cell.value) if top_left_cell.value is not None else ""
        formatting = self._extract_cell_formatting(top_left_cell)
        
        # Analyze the purpose of this merged cell
        cell_purpose = self._analyze_merged_cell_purpose(merged_value, formatting, min_row, min_col)
        
        content = {
            'type': 'merged_cells',
            'subtype': cell_purpose,
            'range': str(merged_range),
            'value': merged_value,
            'cell_count': (max_col - min_col + 1) * (max_row - min_row + 1),
            'dimensions': {
                'rows': max_row - min_row + 1,
                'columns': max_col - min_col + 1
            },
            'formatting': {
                'is_bold': formatting.is_bold,
                'font_size': formatting.font_size,
                'color': formatting.color
            },
            'layout_role': cell_purpose
        }
        
        return VisualElement(
            id=f"{sheet_name}_merged_{idx}",
            type=VisualElementType.TABLE,
            position=position,
            content=content,
            relationships=[]
        )
    
    def _create_merged_cell_group_element(self, group: List[Any], worksheet: Worksheet, 
                                        sheet_name: str, idx: int) -> VisualElement:
        """Create a VisualElement for a group of merged cells (form structure)."""
        # Calculate bounding box for the entire group
        all_bounds = [range_obj.bounds for range_obj in group]
        min_col = min(bounds[0] for bounds in all_bounds)
        min_row = min(bounds[1] for bounds in all_bounds)
        max_col = max(bounds[2] for bounds in all_bounds)
        max_row = max(bounds[3] for bounds in all_bounds)
        
        position = BoundingBox(
            x=float(min_col - 1) * 64,
            y=float(min_row - 1) * 20,
            width=float(max_col - min_col + 1) * 64,
            height=float(max_row - min_row + 1) * 20
        )
        
        # Extract information from each merged cell in the group
        group_cells = []
        for range_obj in group:
            r_min_col, r_min_row, r_max_col, r_max_row = range_obj.bounds
            cell = worksheet.cell(row=r_min_row, column=r_min_col)
            value = str(cell.value) if cell.value is not None else ""
            formatting = self._extract_cell_formatting(cell)
            
            group_cells.append({
                'range': str(range_obj),
                'value': value,
                'position': {'row': r_min_row, 'col': r_min_col},
                'dimensions': {
                    'rows': r_max_row - r_min_row + 1,
                    'columns': r_max_col - r_min_col + 1
                },
                'formatting': {
                    'is_bold': formatting.is_bold,
                    'font_size': formatting.font_size
                }
            })
        
        # Analyze the structure to determine if it's a form
        structure_type = self._analyze_group_structure(group_cells)
        
        content = {
            'type': 'merged_cell_group',
            'subtype': structure_type,
            'cell_count': len(group),
            'cells': group_cells,
            'overall_dimensions': {
                'rows': max_row - min_row + 1,
                'columns': max_col - min_col + 1
            },
            'layout_pattern': structure_type
        }
        
        return VisualElement(
            id=f"{sheet_name}_merged_group_{idx}",
            type=VisualElementType.TABLE,
            position=position,
            content=content,
            relationships=[]
        )
    
    def _analyze_merged_cell_purpose(self, value: str, formatting: TextFormatting, 
                                   row: int, col: int) -> str:
        """Analyze the purpose of a merged cell based on content and position."""
        # Check if it's likely a title (top rows, bold, larger font)
        if row <= 3 and formatting.is_bold:
            return 'title'
        
        # Check if it's likely a section header
        if formatting.is_bold and value:
            return 'section_header'
        
        # Check if it's likely a label (contains text, not just numbers)
        if value and not value.replace('.', '').replace(',', '').isdigit():
            return 'label'
        
        # Check if it's likely a data field (contains data)
        if value:
            return 'data_field'
        
        # Default to layout element
        return 'layout_element'
    
    def _analyze_group_structure(self, group_cells: List[Dict[str, Any]]) -> str:
        """Analyze the structure of a group of merged cells."""
        if len(group_cells) < 2:
            return 'single_element'
        
        # Check for form-like patterns (alternating labels and values)
        has_labels = any(cell['formatting']['is_bold'] for cell in group_cells)
        has_values = any(not cell['formatting']['is_bold'] and cell['value'] for cell in group_cells)
        
        if has_labels and has_values:
            return 'form_structure'
        
        # Check for header structure (multiple bold cells)
        bold_count = sum(1 for cell in group_cells if cell['formatting']['is_bold'])
        if bold_count > len(group_cells) * 0.7:
            return 'header_structure'
        
        # Check for table structure
        rows = set(cell['position']['row'] for cell in group_cells)
        cols = set(cell['position']['col'] for cell in group_cells)
        
        if len(rows) > 1 and len(cols) > 1:
            return 'table_structure'
        
        return 'layout_group'
    
    def _create_data_table_element(self, table_range: Tuple[int, int, int, int], 
                                 worksheet: Worksheet, sheet_name: str, idx: int) -> VisualElement:
        """Create an enhanced VisualElement for a data table."""
        min_row, min_col, max_row, max_col = table_range
        
        position = BoundingBox(
            x=float(min_col - 1) * 64,
            y=float(min_row - 1) * 20,
            width=float(max_col - min_col + 1) * 64,
            height=float(max_row - min_row + 1) * 20
        )
        
        # Extract enhanced table data with formatting
        table_data = []
        cell_formatting = []
        
        for row in range(min_row, max_row + 1):
            row_data = []
            row_formatting = []
            for col in range(min_col, max_col + 1):
                cell = worksheet.cell(row=row, column=col)
                cell_value = str(cell.value) if cell.value is not None else ""
                formatting = self._extract_cell_formatting(cell)
                
                row_data.append(cell_value)
                row_formatting.append({
                    'is_bold': formatting.is_bold,
                    'is_italic': formatting.is_italic,
                    'font_size': formatting.font_size
                })
            
            table_data.append(row_data)
            cell_formatting.append(row_formatting)
        
        # Analyze table structure
        has_headers = self._has_table_headers(worksheet, min_row, min_col, max_col)
        table_type = self._classify_table_type(table_data, cell_formatting, has_headers)
        
        content = {
            'type': 'data_table',
            'subtype': table_type,
            'range': f"{get_column_letter(min_col)}{min_row}:{get_column_letter(max_col)}{max_row}",
            'data': table_data,
            'formatting': cell_formatting,
            'dimensions': {
                'rows': max_row - min_row + 1,
                'columns': max_col - min_col + 1
            },
            'has_headers': has_headers,
            'structure_analysis': {
                'table_type': table_type,
                'data_types': self._analyze_column_data_types(table_data, has_headers),
                'empty_cells': self._count_empty_cells(table_data)
            }
        }
        
        return VisualElement(
            id=f"{sheet_name}_table_{idx}",
            type=VisualElementType.TABLE,
            position=position,
            content=content,
            relationships=[]
        )
    
    def _classify_table_type(self, table_data: List[List[str]], 
                           cell_formatting: List[List[Dict[str, Any]]], 
                           has_headers: bool) -> str:
        """Classify the type of table based on its structure and content."""
        if not table_data:
            return 'empty'
        
        rows = len(table_data)
        cols = len(table_data[0]) if table_data else 0
        
        # Check for form-like structure (2 columns, labels and values)
        if cols == 2 and rows > 2:
            # Check if first column contains labels (text) and second contains values
            first_col_text = sum(1 for row in table_data if row[0] and not row[0].replace('.', '').isdigit())
            if first_col_text > rows * 0.7:
                return 'form_table'
        
        # Check for data grid
        if has_headers and rows > 3 and cols > 2:
            return 'data_grid'
        
        # Check for summary table (small, mixed content)
        if rows <= 5 and cols <= 5:
            return 'summary_table'
        
        # Check for list structure (single column or row)
        if cols == 1 or rows == 1:
            return 'list_structure'
        
        return 'general_table'
    
    def _analyze_column_data_types(self, table_data: List[List[str]], has_headers: bool) -> List[str]:
        """Analyze the data types in each column."""
        if not table_data:
            return []
        
        cols = len(table_data[0]) if table_data else 0
        data_types = []
        
        start_row = 1 if has_headers else 0
        
        for col in range(cols):
            col_values = [table_data[row][col] for row in range(start_row, len(table_data)) 
                         if col < len(table_data[row]) and table_data[row][col]]
            
            if not col_values:
                data_types.append('empty')
                continue
            
            # Check if all values are numeric
            numeric_count = sum(1 for val in col_values if val.replace('.', '').replace(',', '').replace('-', '').isdigit())
            
            if numeric_count == len(col_values):
                data_types.append('numeric')
            elif numeric_count > len(col_values) * 0.8:
                data_types.append('mostly_numeric')
            else:
                data_types.append('text')
        
        return data_types
    
    def _count_empty_cells(self, table_data: List[List[str]]) -> int:
        """Count empty cells in the table."""
        empty_count = 0
        for row in table_data:
            for cell in row:
                if not cell or cell.strip() == '':
                    empty_count += 1
        return empty_count
    
    def _detect_form_structures(self, worksheet: Worksheet, sheet_name: str) -> List[VisualElement]:
        """Detect form-like structures in the worksheet (label-value pairs)."""
        form_elements = []
        
        # Look for patterns where cells in adjacent columns form label-value pairs
        if worksheet.max_row <= 1 or worksheet.max_column <= 1:
            return form_elements
        
        # Scan for potential form structures
        for start_row in range(1, worksheet.max_row - 1):
            for start_col in range(1, worksheet.max_column):
                form_structure = self._analyze_potential_form(worksheet, start_row, start_col)
                if form_structure:
                    element = self._create_form_structure_element(form_structure, sheet_name, len(form_elements))
                    form_elements.append(element)
        
        return form_elements
    
    def _analyze_potential_form(self, worksheet: Worksheet, start_row: int, start_col: int) -> Optional[Dict[str, Any]]:
        """Analyze if a region contains a form-like structure."""
        # Look for a pattern of label-value pairs
        pairs = []
        current_row = start_row
        
        while current_row <= worksheet.max_row and len(pairs) < 10:  # Limit to prevent infinite loops
            label_cell = worksheet.cell(row=current_row, column=start_col)
            value_cell = worksheet.cell(row=current_row, column=start_col + 1) if start_col + 1 <= worksheet.max_column else None
            
            # Check if this looks like a label-value pair
            if (label_cell.value and 
                isinstance(label_cell.value, str) and 
                not label_cell.value.replace('.', '').isdigit() and
                value_cell and value_cell.value is not None):
                
                pairs.append({
                    'label': str(label_cell.value),
                    'value': str(value_cell.value),
                    'label_position': {'row': current_row, 'col': start_col},
                    'value_position': {'row': current_row, 'col': start_col + 1},
                    'label_formatting': self._extract_cell_formatting(label_cell),
                    'value_formatting': self._extract_cell_formatting(value_cell)
                })
            else:
                # Break if we don't find a valid pair
                break
            
            current_row += 1
        
        # Return form structure if we found at least 3 pairs
        if len(pairs) >= 3:
            return {
                'start_position': {'row': start_row, 'col': start_col},
                'end_position': {'row': current_row - 1, 'col': start_col + 1},
                'pairs': pairs,
                'pair_count': len(pairs)
            }
        
        return None
    
    def _create_form_structure_element(self, form_structure: Dict[str, Any], 
                                     sheet_name: str, idx: int) -> VisualElement:
        """Create a VisualElement for a detected form structure."""
        start_pos = form_structure['start_position']
        end_pos = form_structure['end_position']
        
        position = BoundingBox(
            x=float(start_pos['col'] - 1) * 64,
            y=float(start_pos['row'] - 1) * 20,
            width=float(end_pos['col'] - start_pos['col'] + 1) * 64,
            height=float(end_pos['row'] - start_pos['row'] + 1) * 20
        )
        
        content = {
            'type': 'form_structure',
            'subtype': 'label_value_pairs',
            'pair_count': form_structure['pair_count'],
            'pairs': form_structure['pairs'],
            'dimensions': {
                'rows': end_pos['row'] - start_pos['row'] + 1,
                'columns': end_pos['col'] - start_pos['col'] + 1
            },
            'layout_analysis': {
                'structure_type': 'form',
                'organization': 'vertical_pairs'
            }
        }
        
        return VisualElement(
            id=f"{sheet_name}_form_{idx}",
            type=VisualElementType.TABLE,
            position=position,
            content=content,
            relationships=[]
        )