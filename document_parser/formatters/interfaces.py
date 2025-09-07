"""Interfaces for output formatting."""

from abc import ABC, abstractmethod
from typing import Protocol
from ..models.analysis import SemanticInfo, FormattedOutput, ValidationResult
from ..models.config import ExtractionConfig


class IJSONFormatter(Protocol):
    """Interface for JSON output formatting."""
    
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
        ...
    
    def validate(self, output: FormattedOutput) -> ValidationResult:
        """
        Validate the formatted output for completeness and correctness.
        
        Args:
            output: Formatted output to validate
            
        Returns:
            Validation result with errors and warnings
        """
        ...


class BaseJSONFormatter(ABC):
    """Abstract base class for JSON formatters."""
    
    @abstractmethod
    def format(
        self, 
        semantic_info: SemanticInfo, 
        config: ExtractionConfig
    ) -> FormattedOutput:
        """Format semantic information into JSON output."""
        pass
    
    @abstractmethod
    def validate(self, output: FormattedOutput) -> ValidationResult:
        """Validate formatted output."""
        pass