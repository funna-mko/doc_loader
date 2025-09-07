"""Document parser factory for creating appropriate parsers based on file format."""

import mimetypes
from pathlib import Path
from typing import Dict, Type, Optional

from .interface import IDocumentParser, BaseDocumentParser
from ..models.document import DocumentFormat


def create_default_factory() -> 'DocumentParserFactory':
    """Create a factory with all default parsers registered."""
    from .excel_parser import ExcelParser
    from .word_parser import WordParser
    from .pdf_parser import PDFParser
    
    factory = DocumentParserFactory()
    factory.register_parser(DocumentFormat.EXCEL, ExcelParser)
    factory.register_parser(DocumentFormat.WORD, WordParser)
    factory.register_parser(DocumentFormat.PDF, PDFParser)
    
    return factory


class DocumentParserFactory:
    """Factory class for creating document parsers based on file format."""
    
    def __init__(self):
        """Initialize the factory with parser registry."""
        self._parsers: Dict[DocumentFormat, Type[BaseDocumentParser]] = {}
        self._extension_mapping = {
            '.xlsx': DocumentFormat.EXCEL,
            '.xls': DocumentFormat.EXCEL,
            '.xlsm': DocumentFormat.EXCEL,
            '.docx': DocumentFormat.WORD,
            '.doc': DocumentFormat.WORD,
            '.pdf': DocumentFormat.PDF
        }
    
    def register_parser(self, format_type: DocumentFormat, parser_class: Type[BaseDocumentParser]) -> None:
        """
        Register a parser class for a specific document format.
        
        Args:
            format_type: The document format this parser handles
            parser_class: The parser class to register
        """
        self._parsers[format_type] = parser_class
    
    def detect_format(self, file_path: str) -> DocumentFormat:
        """
        Detect the document format based on file extension and MIME type.
        
        Args:
            file_path: Path to the file to analyze
            
        Returns:
            DocumentFormat enum value
            
        Raises:
            ValueError: If format cannot be detected or is not supported
            FileNotFoundError: If file doesn't exist
        """
        file_path_obj = Path(file_path)
        
        # Check if file exists
        if not file_path_obj.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        # Get file extension
        extension = file_path_obj.suffix.lower()
        
        # Try extension-based detection first
        if extension in self._extension_mapping:
            return self._extension_mapping[extension]
        
        # Fallback to MIME type detection
        mime_type, _ = mimetypes.guess_type(file_path)
        if mime_type:
            format_type = self._mime_to_format(mime_type)
            if format_type:
                return format_type
        
        raise ValueError(f"Unsupported file format: {extension} (MIME: {mime_type})")
    
    def create_parser(self, file_path: str) -> IDocumentParser:
        """
        Create an appropriate parser for the given file.
        
        Args:
            file_path: Path to the file to parse
            
        Returns:
            Parser instance capable of handling the file format
            
        Raises:
            ValueError: If no parser is available for the file format
            FileNotFoundError: If file doesn't exist
        """
        format_type = self.detect_format(file_path)
        
        if format_type not in self._parsers:
            raise ValueError(f"No parser registered for format: {format_type.value}")
        
        parser_class = self._parsers[format_type]
        return parser_class()
    
    def get_supported_formats(self) -> Dict[DocumentFormat, list[str]]:
        """
        Get all supported formats and their file extensions.
        
        Returns:
            Dictionary mapping format types to lists of supported extensions
        """
        result = {}
        for extension, format_type in self._extension_mapping.items():
            if format_type not in result:
                result[format_type] = []
            result[format_type].append(extension)
        return result
    
    def is_supported(self, file_path: str) -> bool:
        """
        Check if the file format is supported.
        
        Args:
            file_path: Path to the file to check
            
        Returns:
            True if format is supported, False otherwise
        """
        try:
            format_type = self.detect_format(file_path)
            return format_type in self._parsers
        except (ValueError, FileNotFoundError):
            return False
    
    def _mime_to_format(self, mime_type: str) -> Optional[DocumentFormat]:
        """
        Convert MIME type to DocumentFormat.
        
        Args:
            mime_type: MIME type string
            
        Returns:
            DocumentFormat if recognized, None otherwise
        """
        mime_mapping = {
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': DocumentFormat.EXCEL,
            'application/vnd.ms-excel': DocumentFormat.EXCEL,
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document': DocumentFormat.WORD,
            'application/msword': DocumentFormat.WORD,
            'application/pdf': DocumentFormat.PDF
        }
        return mime_mapping.get(mime_type)