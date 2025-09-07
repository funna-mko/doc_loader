"""File handling utilities."""

import os
import mimetypes
from pathlib import Path
from typing import Optional, Tuple
from datetime import datetime

from .exceptions import DocumentParserError


def get_file_info(file_path: str) -> dict:
    """
    Get basic file information.
    
    Args:
        file_path: Path to the file
        
    Returns:
        Dictionary with file information
        
    Raises:
        DocumentParserError: If file cannot be accessed
    """
    try:
        path = Path(file_path)
        if not path.exists():
            raise DocumentParserError(f"File not found: {file_path}")
        
        stat = path.stat()
        
        return {
            'name': path.name,
            'size': stat.st_size,
            'created': datetime.fromtimestamp(stat.st_ctime),
            'modified': datetime.fromtimestamp(stat.st_mtime),
            'extension': path.suffix.lower(),
            'absolute_path': str(path.absolute())
        }
    except OSError as e:
        raise DocumentParserError(f"Error accessing file {file_path}: {e}")


def detect_mime_type(file_path: str) -> Optional[str]:
    """
    Detect MIME type of a file.
    
    Args:
        file_path: Path to the file
        
    Returns:
        MIME type string or None if not detected
    """
    mime_type, _ = mimetypes.guess_type(file_path)
    return mime_type


def validate_file_access(file_path: str) -> bool:
    """
    Validate that a file exists and is readable.
    
    Args:
        file_path: Path to the file
        
    Returns:
        True if file is accessible, False otherwise
    """
    try:
        path = Path(file_path)
        return path.exists() and path.is_file() and os.access(path, os.R_OK)
    except (OSError, PermissionError):
        return False


def get_file_extension(file_path: str) -> str:
    """
    Get the file extension in lowercase.
    
    Args:
        file_path: Path to the file
        
    Returns:
        File extension including the dot (e.g., '.pdf')
    """
    return Path(file_path).suffix.lower()


def ensure_directory(directory_path: str) -> None:
    """
    Ensure a directory exists, creating it if necessary.
    
    Args:
        directory_path: Path to the directory
        
    Raises:
        DocumentParserError: If directory cannot be created
    """
    try:
        Path(directory_path).mkdir(parents=True, exist_ok=True)
    except OSError as e:
        raise DocumentParserError(f"Cannot create directory {directory_path}: {e}")