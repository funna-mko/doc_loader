"""Semantic information extractor that combines NLP and text analysis."""

from typing import List, Dict, Any, Optional
import logging
from dataclasses import dataclass

from ..models.document import ParsedDocument, TextContent, VisualElement
from ..models.analysis import SemanticInfo, ElementCorrelation
from ..models.config import ExtractionConfig, FieldDefinition
from .nlp_pipeline import NLPPipeline
from .text_analyzer import TextAnalyzer
from .element_correlator import ElementCorrelator


logger = logging.getLogger(__name__)


@dataclass
class SemanticExtractionConfig:
    """Configuration for semantic extraction."""
    confidence_threshold: float = 0.7
    enable_visual_correlation: bool = True
    enable_advanced_nlp: bool = True
    max_processing_time: float = 300.0  # 5 minutes


class SemanticExtractor:
    """Main semantic information extractor combining multiple analysis methods."""
    
    def __init__(self, config: Optional[SemanticExtractionConfig] = None):
        """Initialize the semantic extractor.
        
        Args:
            config: Configuration for semantic extraction
        """
        self.config = config or SemanticExtractionConfig()
        self.nlp_pipeline = NLPPipeline()
        self.text_analyzer = TextAnalyzer()
        self.element_correlator = ElementCorrelator()
    
    def extract_semantic_info(
        self, 
        parsed_document: ParsedDocument, 
        extraction_config: ExtractionConfig
    ) -> SemanticInfo:
        """Extract semantic information from a parsed document.
        
        Enhanced implementation for Requirements 2.2, 2.3, 2.4, and 4.2:
        - Document title identification and extraction (2.2)
        - Functional overview extraction (2.3) 
        - Parameter list extraction (2.4)
        - Document purpose and summary extraction (4.2)
        
        Args:
            parsed_document: The parsed document to analyze
            extraction_config: Configuration specifying what to extract
            
        Returns:
            Extracted semantic information
        """
        logger.info(f"Starting enhanced semantic extraction for document: {parsed_document.metadata.file_name}")
        
        # Extract semantic information using enhanced text analyzer
        semantic_info = self.text_analyzer.extract_semantic_information(
            parsed_document.text_content
        )
        
        # Apply extraction configuration filters
        filtered_info = self._apply_extraction_config(semantic_info, extraction_config)
        
        # Always generate summary if we have extracted components but no summary was generated
        if (filtered_info.document_summary is None and 
            (filtered_info.document_title or filtered_info.document_purpose or 
             filtered_info.functional_overview or filtered_info.parameters)):
            
            filtered_info.document_summary = self.text_analyzer.generate_document_summary(
                title=filtered_info.document_title,
                purpose=filtered_info.document_purpose,
                functional_overview=filtered_info.functional_overview,
                parameters=filtered_info.parameters,
                text_content=parsed_document.text_content
            )
        
        # Enhance with visual element correlation if enabled
        if self.config.enable_visual_correlation and parsed_document.visual_elements:
            correlations = self.correlate_elements(
                parsed_document.text_content,
                parsed_document.visual_elements
            )
            filtered_info.custom_fields["element_correlations"] = correlations
        
        # Add confidence scores for extracted information
        confidence_scores = self._calculate_confidence_scores(filtered_info, parsed_document)
        filtered_info.custom_fields["confidence_scores"] = confidence_scores
        
        # Add processing metadata with enhanced information
        filtered_info.custom_fields["processing_metadata"] = {
            "nlp_enabled": self.config.enable_advanced_nlp,
            "visual_correlation_enabled": self.config.enable_visual_correlation,
            "confidence_threshold": extraction_config.confidence_threshold,
            "extraction_methods_used": self._get_extraction_methods_used(filtered_info),
            "document_complexity": self.text_analyzer.analyze_document_structure(parsed_document.text_content)
        }
        
        logger.info(f"Enhanced semantic extraction completed successfully. "
                   f"Extracted: title={bool(filtered_info.document_title)}, "
                   f"purpose={bool(filtered_info.document_purpose)}, "
                   f"functions={len(filtered_info.functional_overview) if filtered_info.functional_overview else 0}, "
                   f"parameters={len(filtered_info.parameters) if filtered_info.parameters else 0}")
        
        return filtered_info
    
    def correlate_elements(
        self, 
        text_content: List[TextContent], 
        visual_elements: List[VisualElement]
    ) -> List[ElementCorrelation]:
        """Correlate text elements with visual elements.
        
        Enhanced implementation for task 4.3:
        - テキストと視覚的要素の関係性分析
        - 図表とキャプション・説明文の対応付け
        - 参照関係の特定（「図1参照」など）
        
        Args:
            text_content: List of text content elements
            visual_elements: List of visual elements
            
        Returns:
            List of element correlations
        """
        return self.element_correlator.correlate_elements(text_content, visual_elements)
    
    def _apply_extraction_config(
        self, 
        semantic_info: SemanticInfo, 
        extraction_config: ExtractionConfig
    ) -> SemanticInfo:
        """Apply extraction configuration to filter semantic information.
        
        Args:
            semantic_info: Raw semantic information
            extraction_config: Configuration specifying what to extract
            
        Returns:
            Filtered semantic information
        """
        # Create a new SemanticInfo with only requested fields
        filtered_info = SemanticInfo()
        
        # Check which fields are requested in the extraction config
        target_fields = {field.name.lower(): field for field in extraction_config.target_fields}
        
        # Map common field names to semantic info attributes
        field_mapping = {
            "document_title": "document_title",
            "title": "document_title",
            "document_purpose": "document_purpose", 
            "purpose": "document_purpose",
            "document_summary": "document_summary",
            "summary": "document_summary",
            "要約": "document_summary",
            "functional_overview": "functional_overview",
            "functions": "functional_overview",
            "機能": "functional_overview",
            "parameters": "parameters",
            "parameter_list": "parameters",
            "設定": "parameters"
        }
        
        # Check if summary is explicitly requested
        summary_requested = any(field_name in ["document_summary", "summary", "要約"] 
                              for field_name in target_fields.keys())
        
        # Copy requested fields
        for field_name, field_config in target_fields.items():
            if field_name in field_mapping:
                attr_name = field_mapping[field_name]
                value = getattr(semantic_info, attr_name)
                if value is not None:
                    setattr(filtered_info, attr_name, value)
            else:
                # Handle custom fields
                if field_name in semantic_info.custom_fields:
                    filtered_info.custom_fields[field_name] = semantic_info.custom_fields[field_name]
        
        # If no specific fields requested, return all
        if not target_fields:
            return semantic_info
        
        # Only copy summary if it exists and we have substantial content (3+ fields)
        # This ensures summary is included in comprehensive extractions but filtered in targeted ones
        if (not summary_requested and semantic_info.document_summary and 
            sum(1 for attr in ["document_title", "document_purpose", "functional_overview", "parameters"]
                if getattr(filtered_info, attr) is not None) >= 3):
            filtered_info.document_summary = semantic_info.document_summary
        
        return filtered_info
    

    
    def analyze_document_complexity(self, parsed_document: ParsedDocument) -> Dict[str, Any]:
        """Analyze the complexity of a document.
        
        Args:
            parsed_document: The parsed document to analyze
            
        Returns:
            Document complexity analysis
        """
        # Get structure analysis from text analyzer
        structure_analysis = self.text_analyzer.analyze_document_structure(
            parsed_document.text_content
        )
        
        # Add visual complexity metrics
        visual_complexity = {
            "total_visual_elements": len(parsed_document.visual_elements),
            "visual_element_types": {},
            "text_to_visual_ratio": 0.0
        }
        
        # Count visual element types
        for element in parsed_document.visual_elements:
            element_type = element.type.value
            visual_complexity["visual_element_types"][element_type] = (
                visual_complexity["visual_element_types"].get(element_type, 0) + 1
            )
        
        # Calculate text to visual ratio
        if parsed_document.visual_elements:
            visual_complexity["text_to_visual_ratio"] = (
                len(parsed_document.text_content) / len(parsed_document.visual_elements)
            )
        
        # Combine analyses
        complexity_analysis = {
            "structure": structure_analysis,
            "visual": visual_complexity,
            "overall_complexity_score": self._calculate_overall_complexity(
                structure_analysis, visual_complexity
            )
        }
        
        return complexity_analysis
    
    def _calculate_overall_complexity(
        self, 
        structure_analysis: Dict[str, Any], 
        visual_complexity: Dict[str, Any]
    ) -> float:
        """Calculate overall document complexity score.
        
        Args:
            structure_analysis: Text structure analysis
            visual_complexity: Visual complexity analysis
            
        Returns:
            Overall complexity score (0.0 to 1.0)
        """
        # Weight different factors
        text_complexity = structure_analysis.get("complexity_score", 0.0) * 0.4
        visual_factor = min(1.0, visual_complexity["total_visual_elements"] / 10) * 0.3
        structure_factor = (1.0 - structure_analysis.get("readability_score", 1.0)) * 0.3
        
        overall_score = text_complexity + visual_factor + structure_factor
        return round(min(1.0, overall_score), 2)
    
    def _calculate_confidence_scores(
        self, 
        semantic_info: SemanticInfo, 
        parsed_document: ParsedDocument
    ) -> Dict[str, float]:
        """Calculate confidence scores for extracted semantic information.
        
        Args:
            semantic_info: Extracted semantic information
            parsed_document: Original parsed document
            
        Returns:
            Dictionary of confidence scores for each field
        """
        confidence_scores = {}
        
        # Title confidence based on formatting and position
        if semantic_info.document_title:
            title_confidence = 0.7  # Base confidence
            
            # Check if title appears in early elements with good formatting
            for i, element in enumerate(parsed_document.text_content[:3]):
                if semantic_info.document_title in element.text:
                    if element.formatting.is_bold:
                        title_confidence += 0.2
                    if element.formatting.font_size and element.formatting.font_size > 16:
                        title_confidence += 0.1
                    if i == 0:  # First element
                        title_confidence += 0.1
                    break
            
            confidence_scores["document_title"] = min(1.0, title_confidence)
        
        # Purpose confidence based on pattern matching and position
        if semantic_info.document_purpose:
            purpose_confidence = 0.6  # Base confidence
            
            # Check for explicit purpose keywords
            purpose_keywords = ["目的", "概要", "purpose", "objective", "overview"]
            for element in parsed_document.text_content:
                if semantic_info.document_purpose in element.text:
                    if any(keyword in element.text.lower() for keyword in purpose_keywords):
                        purpose_confidence += 0.3
                    break
            
            confidence_scores["document_purpose"] = min(1.0, purpose_confidence)
        
        # Functional overview confidence based on keyword density
        if semantic_info.functional_overview:
            function_keywords = ["機能", "function", "処理", "操作", "動作"]
            total_functions = len(semantic_info.functional_overview)
            
            # Count how many functions contain function keywords
            keyword_matches = sum(
                1 for func in semantic_info.functional_overview
                if any(keyword in func.lower() for keyword in function_keywords)
            )
            
            function_confidence = 0.5 + (keyword_matches / total_functions) * 0.4
            confidence_scores["functional_overview"] = min(1.0, function_confidence)
        
        # Parameters confidence based on structure and completeness
        if semantic_info.parameters:
            param_confidence = 0.6  # Base confidence
            
            # Check parameter completeness
            complete_params = sum(
                1 for param in semantic_info.parameters
                if param.name and param.description and len(param.description) > 10
            )
            
            if semantic_info.parameters:
                completeness_ratio = complete_params / len(semantic_info.parameters)
                param_confidence += completeness_ratio * 0.3
            
            confidence_scores["parameters"] = min(1.0, param_confidence)
        
        # Summary confidence based on component availability
        if semantic_info.document_summary:
            summary_confidence = 0.5
            
            # Increase confidence based on available components
            if semantic_info.document_title:
                summary_confidence += 0.15
            if semantic_info.document_purpose:
                summary_confidence += 0.15
            if semantic_info.functional_overview:
                summary_confidence += 0.1
            if semantic_info.parameters:
                summary_confidence += 0.1
            
            confidence_scores["document_summary"] = min(1.0, summary_confidence)
        
        return confidence_scores
    
    def _get_extraction_methods_used(self, semantic_info: SemanticInfo) -> List[str]:
        """Get list of extraction methods that were successfully used.
        
        Args:
            semantic_info: Extracted semantic information
            
        Returns:
            List of extraction method names
        """
        methods_used = []
        
        if semantic_info.document_title:
            methods_used.append("title_extraction")
        
        if semantic_info.document_purpose:
            methods_used.append("purpose_extraction")
        
        if semantic_info.functional_overview:
            methods_used.append("functional_overview_extraction")
        
        if semantic_info.parameters:
            methods_used.append("parameter_extraction")
        
        if semantic_info.document_summary:
            methods_used.append("summary_generation")
        
        if self.config.enable_visual_correlation:
            methods_used.append("visual_correlation")
        
        if self.config.enable_advanced_nlp:
            methods_used.append("advanced_nlp")
        
        return methods_used