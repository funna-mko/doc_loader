"""Document parser interface definition."""

from abc import ABC, abstractmethod
from typing import List, Protocol
from pathlib import Path

from ..models.document import ParsedDocument


class IDocumentParser(Protocol):
    """Protocol defining the interface for document parsers."""
    
    def parse(self, file_path: str) -> ParsedDocument:
        """
        Parse the specified document and return structured data.
        
        Args:
            file_path: Path to the document file to parse
            
        Returns:
            ParsedDocument containing extracted content and metadata
            
        Raises:
            FileNotFoundError: If the file doesn't exist
            ValueError: If the file format is not supported
            RuntimeError: If parsing fails
        """
        ...
    
    def get_supported_formats(self) -> List[str]:
        """
        Get list of file extensions supported by this parser.
        
        Returns:
            List of supported file extensions (e.g., ['.xlsx', '.xls'])
        """
        ...
    
    def validate_format(self, file_path: str) -> bool:
        """
        Check if the specified file can be processed by this parser.
        
        Args:
            file_path: Path to the file to validate
            
        Returns:
            True if the file can be processed, False otherwise
        """
        ...


class BaseDocumentParser(ABC):
    """Abstract base class for document parsers."""
    
    @abstractmethod
    def parse(self, file_path: str) -> ParsedDocument:
        """Parse the document and return structured data."""
        pass
    
    @abstractmethod
    def get_supported_formats(self) -> List[str]:
        """Get supported file formats."""
        pass
    
    def validate_format(self, file_path: str) -> bool:
        """Validate if file format is supported."""
        file_path_obj = Path(file_path)
        
        # Check if file exists
        if not file_path_obj.exists():
            return False
            
        # Check if extension is supported
        extension = file_path_obj.suffix.lower()
        return extension in self.get_supported_formats()
    
    def _validate_file_exists(self, file_path: str) -> None:
        """Validate that the file exists."""
        if not Path(file_path).exists():
            raise FileNotFoundError(f"File not found: {file_path}")
    
    def _get_file_extension(self, file_path: str) -> str:
        """Get the file extension in lowercase."""
        return Path(file_path).suffix.lower()