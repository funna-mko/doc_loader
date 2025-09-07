"""JSON output formatter implementation."""

import json
from datetime import datetime
from typing import Dict, Any, List, Optional
from ..models.analysis import (
    SemanticInfo, FormattedOutput, ValidationResult, ConfidenceScore,
    ProcessingMetadata, DocumentInfo
)
from ..models.config import ExtractionConfig, FieldDefinition, FieldType
from .interfaces import BaseJSONFormatter


class JSONFormatter(BaseJSONFormatter):
    """Implementation of JSON output formatter."""
    
    def __init__(self, version: str = "1.0.0"):
        """Initialize the JSON formatter.
        
        Args:
            version: Version of the formatter for metadata
        """
        self.version = version
    
    def format(
        self, 
        semantic_info: SemanticInfo, 
        config: ExtractionConfig
    ) -> FormattedOutput:
        """
        Format semantic information into structured JSON output.
        
        Args:
            semantic_info: Extracted semantic information
            config: Extraction configuration
            
        Returns:
            Formatted output structure
        """
        # Extract data according to user-specified fields
        extracted_data = self._extract_user_fields(semantic_info, config)
        
        # Generate confidence scores for each field
        confidence_scores = self._generate_confidence_scores(
            extracted_data, semantic_info, config
        )
        
        # Create document info (placeholder - will be filled by caller)
        document_info = DocumentInfo(
            file_name="",  # To be filled by caller
            format="",     # To be filled by caller
            size=0,        # To be filled by caller
            processed_at=datetime.now(),
            processing_version=self.version
        )
        
        # Create processing metadata
        processing_metadata = ProcessingMetadata(
            processing_time=0.0,  # To be filled by caller
            methods_used=["semantic_extraction", "json_formatting"],
            ai_models_used=["nlp_pipeline", "semantic_extractor"],
            processing_stages=["parsing", "analysis", "formatting"],
            timestamp=datetime.now(),
            version=self.version
        )
        
        return FormattedOutput(
            document_info=document_info,
            extracted_data=extracted_data,
            metadata=processing_metadata,
            confidence=confidence_scores
        )
    
    def validate(self, output: FormattedOutput) -> ValidationResult:
        """
        Validate the formatted output for completeness and correctness.
        
        Args:
            output: Formatted output to validate
            
        Returns:
            Validation result with errors and warnings
        """
        errors = []
        warnings = []
        missing_required_fields = []
        
        # Check if extracted_data exists
        if not output.extracted_data:
            errors.append("No extracted data found in output")
            return ValidationResult(
                is_valid=False,
                errors=errors,
                warnings=warnings,
                missing_required_fields=missing_required_fields
            )
        
        # Validate document info
        if not output.document_info.file_name:
            errors.append("Document file name is missing")
        
        if not output.document_info.format:
            errors.append("Document format is missing")
        
        # Validate confidence scores
        if not output.confidence:
            warnings.append("No confidence scores provided")
        else:
            for score in output.confidence:
                if not (0.0 <= score.score <= 1.0):
                    errors.append(f"Invalid confidence score for field '{score.field_name}': {score.score}")
        
        # Check for low confidence scores
        low_confidence_fields = [
            score.field_name for score in output.confidence 
            if score.score < 0.5
        ]
        if low_confidence_fields:
            warnings.append(f"Low confidence scores for fields: {', '.join(low_confidence_fields)}")
        
        is_valid = len(errors) == 0
        
        return ValidationResult(
            is_valid=is_valid,
            errors=errors,
            warnings=warnings,
            missing_required_fields=missing_required_fields
        )
    
    def _extract_user_fields(
        self, 
        semantic_info: SemanticInfo, 
        config: ExtractionConfig
    ) -> Dict[str, Any]:
        """
        Extract data according to user-specified field definitions.
        
        Args:
            semantic_info: Semantic information from AI processing
            config: Extraction configuration with field definitions
            
        Returns:
            Dictionary with extracted data matching user specifications
        """
        extracted_data = {}
        
        for field_def in config.target_fields:
            value = self._extract_field_value(semantic_info, field_def)
            
            if value is not None:
                # Convert value to specified type
                converted_value = self._convert_field_type(value, field_def.type)
                extracted_data[field_def.name] = converted_value
            elif field_def.required:
                # For required fields that are missing, add None with a note
                extracted_data[field_def.name] = None
        
        return extracted_data    

    def _extract_field_value(
        self, 
        semantic_info: SemanticInfo, 
        field_def: FieldDefinition
    ) -> Any:
        """
        Extract value for a specific field from semantic information.
        
        Args:
            semantic_info: Semantic information
            field_def: Field definition with extraction hints
            
        Returns:
            Extracted value or None if not found
        """
        field_name = field_def.name.lower()
        description = field_def.description.lower()
        hints = [hint.lower() for hint in field_def.extraction_hints]
        
        # Check custom fields first (exact match)
        if semantic_info.custom_fields and field_def.name in semantic_info.custom_fields:
            return semantic_info.custom_fields[field_def.name]
        
        # Check standard semantic fields (order matters - more specific first)
        if any(keyword in field_name or keyword in description or keyword in hints 
               for keyword in ['function', '機能', 'feature']):
            return semantic_info.functional_overview
        
        if any(keyword in field_name or keyword in description or keyword in hints 
               for keyword in ['title', 'タイトル']):
            return semantic_info.document_title
        
        if any(keyword in field_name or keyword in description or keyword in hints 
               for keyword in ['purpose', '目的', 'objective']):
            return semantic_info.document_purpose
        
        if any(keyword in field_name or keyword in description or keyword in hints 
               for keyword in ['summary', '要約', 'overview']):
            return semantic_info.document_summary
        
        if any(keyword in field_name or keyword in description or keyword in hints 
               for keyword in ['parameter', 'param', 'パラメータ']):
            if semantic_info.parameters:
                return [
                    {
                        'name': param.name,
                        'type': param.type,
                        'description': param.description,
                        'default_value': param.default_value,
                        'constraints': param.constraints
                    }
                    for param in semantic_info.parameters
                ]
            return None
        
        # Check custom fields with fuzzy matching
        if semantic_info.custom_fields:
            # Try fuzzy matching with hints
            for hint in hints:
                for custom_key, custom_value in semantic_info.custom_fields.items():
                    if hint in custom_key.lower():
                        return custom_value
        
        return None
    
    def _convert_field_type(self, value: Any, field_type: FieldType) -> Any:
        """
        Convert extracted value to the specified field type.
        
        Args:
            value: Raw extracted value
            field_type: Target field type
            
        Returns:
            Converted value
        """
        if value is None:
            return None
        
        try:
            if field_type == FieldType.STRING:
                if isinstance(value, list):
                    return ', '.join(str(item) for item in value)
                return str(value)
            
            elif field_type == FieldType.NUMBER:
                if isinstance(value, str):
                    # Try to extract number from string
                    import re
                    numbers = re.findall(r'-?\d+\.?\d*', value)
                    if numbers:
                        return float(numbers[0]) if '.' in numbers[0] else int(numbers[0])
                    return value  # Return original value if no numbers found
                return float(value) if isinstance(value, (int, float)) else value
            
            elif field_type == FieldType.ARRAY:
                if isinstance(value, list):
                    return value
                elif isinstance(value, str):
                    # Split string into array if it contains separators
                    if ',' in value:
                        return [item.strip() for item in value.split(',')]
                    elif '\n' in value:
                        return [item.strip() for item in value.split('\n') if item.strip()]
                    else:
                        return [value]
                else:
                    return [value]
            
            elif field_type == FieldType.OBJECT:
                if isinstance(value, dict):
                    return value
                elif isinstance(value, list) and value and isinstance(value[0], dict):
                    return value[0]  # Return first object if it's a list of objects
                else:
                    return {"value": value}
            
        except (ValueError, TypeError):
            # If conversion fails, return original value
            pass
        
        return value   
 
    def _generate_confidence_scores(
        self,
        extracted_data: Dict[str, Any],
        semantic_info: SemanticInfo,
        config: ExtractionConfig
    ) -> List[ConfidenceScore]:
        """
        Generate confidence scores for extracted fields.
        
        Args:
            extracted_data: Extracted data dictionary
            semantic_info: Original semantic information
            config: Extraction configuration
            
        Returns:
            List of confidence scores for each field
        """
        confidence_scores = []
        
        for field_def in config.target_fields:
            field_name = field_def.name
            
            if field_name in extracted_data and extracted_data[field_name] is not None:
                value = extracted_data[field_name]
                score = self._calculate_field_confidence(value, field_def, semantic_info)
                method = self._determine_extraction_method(field_def)
                
                confidence_scores.append(ConfidenceScore(
                    field_name=field_name,
                    score=score,
                    method=method,
                    details={
                        'field_type': field_def.type.value,
                        'required': field_def.required,
                        'has_value': True,
                        'value_length': len(str(value)) if value is not None else 0,
                        'extraction_hints_used': len(field_def.extraction_hints)
                    }
                ))
            else:
                # Field not found or is None
                confidence_scores.append(ConfidenceScore(
                    field_name=field_name,
                    score=0.0,
                    method="not_found",
                    details={
                        'field_type': field_def.type.value,
                        'required': field_def.required,
                        'has_value': False,
                        'reason': 'field_not_extracted'
                    }
                ))
        
        return confidence_scores
    
    def _calculate_field_confidence(
        self,
        value: Any,
        field_def: FieldDefinition,
        semantic_info: SemanticInfo
    ) -> float:
        """
        Calculate confidence score for a specific field.
        
        Args:
            value: Extracted value
            field_def: Field definition
            semantic_info: Original semantic information
            
        Returns:
            Confidence score between 0.0 and 1.0
        """
        if value is None:
            return 0.0
        
        base_confidence = 0.5  # Base confidence for having a value
        
        # Boost confidence based on field characteristics
        confidence_boost = 0.0
        
        # Standard fields have higher confidence
        field_name = field_def.name.lower()
        if any(keyword in field_name for keyword in ['title', 'purpose', 'summary']):
            confidence_boost += 0.3
        
        # Fields with extraction hints have higher confidence
        if field_def.extraction_hints:
            confidence_boost += 0.1 * min(len(field_def.extraction_hints), 3)
        
        # Value quality assessment
        if isinstance(value, str):
            if len(value.strip()) > 10:  # Substantial text content
                confidence_boost += 0.2
            if len(value.strip()) > 50:  # Rich content
                confidence_boost += 0.1
        elif isinstance(value, list):
            if len(value) > 0:
                confidence_boost += 0.2
            if len(value) > 3:  # Multiple items
                confidence_boost += 0.1
        elif isinstance(value, dict):
            if len(value) > 0:
                confidence_boost += 0.2
        
        # Type consistency check
        expected_type = field_def.type
        if self._check_type_consistency(value, expected_type):
            confidence_boost += 0.1
        
        final_confidence = min(base_confidence + confidence_boost, 1.0)
        return round(final_confidence, 2)
    
    def _determine_extraction_method(self, field_def: FieldDefinition) -> str:
        """
        Determine the extraction method used for a field.
        
        Args:
            field_def: Field definition
            
        Returns:
            Method name string
        """
        field_name = field_def.name.lower()
        
        if any(keyword in field_name for keyword in ['title', 'タイトル']):
            return "semantic_title_extraction"
        elif any(keyword in field_name for keyword in ['purpose', '目的']):
            return "semantic_purpose_extraction"
        elif any(keyword in field_name for keyword in ['summary', '要約']):
            return "semantic_summary_extraction"
        elif any(keyword in field_name for keyword in ['function', '機能']):
            return "semantic_function_extraction"
        elif any(keyword in field_name for keyword in ['parameter', 'パラメータ']):
            return "structured_parameter_extraction"
        else:
            return "custom_field_extraction"
    
    def _check_type_consistency(self, value: Any, expected_type: FieldType) -> bool:
        """
        Check if the extracted value matches the expected type.
        
        Args:
            value: Extracted value
            expected_type: Expected field type
            
        Returns:
            True if types are consistent
        """
        if expected_type == FieldType.STRING:
            return isinstance(value, str)
        elif expected_type == FieldType.NUMBER:
            return isinstance(value, (int, float))
        elif expected_type == FieldType.ARRAY:
            return isinstance(value, list)
        elif expected_type == FieldType.OBJECT:
            return isinstance(value, dict)
        
        return False
    
    def to_json(self, output: FormattedOutput, indent: Optional[int] = 2) -> str:
        """
        Convert FormattedOutput to JSON string.
        
        Args:
            output: Formatted output to convert
            indent: JSON indentation (None for compact)
            
        Returns:
            JSON string representation
        """
        # Convert dataclasses to dictionaries for JSON serialization
        output_dict = {
            'document_info': {
                'file_name': output.document_info.file_name,
                'format': output.document_info.format,
                'size': output.document_info.size,
                'processed_at': output.document_info.processed_at.isoformat(),
                'processing_version': output.document_info.processing_version
            },
            'extracted_data': output.extracted_data,
            'metadata': {
                'processing_time': output.metadata.processing_time,
                'methods_used': output.metadata.methods_used,
                'ai_models_used': output.metadata.ai_models_used,
                'processing_stages': output.metadata.processing_stages,
                'timestamp': output.metadata.timestamp.isoformat(),
                'version': output.metadata.version
            },
            'confidence': [
                {
                    'field_name': score.field_name,
                    'score': score.score,
                    'method': score.method,
                    'details': score.details
                }
                for score in output.confidence
            ]
        }
        
        return json.dumps(output_dict, indent=indent, ensure_ascii=False)