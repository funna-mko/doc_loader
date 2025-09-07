"""Data models for analysis results and AI processing."""

from datetime import datetime
from typing import List, Dict, Any, Optional, TYPE_CHECKING
from dataclasses import dataclass
from enum import Enum

if TYPE_CHECKING:
    from .document import BoundingBox


class ImageAnalysisType(Enum):
    """Types of image analysis results."""
    SCREENSHOT = "screenshot"
    DIAGRAM = "diagram"
    CHART = "chart"
    FLOWCHART = "flowchart"


class ErrorType(Enum):
    """Types of processing errors."""
    FORMAT = "FORMAT"
    CONFIG = "CONFIG"
    CONTENT = "CONTENT"
    PROCESSING = "PROCESSING"
    OUTPUT = "OUTPUT"


@dataclass
class DetectedElement:
    """Element detected in visual analysis."""
    id: str
    type: str
    position: 'BoundingBox'
    confidence: float
    properties: Dict[str, Any]


@dataclass
class ElementRelationship:
    """Relationship between visual elements."""
    source_id: str
    target_id: str
    relationship_type: str
    confidence: float


@dataclass
class OCRResult:
    """Result from OCR processing."""
    text: str
    position: 'BoundingBox'
    confidence: float
    language: Optional[str] = None


@dataclass
class ImageAnalysis:
    """Analysis result for images."""
    type: ImageAnalysisType
    elements: List[DetectedElement]
    relationships: List[ElementRelationship]
    extracted_text: List[OCRResult]
    confidence: float


@dataclass
class ChartAnalysis:
    """Analysis result for charts and graphs."""
    chart_type: str
    data_series: List[Dict[str, Any]]
    axes_info: Dict[str, Any]
    title: Optional[str] = None
    confidence: float = 0.0


@dataclass
class FlowchartAnalysis:
    """Analysis result for flowcharts."""
    nodes: List[Dict[str, Any]]
    connections: List[Dict[str, Any]]
    process_flow: List[str]
    confidence: float


@dataclass
class TableAnalysis:
    """Analysis result for tables."""
    headers: List[str]
    rows: List[List[str]]
    merged_cells: List[Dict[str, Any]]
    structure: Dict[str, Any]
    confidence: float


@dataclass
class ElementReference:
    """Reference to source element for traceability."""
    element_id: str
    element_type: str
    position: 'BoundingBox'
    source_document: str


@dataclass
class ParameterInfo:
    """Parameter information extracted from documents."""
    name: str
    type: str
    description: str
    default_value: Optional[Any] = None
    constraints: Optional[List[str]] = None
    source: Optional[ElementReference] = None


@dataclass
class SemanticInfo:
    """Semantic information extracted by AI processing."""
    document_title: Optional[str] = None
    document_purpose: Optional[str] = None
    document_summary: Optional[str] = None
    functional_overview: Optional[List[str]] = None
    parameters: Optional[List[ParameterInfo]] = None
    custom_fields: Dict[str, Any] = None

    def __post_init__(self):
        if self.custom_fields is None:
            self.custom_fields = {}


@dataclass
class ElementCorrelation:
    """Correlation between text and visual elements."""
    text_element_id: str
    visual_element_id: str
    correlation_type: str
    confidence: float
    description: Optional[str] = None


@dataclass
class ConfidenceScore:
    """Confidence score for extracted information."""
    field_name: str
    score: float
    method: str
    details: Dict[str, Any]


@dataclass
class ProcessingMetadata:
    """Metadata about the processing operation."""
    processing_time: float
    methods_used: List[str]
    ai_models_used: List[str]
    processing_stages: List[str]
    timestamp: datetime
    version: str


@dataclass
class DocumentInfo:
    """Basic document information for output."""
    file_name: str
    format: str
    size: int
    processed_at: datetime
    processing_version: str


@dataclass
class FormattedOutput:
    """Final formatted output structure."""
    document_info: DocumentInfo
    extracted_data: Dict[str, Any]
    metadata: ProcessingMetadata
    confidence: List[ConfidenceScore]


@dataclass
class ErrorDetails:
    """Detailed error information."""
    file_name: str
    processing_stage: str
    failed_fields: Optional[List[str]] = None
    diagnostic_info: Dict[str, Any] = None

    def __post_init__(self):
        if self.diagnostic_info is None:
            self.diagnostic_info = {}


@dataclass
class ErrorResponse:
    """Error response structure."""
    error_code: str
    error_type: ErrorType
    message: str
    details: ErrorDetails
    suggestions: List[str]
    partial_results: Optional[FormattedOutput] = None


@dataclass
class ValidationResult:
    """Result of output validation."""
    is_valid: bool
    errors: List[str]
    warnings: List[str]
    missing_required_fields: List[str]