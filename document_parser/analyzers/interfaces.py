"""Interfaces for visual analysis and AI processing components."""

from abc import ABC, abstractmethod
from typing import List, Protocol
from ..models.document import ParsedDocument, VisualElement, TextContent
from ..models.analysis import (
    ImageAnalysis, ChartAnalysis, FlowchartAnalysis, TableAnalysis,
    SemanticInfo, ElementCorrelation
)
from ..models.config import ExtractionConfig


class IVisualAnalyzer(Protocol):
    """Interface for visual element analysis."""
    
    def analyze_images(self, images: List[dict]) -> List[ImageAnalysis]:
        """
        Analyze images and extract visual information.
        
        Args:
            images: List of image data dictionaries
            
        Returns:
            List of image analysis results
        """
        ...
    
    def analyze_charts(self, charts: List[dict]) -> List[ChartAnalysis]:
        """
        Analyze charts and graphs to extract data and structure.
        
        Args:
            charts: List of chart data dictionaries
            
        Returns:
            List of chart analysis results
        """
        ...
    
    def analyze_flowcharts(self, flowcharts: List[dict]) -> List[FlowchartAnalysis]:
        """
        Analyze flowcharts and process diagrams.
        
        Args:
            flowcharts: List of flowchart data dictionaries
            
        Returns:
            List of flowchart analysis results
        """
        ...
    
    def analyze_tables(self, tables: List[dict]) -> List[TableAnalysis]:
        """
        Analyze table structures and extract data.
        
        Args:
            tables: List of table data dictionaries
            
        Returns:
            List of table analysis results
        """
        ...


class IAIProcessor(Protocol):
    """Interface for AI-powered semantic processing."""
    
    def extract_semantic_info(
        self, 
        content: ParsedDocument, 
        config: ExtractionConfig
    ) -> SemanticInfo:
        """
        Extract semantic information from parsed document content.
        
        Args:
            content: Parsed document data
            config: Extraction configuration
            
        Returns:
            Extracted semantic information
        """
        ...
    
    def correlate_elements(
        self,
        text_content: List[TextContent],
        visual_elements: List[VisualElement]
    ) -> List[ElementCorrelation]:
        """
        Analyze relationships between text and visual elements.
        
        Args:
            text_content: List of text elements
            visual_elements: List of visual elements
            
        Returns:
            List of element correlations
        """
        ...


class BaseVisualAnalyzer(ABC):
    """Abstract base class for visual analyzers."""
    
    @abstractmethod
    def analyze_images(self, images: List[dict]) -> List[ImageAnalysis]:
        """Analyze images and extract visual information."""
        pass
    
    @abstractmethod
    def analyze_charts(self, charts: List[dict]) -> List[ChartAnalysis]:
        """Analyze charts and graphs."""
        pass
    
    @abstractmethod
    def analyze_flowcharts(self, flowcharts: List[dict]) -> List[FlowchartAnalysis]:
        """Analyze flowcharts and process diagrams."""
        pass
    
    @abstractmethod
    def analyze_tables(self, tables: List[dict]) -> List[TableAnalysis]:
        """Analyze table structures."""
        pass


class BaseAIProcessor(ABC):
    """Abstract base class for AI processors."""
    
    @abstractmethod
    def extract_semantic_info(
        self, 
        content: ParsedDocument, 
        config: ExtractionConfig
    ) -> SemanticInfo:
        """Extract semantic information from document content."""
        pass
    
    @abstractmethod
    def correlate_elements(
        self,
        text_content: List[TextContent],
        visual_elements: List[VisualElement]
    ) -> List[ElementCorrelation]:
        """Correlate text and visual elements."""
        pass