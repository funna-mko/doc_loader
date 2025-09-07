"""Core data models for parsed documents."""

from datetime import datetime
from typing import List, Dict, Any, Optional, Union
from dataclasses import dataclass
from enum import Enum


class DocumentFormat(Enum):
    """Supported document formats."""
    EXCEL = "excel"
    WORD = "word"
    PDF = "pdf"


class VisualElementType(Enum):
    """Types of visual elements in documents."""
    IMAGE = "image"
    CHART = "chart"
    TABLE = "table"
    SHAPE = "shape"
    TEXTBOX = "textbox"


class SemanticRole(Enum):
    """Semantic roles for text content."""
    TITLE = "title"
    HEADING = "heading"
    BODY = "body"
    CAPTION = "caption"
    LABEL = "label"


@dataclass
class BoundingBox:
    """Position and size information for elements."""
    x: float
    y: float
    width: float
    height: float


@dataclass
class DocumentMetadata:
    """Basic metadata about the document."""
    file_name: str
    format: DocumentFormat
    file_size: int
    created_date: Optional[datetime] = None
    modified_date: Optional[datetime] = None
    author: Optional[str] = None
    version: Optional[str] = None


@dataclass
class TextFormatting:
    """Text formatting information."""
    font_name: Optional[str] = None
    font_size: Optional[float] = None
    is_bold: bool = False
    is_italic: bool = False
    color: Optional[str] = None


@dataclass
class TextContent:
    """Text element in the document."""
    id: str
    text: str
    formatting: TextFormatting
    position: BoundingBox
    semantic_role: SemanticRole


@dataclass
class VisualElement:
    """Visual element in the document."""
    id: str
    type: VisualElementType
    position: BoundingBox
    content: Any
    relationships: List[str]  # IDs of related elements


@dataclass
class DocumentStructure:
    """Logical structure of the document."""
    sections: List[Dict[str, Any]]
    hierarchy: Dict[str, Any]
    page_count: int


@dataclass
class ParsedDocument:
    """Complete parsed document structure."""
    metadata: DocumentMetadata
    text_content: List[TextContent]
    visual_elements: List[VisualElement]
    structure: DocumentStructure