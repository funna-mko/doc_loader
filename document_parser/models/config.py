"""Configuration models for extraction settings."""

from typing import List, Dict, Any, Optional
from enum import Enum
from pydantic import BaseModel, Field, field_validator, model_validator


class FieldType(str, Enum):
    """Data types for extraction fields."""
    STRING = "string"
    NUMBER = "number"
    ARRAY = "array"
    OBJECT = "object"


class FallbackStrategy(str, Enum):
    """Strategies for handling extraction failures."""
    ERROR = "error"
    PARTIAL = "partial"
    SKIP = "skip"


class FieldDefinition(BaseModel):
    """Definition of a field to extract."""
    name: str = Field(..., min_length=1, description="Field name for JSON output")
    type: FieldType = Field(..., description="Expected data type")
    required: bool = Field(default=False, description="Whether field is required")
    description: str = Field(..., min_length=1, description="Field description and extraction hints")
    extraction_hints: List[str] = Field(default_factory=list, description="Keywords and patterns for extraction")
    
    @field_validator('name')
    @classmethod
    def validate_name(cls, v):
        """Validate field name format."""
        if not v.replace('_', '').replace('-', '').isalnum():
            raise ValueError('Field name must contain only alphanumeric characters, underscores, and hyphens')
        return v
    
    @field_validator('extraction_hints')
    @classmethod
    def validate_hints(cls, v):
        """Validate extraction hints."""
        return [hint.strip() for hint in v if hint.strip()]


class ExtractionConfig(BaseModel):
    """Configuration for document extraction."""
    target_fields: List[FieldDefinition] = Field(..., min_length=1, description="Fields to extract")
    document_type: Optional[str] = Field(None, description="Document type hint")
    confidence_threshold: float = Field(default=0.7, ge=0.0, le=1.0, description="Minimum confidence score")
    fallback_strategy: FallbackStrategy = Field(default=FallbackStrategy.PARTIAL, description="Error handling strategy")
    
    @field_validator('target_fields')
    @classmethod
    def validate_unique_field_names(cls, v):
        """Ensure field names are unique."""
        names = [field.name for field in v]
        if len(names) != len(set(names)):
            raise ValueError('Field names must be unique')
        return v
    
    @model_validator(mode='after')
    def validate_config_consistency(self):
        """Validate overall configuration consistency."""
        # If fallback strategy is ERROR, at least one field should be required
        if self.fallback_strategy == FallbackStrategy.ERROR:
            if not any(field.required for field in self.target_fields):
                raise ValueError('When fallback_strategy is ERROR, at least one field must be required')
        
        return self
    
    model_config = {
        'use_enum_values': True,
        'validate_assignment': True
    }