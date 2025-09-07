"""Main AI processing engine that integrates all AI components."""

import logging
import time
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

from ..models.document import ParsedDocument, TextContent, VisualElement
from ..models.analysis import SemanticInfo, ElementCorrelation
from ..models.config import ExtractionConfig
from .interfaces import IAIProcessor
from .nlp_pipeline import NLPPipeline, NLPConfig
from .semantic_extractor import SemanticExtractor, SemanticExtractionConfig
from .element_correlator import ElementCorrelator


logger = logging.getLogger(__name__)


@dataclass
class AIProcessingConfig:
    """Configuration for the AI processing engine."""
    nlp_config: Optional[NLPConfig] = None
    semantic_config: Optional[SemanticExtractionConfig] = None
    enable_element_correlation: bool = True
    enable_advanced_nlp: bool = True
    max_processing_time: float = 300.0  # 5 minutes
    confidence_threshold: float = 0.5


class AIProcessingEngine:
    """
    Main AI processing engine that integrates NLP, semantic extraction, and element correlation.
    
    This class implements the IAIProcessor interface and serves as the central coordinator
    for all AI-powered document analysis tasks.
    """
    
    def __init__(self, config: Optional[AIProcessingConfig] = None):
        """Initialize the AI processing engine.
        
        Args:
            config: Configuration for the AI processing engine
        """
        self.config = config or AIProcessingConfig()
        
        # Initialize component configurations
        nlp_config = self.config.nlp_config or NLPConfig()
        semantic_config = self.config.semantic_config or SemanticExtractionConfig(
            confidence_threshold=self.config.confidence_threshold,
            enable_visual_correlation=self.config.enable_element_correlation,
            enable_advanced_nlp=self.config.enable_advanced_nlp,
            max_processing_time=self.config.max_processing_time
        )
        
        # Initialize AI components
        self.nlp_pipeline = NLPPipeline(nlp_config)
        self.semantic_extractor = SemanticExtractor(semantic_config)
        self.element_correlator = ElementCorrelator()
        
        logger.info("AI Processing Engine initialized with components: NLP, Semantic Extractor, Element Correlator")
    
    def extract_semantic_info(
        self,
        content: ParsedDocument,
        config: ExtractionConfig
    ) -> SemanticInfo:
        """
        Extract semantic information from parsed document content.
        
        This method implements the main AI processing workflow:
        1. NLP analysis of text structure and content
        2. Semantic information extraction based on configuration
        3. Element correlation analysis (if enabled)
        4. Confidence scoring and metadata generation
        
        Args:
            content: Parsed document data
            config: Extraction configuration specifying target fields and thresholds
            
        Returns:
            Extracted semantic information with confidence scores and metadata
        """
        start_time = time.time()
        logger.info(f"Starting AI semantic extraction for document: {content.metadata.file_name}")
        
        try:
            # Step 1: Advanced NLP processing if enabled
            nlp_results = None
            if self.config.enable_advanced_nlp:
                logger.info("Performing advanced NLP analysis")
                nlp_results = self.nlp_pipeline.process_document_text(content.text_content)
            
            # Step 2: Extract semantic information
            logger.info("Extracting semantic information")
            semantic_info = self.semantic_extractor.extract_semantic_info(content, config)
            
            # Step 3: Add NLP insights to semantic info if available
            if nlp_results:
                self._integrate_nlp_results(semantic_info, nlp_results)
            
            # Step 4: Element correlation analysis if enabled and visual elements exist
            if (self.config.enable_element_correlation and 
                content.visual_elements and 
                content.text_content):
                
                logger.info("Performing element correlation analysis")
                correlations = self.correlate_elements(content.text_content, content.visual_elements)
                
                # Add correlation results to semantic info
                semantic_info.custom_fields["element_correlations"] = correlations
                semantic_info.custom_fields["correlation_analysis"] = (
                    self.element_correlator.analyze_correlation_patterns(correlations)
                )
            
            # Step 5: Add processing metadata
            processing_time = time.time() - start_time
            semantic_info.custom_fields["ai_processing_metadata"] = {
                "processing_time_seconds": round(processing_time, 2),
                "nlp_enabled": self.config.enable_advanced_nlp,
                "element_correlation_enabled": self.config.enable_element_correlation,
                "confidence_threshold": config.confidence_threshold,
                "components_used": self._get_components_used(nlp_results, content.visual_elements)
            }
            
            logger.info(f"AI semantic extraction completed in {processing_time:.2f} seconds")
            return semantic_info
            
        except Exception as e:
            processing_time = time.time() - start_time
            logger.error(f"AI semantic extraction failed after {processing_time:.2f} seconds: {str(e)}")
            
            # Return partial results with error information
            error_info = SemanticInfo()
            error_info.custom_fields["processing_error"] = {
                "error_message": str(e),
                "error_type": type(e).__name__,
                "processing_time_seconds": round(processing_time, 2),
                "partial_results_available": False
            }
            
            raise
    
    def correlate_elements(
        self,
        text_content: List[TextContent],
        visual_elements: List[VisualElement]
    ) -> List[ElementCorrelation]:
        """
        Analyze relationships between text and visual elements.
        
        This method delegates to the element correlator component and provides
        additional processing and filtering based on the engine configuration.
        
        Args:
            text_content: List of text content elements
            visual_elements: List of visual elements
            
        Returns:
            List of element correlations with confidence scores
        """
        logger.info(f"Starting element correlation: {len(text_content)} text, {len(visual_elements)} visual elements")
        
        # Delegate to element correlator
        correlations = self.element_correlator.correlate_elements(text_content, visual_elements)
        
        # Filter by confidence threshold
        filtered_correlations = [
            corr for corr in correlations 
            if corr.confidence >= self.config.confidence_threshold
        ]
        
        logger.info(f"Element correlation completed: {len(filtered_correlations)} correlations above threshold")
        return filtered_correlations
    
    def analyze_document_comprehensively(
        self,
        content: ParsedDocument,
        config: ExtractionConfig
    ) -> Dict[str, Any]:
        """
        Perform comprehensive document analysis including all AI components.
        
        This method provides a complete analysis workflow that includes:
        - Semantic information extraction
        - Document complexity analysis
        - Element correlation analysis
        - NLP insights and classification
        
        Args:
            content: Parsed document data
            config: Extraction configuration
            
        Returns:
            Comprehensive analysis results
        """
        start_time = time.time()
        logger.info(f"Starting comprehensive document analysis: {content.metadata.file_name}")
        
        analysis_results = {}
        
        try:
            # Core semantic extraction
            semantic_info = self.extract_semantic_info(content, config)
            analysis_results["semantic_info"] = semantic_info
            
            # Document complexity analysis
            complexity_analysis = self.semantic_extractor.analyze_document_complexity(content)
            analysis_results["complexity_analysis"] = complexity_analysis
            
            # Advanced NLP analysis if enabled
            if self.config.enable_advanced_nlp:
                nlp_results = self.nlp_pipeline.process_document_text(content.text_content)
                analysis_results["nlp_analysis"] = nlp_results
            
            # Element correlation analysis if applicable
            if content.visual_elements and content.text_content:
                correlations = self.correlate_elements(content.text_content, content.visual_elements)
                correlation_patterns = self.element_correlator.analyze_correlation_patterns(correlations)
                
                analysis_results["element_correlations"] = correlations
                analysis_results["correlation_patterns"] = correlation_patterns
            
            # Processing summary
            processing_time = time.time() - start_time
            analysis_results["processing_summary"] = {
                "total_processing_time": round(processing_time, 2),
                "components_analyzed": len([k for k in analysis_results.keys() if k != "processing_summary"]),
                "success": True,
                "timestamp": time.time()
            }
            
            logger.info(f"Comprehensive analysis completed in {processing_time:.2f} seconds")
            return analysis_results
            
        except Exception as e:
            processing_time = time.time() - start_time
            logger.error(f"Comprehensive analysis failed after {processing_time:.2f} seconds: {str(e)}")
            
            analysis_results["processing_summary"] = {
                "total_processing_time": round(processing_time, 2),
                "success": False,
                "error": str(e),
                "error_type": type(e).__name__,
                "timestamp": time.time()
            }
            
            return analysis_results
    
    def _integrate_nlp_results(self, semantic_info: SemanticInfo, nlp_results: Dict[str, Any]) -> None:
        """Integrate NLP analysis results into semantic information.
        
        Args:
            semantic_info: Semantic information to enhance
            nlp_results: Results from NLP pipeline processing
        """
        # Add NLP insights to custom fields
        semantic_info.custom_fields["nlp_insights"] = {
            "document_type": nlp_results.get("semantic_classification", {}).get("document_type"),
            "main_topics": nlp_results.get("semantic_classification", {}).get("main_topics", []),
            "technical_terms": nlp_results.get("semantic_classification", {}).get("technical_terms", []),
            "keywords": nlp_results.get("keywords", [])[:10],  # Top 10 keywords
            "processing_stats": nlp_results.get("processing_stats", {})
        }
        
        # Enhance existing semantic info with NLP insights
        if not semantic_info.document_title and nlp_results.get("structured_content", {}).get("titles"):
            # Use first title from NLP analysis if no title was extracted
            titles = nlp_results["structured_content"]["titles"]
            if titles:
                semantic_info.document_title = titles[0].text.strip()
        
        # Enhance functional overview with NLP topics
        nlp_topics = nlp_results.get("semantic_classification", {}).get("main_topics", [])
        if nlp_topics and not semantic_info.functional_overview:
            semantic_info.functional_overview = nlp_topics[:5]  # Top 5 topics
    
    def _get_components_used(
        self, 
        nlp_results: Optional[Dict[str, Any]], 
        visual_elements: List[VisualElement]
    ) -> List[str]:
        """Get list of AI components that were used in processing.
        
        Args:
            nlp_results: NLP processing results (None if not used)
            visual_elements: Visual elements from document
            
        Returns:
            List of component names that were used
        """
        components = ["semantic_extractor"]
        
        if nlp_results:
            components.append("nlp_pipeline")
        
        if visual_elements and self.config.enable_element_correlation:
            components.append("element_correlator")
        
        return components
    
    def get_processing_capabilities(self) -> Dict[str, Any]:
        """Get information about the processing capabilities of this engine.
        
        Returns:
            Dictionary describing the engine's capabilities
        """
        return {
            "engine_version": "1.0.0",
            "components": {
                "nlp_pipeline": {
                    "enabled": self.config.enable_advanced_nlp,
                    "model": getattr(self.nlp_pipeline.config, 'model_name', 'unknown'),
                    "capabilities": ["text_structure_analysis", "keyword_extraction", "semantic_classification"]
                },
                "semantic_extractor": {
                    "enabled": True,
                    "capabilities": ["title_extraction", "purpose_extraction", "functional_overview", "parameter_extraction"]
                },
                "element_correlator": {
                    "enabled": self.config.enable_element_correlation,
                    "capabilities": ["explicit_references", "caption_associations", "spatial_proximity", "contextual_associations"]
                }
            },
            "configuration": {
                "confidence_threshold": self.config.confidence_threshold,
                "max_processing_time": self.config.max_processing_time,
                "enable_advanced_nlp": self.config.enable_advanced_nlp,
                "enable_element_correlation": self.config.enable_element_correlation
            },
            "supported_languages": ["en", "ja"],  # English and Japanese
            "supported_document_types": ["specification", "manual", "report", "design", "flowchart", "general"]
        }