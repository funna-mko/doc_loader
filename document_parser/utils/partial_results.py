"""
Partial results and fallback functionality for document parser library.

This module provides mechanisms to preserve partial extraction results when
processing fails, implement fallback strategies, and filter results based
on confidence scores.
"""

from typing import Dict, List, Any, Optional, Union, Tuple
from datetime import datetime
from dataclasses import dataclass, field
from enum import Enum

from ..models.analysis import (
    FormattedOutput, SemanticInfo, ConfidenceScore, ProcessingMetadata,
    DocumentInfo, ErrorType, ErrorResponse
)
from ..models.config import ExtractionConfig, FallbackStrategy
from .exceptions import ProcessingError, ExtractionError


class ProcessingStage(Enum):
    """Processing stages where partial results can be preserved."""
    PARSING = "parsing"
    VISUAL_ANALYSIS = "visual_analysis"
    TEXT_ANALYSIS = "text_analysis"
    AI_PROCESSING = "ai_processing"
    CORRELATION = "correlation"
    FORMATTING = "formatting"


class FallbackMethod(Enum):
    """Available fallback methods for different processing failures."""
    SIMPLE_TEXT_EXTRACTION = "simple_text_extraction"
    BASIC_OCR = "basic_ocr"
    RULE_BASED_EXTRACTION = "rule_based_extraction"
    TEMPLATE_MATCHING = "template_matching"
    STATISTICAL_ANALYSIS = "statistical_analysis"
    MANUAL_STRUCTURE_DETECTION = "manual_structure_detection"


@dataclass
class PartialResult:
    """Container for partial processing results."""
    stage: ProcessingStage
    data: Dict[str, Any]
    confidence: float
    timestamp: datetime
    method_used: str
    error_encountered: Optional[Exception] = None
    fallback_applied: bool = False
    fallback_method: Optional[FallbackMethod] = None


@dataclass
class ProcessingContext:
    """Context information for processing operations."""
    file_path: str
    config: ExtractionConfig
    current_stage: ProcessingStage
    partial_results: List[PartialResult] = field(default_factory=list)
    fallback_attempts: Dict[ProcessingStage, int] = field(default_factory=dict)
    processing_start_time: datetime = field(default_factory=datetime.now)


