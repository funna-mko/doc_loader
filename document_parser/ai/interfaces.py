"""AI processing interfaces and protocols."""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Protocol
from ..models.document import ParsedDocument, TextContent, VisualElement
from ..models.analysis import SemanticInfo, ElementCorrelation
from ..models.config import ExtractionConfig


class IAIProcessor(Protocol):
    """Interface for AI processing engine that combines NLP and visual analysis."""
    
    def extract_semantic_info(
        self,
        content: ParsedDocument,
        config: ExtractionConfig
    ) -> SemanticInfo:
        """Extract semantic information from parsed document content.
        
        Args:
            content: Parsed document data
            config: Extraction configuration specifying target fields and thresholds
            
        Returns:
            Extracted semantic information
        """
        ...
    
    def correlate_elements(
        self,
        text_content: List[TextContent],
        visual_elements: List[VisualElement]
    ) -> List[ElementCorrelation]:
        """Analyze relationships between text and visual elements.
        
        Args:
            text_content: List of text content elements
            visual_elements: List of visual elements
            
        Returns:
            List of element correlations with confidence scores
        """
        ...


class INLPProcessor(Protocol):
    """Interface for natural language processing components."""
    
    def analyze_text_structure(self, text_content: List[TextContent]) -> Dict[str, List[TextContent]]:
        """Analyze document structure and classify text elements."""
        ...
    
    def extract_keywords(self, text_content: List[TextContent]) -> List[Dict[str, Any]]:
        """Extract keywords and key phrases from text content."""
        ...
    
    def classify_content_semantically(self, structured_content: Dict[str, List[TextContent]]) -> Dict[str, Any]:
        """Perform semantic classification of document content."""
        ...


class ISemanticExtractor(Protocol):
    """Interface for semantic information extraction."""
    
    def extract_semantic_info(
        self, 
        parsed_document: ParsedDocument, 
        extraction_config: ExtractionConfig
    ) -> SemanticInfo:
        """Extract semantic information from a parsed document."""
        ...
    
    def analyze_document_complexity(self, parsed_document: ParsedDocument) -> Dict[str, Any]:
        """Analyze the complexity of a document."""
        ...


class IElementCorrelator(Protocol):
    """Interface for element correlation analysis."""
    
    def correlate_elements(
        self,
        text_content: List[TextContent],
        visual_elements: List[VisualElement]
    ) -> List[ElementCorrelation]:
        """Correlate text elements with visual elements."""
        ...
    
    def analyze_correlation_patterns(
        self,
        correlations: List[ElementCorrelation]
    ) -> Dict[str, Any]:
        """Analyze patterns in the correlations for insights."""
        ...