class PartialResultsManager:
    """
    Manages partial results preservation and fallback mechanisms.
    
    This class coordinates the preservation of partial results when processing
    fails, implements fallback strategies, and provides confidence-based filtering.
    """
    
    def __init__(self, min_confidence_threshold: float = 0.3):
        """
        Initialize the partial results manager.
        
        Args:
            min_confidence_threshold: Minimum confidence score to preserve results
        """
        self.min_confidence_threshold = min_confidence_threshold
        self.fallback_methods = {
            ProcessingStage.PARSING: [
                FallbackMethod.SIMPLE_TEXT_EXTRACTION,
                FallbackMethod.MANUAL_STRUCTURE_DETECTION
            ],
            ProcessingStage.VISUAL_ANALYSIS: [
                FallbackMethod.BASIC_OCR,
                FallbackMethod.TEMPLATE_MATCHING
            ],
            ProcessingStage.TEXT_ANALYSIS: [
                FallbackMethod.RULE_BASED_EXTRACTION,
                FallbackMethod.STATISTICAL_ANALYSIS
            ],
            ProcessingStage.AI_PROCESSING: [
                FallbackMethod.RULE_BASED_EXTRACTION,
                FallbackMethod.TEMPLATE_MATCHING
            ],
            ProcessingStage.CORRELATION: [
                FallbackMethod.STATISTICAL_ANALYSIS,
                FallbackMethod.RULE_BASED_EXTRACTION
            ]
        }
    
    def preserve_partial_result(
        self,
        context: ProcessingContext,
        stage: ProcessingStage,
        data: Dict[str, Any],
        confidence: float,
        method_used: str,
        error: Optional[Exception] = None
    ) -> PartialResult:
        """
        Preserve partial results from a processing stage.
        
        Args:
            context: Processing context
            stage: Current processing stage
            data: Partial data extracted
            confidence: Confidence score for the data
            method_used: Method that produced the data
            error: Error that occurred (if any)
            
        Returns:
            PartialResult object containing the preserved data
        """
        partial_result = PartialResult(
            stage=stage,
            data=data,
            confidence=confidence,
            timestamp=datetime.now(),
            method_used=method_used,
            error_encountered=error
        )
        
        context.partial_results.append(partial_result)
        return partial_result
    
    def apply_fallback(
        self,
        context: ProcessingContext,
        stage: ProcessingStage,
        error: Exception,
        input_data: Dict[str, Any]
    ) -> Optional[PartialResult]:
        """
        Apply fallback processing for a failed stage.
        
        Args:
            context: Processing context
            stage: Failed processing stage
            error: Error that caused the failure
            input_data: Input data for fallback processing
            
        Returns:
            PartialResult from fallback processing or None if all fallbacks fail
        """
        # Check if we've exceeded maximum fallback attempts
        max_attempts = 3
        current_attempts = context.fallback_attempts.get(stage, 0)
        
        if current_attempts >= max_attempts:
            return None
        
        # Get available fallback methods for this stage
        available_methods = self.fallback_methods.get(stage, [])
        
        if not available_methods or current_attempts >= len(available_methods):
            return None
        
        # Try the next fallback method
        fallback_method = available_methods[current_attempts]
        context.fallback_attempts[stage] = current_attempts + 1
        
        try:
            fallback_data = self._execute_fallback_method(
                fallback_method, stage, input_data, context
            )
            
            if fallback_data:
                # Calculate confidence for fallback result (generally lower)
                base_confidence = 0.4  # Base confidence for fallback methods
                confidence = min(base_confidence + (fallback_data.get('quality_score', 0) * 0.3), 0.8)
                
                partial_result = PartialResult(
                    stage=stage,
                    data=fallback_data,
                    confidence=confidence,
                    timestamp=datetime.now(),
                    method_used=f"fallback_{fallback_method.value}",
                    error_encountered=error,
                    fallback_applied=True,
                    fallback_method=fallback_method
                )
                
                context.partial_results.append(partial_result)
                return partial_result
        
        except Exception as fallback_error:
            # Fallback failed, try next method if available
            return self.apply_fallback(context, stage, fallback_error, input_data)
        
        return None
    
    def _execute_fallback_method(
        self,
        method: FallbackMethod,
        stage: ProcessingStage,
        input_data: Dict[str, Any],
        context: ProcessingContext
    ) -> Optional[Dict[str, Any]]:
        """
        Execute a specific fallback method.
        
        Args:
            method: Fallback method to execute
            stage: Processing stage
            input_data: Input data for processing
            context: Processing context
            
        Returns:
            Fallback processing results or None if failed
        """
        if method == FallbackMethod.SIMPLE_TEXT_EXTRACTION:
            return self._simple_text_extraction(input_data)
        
        elif method == FallbackMethod.BASIC_OCR:
            return self._basic_ocr_fallback(input_data)
        
        elif method == FallbackMethod.RULE_BASED_EXTRACTION:
            return self._rule_based_extraction(input_data, context.config)
        
        elif method == FallbackMethod.TEMPLATE_MATCHING:
            return self._template_matching_fallback(input_data)
        
        elif method == FallbackMethod.STATISTICAL_ANALYSIS:
            return self._statistical_analysis_fallback(input_data)
        
        elif method == FallbackMethod.MANUAL_STRUCTURE_DETECTION:
            return self._manual_structure_detection(input_data)
        
        return None
    
    def _simple_text_extraction(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Simple text extraction fallback."""
        result = {}
        
        # Extract any available text content
        if 'text_content' in input_data:
            text_content = input_data['text_content']
            if isinstance(text_content, list):
                all_text = ' '.join([item.get('text', '') for item in text_content if isinstance(item, dict)])
            else:
                all_text = str(text_content)
            
            result['extracted_text'] = all_text
            result['text_length'] = len(all_text)
            result['quality_score'] = min(len(all_text) / 1000, 1.0)  # Quality based on text length
        
        # Extract basic document structure if available
        if 'structure' in input_data:
            result['basic_structure'] = input_data['structure']
        
        return result if result else None
    
    def _basic_ocr_fallback(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Basic OCR processing fallback."""
        result = {}
        
        # Process visual elements with basic OCR
        if 'visual_elements' in input_data:
            visual_elements = input_data['visual_elements']
            ocr_results = []
            
            for element in visual_elements:
                if element.get('type') == 'image':
                    # Simulate basic OCR (in real implementation, would use pytesseract)
                    ocr_text = f"[OCR_TEXT_FROM_{element.get('id', 'unknown')}]"
                    ocr_results.append({
                        'element_id': element.get('id'),
                        'text': ocr_text,
                        'confidence': 0.5  # Basic OCR confidence
                    })
            
            result['ocr_results'] = ocr_results
            result['quality_score'] = 0.5 if ocr_results else 0.0
        
        return result if result else None
    
    def _rule_based_extraction(
        self, 
        input_data: Dict[str, Any], 
        config: ExtractionConfig
    ) -> Dict[str, Any]:
        """Rule-based extraction fallback."""
        result = {}
        
        # Extract information using simple rules and patterns
        if 'text_content' in input_data:
            text_content = input_data['text_content']
            if isinstance(text_content, list):
                all_text = ' '.join([item.get('text', '') for item in text_content if isinstance(item, dict)])
            else:
                all_text = str(text_content)
            
            # Apply simple extraction rules for each target field
            for field_def in config.target_fields:
                field_value = self._extract_with_rules(all_text, field_def)
                if field_value:
                    result[field_def.name] = field_value
            
            result['quality_score'] = 0.6 if result else 0.0
        
        return result if result else None
    
    def _extract_with_rules(self, text: str, field_def) -> Optional[str]:
        """Extract field value using simple rules."""
        import re
        
        text_lower = text.lower()
        field_name_lower = field_def.name.lower()
        
        # Simple pattern matching based on field name and hints
        patterns = []
        
        # Add patterns based on field name
        if 'title' in field_name_lower:
            patterns.extend([
                r'title[:\s]+([^\n]+)',
                r'タイトル[:\s]+([^\n]+)',
                r'^([^\n]{10,80})$'  # First substantial line as title
            ])
        
        elif 'purpose' in field_name_lower or '目的' in field_name_lower:
            patterns.extend([
                r'purpose[:\s]+([^\n]+)',
                r'目的[:\s]+([^\n]+)',
                r'objective[:\s]+([^\n]+)'
            ])
        
        elif 'summary' in field_name_lower or '要約' in field_name_lower:
            patterns.extend([
                r'summary[:\s]+([^\n]+)',
                r'要約[:\s]+([^\n]+)',
                r'overview[:\s]+([^\n]+)'
            ])
        
        # Add patterns from extraction hints
        for hint in field_def.extraction_hints:
            patterns.append(rf'{re.escape(hint)}[:\s]+([^\n]+)')
        
        # Try each pattern
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
            if match:
                return match.group(1).strip()
        
        return None
    
    def _template_matching_fallback(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Template matching fallback."""
        result = {}
        
        # Simple template matching based on document structure
        if 'structure' in input_data:
            structure = input_data['structure']
            
            # Detect common document templates
            if 'sections' in structure:
                sections = structure['sections']
                result['detected_template'] = 'sectioned_document'
                result['section_count'] = len(sections)
                result['quality_score'] = 0.5
            
            elif 'tables' in structure:
                tables = structure['tables']
                result['detected_template'] = 'tabular_document'
                result['table_count'] = len(tables)
                result['quality_score'] = 0.6
        
        return result if result else None
    
    def _statistical_analysis_fallback(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Statistical analysis fallback."""
        result = {}
        
        # Perform basic statistical analysis on content
        if 'text_content' in input_data:
            text_content = input_data['text_content']
            if isinstance(text_content, list):
                all_text = ' '.join([item.get('text', '') for item in text_content if isinstance(item, dict)])
            else:
                all_text = str(text_content)
            
            # Basic text statistics
            words = all_text.split()
            sentences = all_text.split('.')
            
            result['word_count'] = len(words)
            result['sentence_count'] = len(sentences)
            result['avg_word_length'] = sum(len(word) for word in words) / len(words) if words else 0
            result['text_complexity'] = len(set(words)) / len(words) if words else 0
            result['quality_score'] = 0.4
        
        return result if result else None
    
    def _manual_structure_detection(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Manual structure detection fallback."""
        result = {}
        
        # Detect document structure manually using heuristics
        if 'text_content' in input_data:
            text_content = input_data['text_content']
            
            # Detect headings, lists, and other structural elements
            structure_elements = []
            
            if isinstance(text_content, list):
                for item in text_content:
                    if isinstance(item, dict) and 'text' in item:
                        text = item['text']
                        # Simple heuristics for structure detection
                        if len(text) < 100 and text.isupper():
                            structure_elements.append({'type': 'heading', 'text': text})
                        elif text.strip().startswith(('•', '-', '*')):
                            structure_elements.append({'type': 'list_item', 'text': text})
                        elif text.strip().endswith(':'):
                            structure_elements.append({'type': 'label', 'text': text})
            
            result['structure_elements'] = structure_elements
            result['structure_count'] = len(structure_elements)
            result['quality_score'] = 0.5 if structure_elements else 0.2
        
        return result if result else None
    
    def filter_by_confidence(
        self,
        partial_results: List[PartialResult],
        min_confidence: Optional[float] = None
    ) -> List[PartialResult]:
        """
        Filter partial results based on confidence scores.
        
        Args:
            partial_results: List of partial results to filter
            min_confidence: Minimum confidence threshold (uses instance default if None)
            
        Returns:
            Filtered list of partial results
        """
        threshold = min_confidence or self.min_confidence_threshold
        return [result for result in partial_results if result.confidence >= threshold]
    
    def merge_partial_results(
        self,
        context: ProcessingContext,
        config: ExtractionConfig
    ) -> FormattedOutput:
        """
        Merge partial results into a final formatted output.
        
        Args:
            context: Processing context with partial results
            config: Extraction configuration
            
        Returns:
            FormattedOutput with merged partial results
        """
        # Filter results by confidence
        filtered_results = self.filter_by_confidence(context.partial_results)
        
        # Merge data from all partial results
        merged_data = {}
        confidence_scores = []
        methods_used = set()
        processing_stages = set()
        
        for result in filtered_results:
            # Merge data
            for key, value in result.data.items():
                if key not in merged_data or result.confidence > 0.5:
                    merged_data[key] = value
            
            # Track methods and stages
            methods_used.add(result.method_used)
            processing_stages.add(result.stage.value)
            
            # Create confidence scores for extracted fields
            for field_def in config.target_fields:
                if field_def.name in result.data:
                    confidence_scores.append(ConfidenceScore(
                        field_name=field_def.name,
                        score=result.confidence,
                        method=result.method_used,
                        details={
                            'stage': result.stage.value,
                            'fallback_applied': result.fallback_applied,
                            'fallback_method': result.fallback_method.value if result.fallback_method else None,
                            'timestamp': result.timestamp.isoformat()
                        }
                    ))
        
        # Create document info
        document_info = DocumentInfo(
            file_name=context.file_path,
            format="unknown",  # Will be determined by caller
            size=0,  # Will be determined by caller
            processed_at=datetime.now(),
            processing_version="1.0.0"
        )
        
        # Create processing metadata
        processing_time = (datetime.now() - context.processing_start_time).total_seconds()
        processing_metadata = ProcessingMetadata(
            processing_time=processing_time,
            methods_used=list(methods_used),
            ai_models_used=["fallback_processing"],
            processing_stages=list(processing_stages),
            timestamp=datetime.now(),
            version="1.0.0"
        )
        
        return FormattedOutput(
            document_info=document_info,
            extracted_data=merged_data,
            metadata=processing_metadata,
            confidence=confidence_scores
        )
    
    def should_continue_processing(
        self,
        context: ProcessingContext,
        current_stage: ProcessingStage,
        error: Exception
    ) -> bool:
        """
        Determine if processing should continue after an error.
        
        Args:
            context: Processing context
            current_stage: Current processing stage
            error: Error that occurred
            
        Returns:
            True if processing should continue with fallbacks
        """
        # Check fallback strategy from config
        fallback_strategy = context.config.fallback_strategy
        
        if fallback_strategy == FallbackStrategy.ERROR:
            return False
        
        elif fallback_strategy == FallbackStrategy.SKIP:
            return True  # Skip this stage and continue
        
        elif fallback_strategy == FallbackStrategy.PARTIAL:
            # Continue if we have partial results or fallback methods available
            has_partial_results = len(context.partial_results) > 0
            has_fallback_methods = current_stage in self.fallback_methods
            max_attempts = 3
            current_attempts = context.fallback_attempts.get(current_stage, 0)
            
            return has_partial_results or (has_fallback_methods and current_attempts < max_attempts)
        
        return False
    
    def create_partial_error_response(
        self,
        context: ProcessingContext,
        final_error: Exception,
        error_type: ErrorType,
        error_code: str,
        suggestions: List[str]
    ) -> ErrorResponse:
        """
        Create an error response that includes partial results.
        
        Args:
            context: Processing context
            final_error: Final error that stopped processing
            error_type: Type of error
            error_code: Specific error code
            suggestions: Suggested solutions
            
        Returns:
            ErrorResponse with partial results included
        """
        from .error_handler import ErrorDetails
        
        # Create partial output if we have any results
        partial_output = None
        if context.partial_results:
            try:
                partial_output = self.merge_partial_results(context, context.config)
            except Exception:
                # If merging fails, at least preserve the raw partial results
                pass
        
        error_details = ErrorDetails(
            file_name=context.file_path,
            processing_stage=context.current_stage.value,
            failed_fields=None,
            diagnostic_info={
                'partial_results_count': len(context.partial_results),
                'fallback_attempts': dict(context.fallback_attempts),
                'processing_duration': (datetime.now() - context.processing_start_time).total_seconds(),
                'stages_completed': list(set(result.stage.value for result in context.partial_results))
            }
        )
        
        return ErrorResponse(
            error_code=error_code,
            error_type=error_type,
            message=str(final_error),
            details=error_details,
            suggestions=suggestions,
            partial_results=partial_output
        )