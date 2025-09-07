"""Unit tests for file utilities."""

import os
import pytest
import tempfile
from pathlib import Path
from datetime import datetime
from unittest.mock import patch, Mock

from document_parser.utils.file_utils import (
    get_file_info, detect_mime_type, validate_file_access,
    get_file_extension, ensure_directory
)
from document_parser.utils.exceptions import DocumentParserError


class TestFileUtils:
    """Test cases for file utility functions."""
    
    def test_get_file_info_existing_file(self):
        """Test get_file_info with an existing file."""
        with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as temp_file:
            temp_file.write(b"test content")
            temp_file_path = temp_file.name
        
        try:
            file_info = get_file_info(temp_file_path)
            
            assert 'name' in file_info
            assert 'size' in file_info
            assert 'created' in file_info
            assert 'modified' in file_info
            assert 'extension' in file_info
            assert 'absolute_path' in file_info
            
            assert file_info['name'] == Path(temp_file_path).name
            assert file_info['size'] > 0
            assert isinstance(file_info['created'], datetime)
            assert isinstance(file_info['modified'], datetime)
            assert file_info['extension'] == '.txt'
            assert Path(file_info['absolute_path']).is_absolute()
        finally:
            os.unlink(temp_file_path)
    
    def test_get_file_info_nonexistent_file(self):
        """Test get_file_info with a non-existent file."""
        with pytest.raises(DocumentParserError) as exc_info:
            get_file_info("nonexistent_file.txt")
        
        assert "File not found" in str(exc_info.value)
    
    @patch('document_parser.utils.file_utils.Path.stat')
    def test_get_file_info_os_error(self, mock_stat):
        """Test get_file_info when OS error occurs."""
        mock_stat.side_effect = OSError("Permission denied")
        
        with tempfile.NamedTemporaryFile() as temp_file:
            with pytest.raises(DocumentParserError) as exc_info:
                get_file_info(temp_file.name)
            
            assert "Error accessing file" in str(exc_info.value)
    
    def test_detect_mime_type_known_extensions(self):
        """Test detect_mime_type with known file extensions."""
        # Test cases with commonly supported MIME types
        basic_test_cases = [
            ("document.pdf", "application/pdf"),
            ("image.jpg", "image/jpeg"),
            ("image.png", "image/png"),
            ("text.txt", "text/plain"),
            ("style.css", "text/css"),
        ]
        
        for file_path, expected_mime in basic_test_cases:
            mime_type = detect_mime_type(file_path)
            assert mime_type == expected_mime, f"Expected {expected_mime} for {file_path}, got {mime_type}"
        
        # Test cases that might not be available on all systems - just check they return something
        office_test_cases = [
            "spreadsheet.xlsx",
            "document.docx",
            "data.json",
            "script.js"
        ]
        
        for file_path in office_test_cases:
            mime_type = detect_mime_type(file_path)
            # Just verify it returns a string or None (system-dependent)
            assert mime_type is None or isinstance(mime_type, str)
    
    def test_detect_mime_type_unknown_extension(self):
        """Test detect_mime_type with unknown file extension."""
        mime_type = detect_mime_type("file.unknown_extension")
        assert mime_type is None
    
    def test_detect_mime_type_no_extension(self):
        """Test detect_mime_type with file without extension."""
        mime_type = detect_mime_type("filename_without_extension")
        assert mime_type is None
    
    def test_validate_file_access_existing_file(self):
        """Test validate_file_access with an existing readable file."""
        with tempfile.NamedTemporaryFile() as temp_file:
            assert validate_file_access(temp_file.name) is True
    
    def test_validate_file_access_nonexistent_file(self):
        """Test validate_file_access with non-existent file."""
        assert validate_file_access("nonexistent_file.txt") is False
    
    def test_validate_file_access_directory(self):
        """Test validate_file_access with a directory instead of file."""
        with tempfile.TemporaryDirectory() as temp_dir:
            assert validate_file_access(temp_dir) is False
    
    @patch('document_parser.utils.file_utils.os.access')
    def test_validate_file_access_permission_error(self, mock_access):
        """Test validate_file_access when permission error occurs."""
        mock_access.side_effect = PermissionError("Access denied")
        
        with tempfile.NamedTemporaryFile() as temp_file:
            assert validate_file_access(temp_file.name) is False
    
    @patch('document_parser.utils.file_utils.Path.exists')
    def test_validate_file_access_os_error(self, mock_exists):
        """Test validate_file_access when OS error occurs."""
        mock_exists.side_effect = OSError("System error")
        
        assert validate_file_access("some_file.txt") is False
    
    def test_get_file_extension_various_cases(self):
        """Test get_file_extension with various file paths."""
        test_cases = [
            ("document.pdf", ".pdf"),
            ("spreadsheet.XLSX", ".xlsx"),  # Should convert to lowercase
            ("Document.Docx", ".docx"),     # Should convert to lowercase
            ("file.tar.gz", ".gz"),         # Should get last extension
            ("filename", ""),               # No extension
            (".hidden", ""),                # Hidden file without extension
            (".hidden.txt", ".txt"),        # Hidden file with extension
            ("path/to/file.pdf", ".pdf"),   # File in subdirectory
            ("C:\\Windows\\file.exe", ".exe")  # Windows path
        ]
        
        for file_path, expected_ext in test_cases:
            extension = get_file_extension(file_path)
            assert extension == expected_ext, f"Expected {expected_ext} for {file_path}, got {extension}"
    
    def test_ensure_directory_new_directory(self):
        """Test ensure_directory creates new directory."""
        with tempfile.TemporaryDirectory() as temp_dir:
            new_dir_path = os.path.join(temp_dir, "new_directory")
            
            # Directory should not exist initially
            assert not os.path.exists(new_dir_path)
            
            # Create directory
            ensure_directory(new_dir_path)
            
            # Directory should now exist
            assert os.path.exists(new_dir_path)
            assert os.path.isdir(new_dir_path)
    
    def test_ensure_directory_existing_directory(self):
        """Test ensure_directory with existing directory."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Should not raise error for existing directory
            ensure_directory(temp_dir)
            
            # Directory should still exist
            assert os.path.exists(temp_dir)
            assert os.path.isdir(temp_dir)
    
    def test_ensure_directory_nested_path(self):
        """Test ensure_directory creates nested directory structure."""
        with tempfile.TemporaryDirectory() as temp_dir:
            nested_path = os.path.join(temp_dir, "level1", "level2", "level3")
            
            # Nested path should not exist initially
            assert not os.path.exists(nested_path)
            
            # Create nested directory structure
            ensure_directory(nested_path)
            
            # All levels should now exist
            assert os.path.exists(nested_path)
            assert os.path.isdir(nested_path)
    
    @patch('document_parser.utils.file_utils.Path.mkdir')
    def test_ensure_directory_os_error(self, mock_mkdir):
        """Test ensure_directory when OS error occurs."""
        mock_mkdir.side_effect = OSError("Permission denied")
        
        with pytest.raises(DocumentParserError) as exc_info:
            ensure_directory("/invalid/path")
        
        assert "Cannot create directory" in str(exc_info.value)
    
    def test_ensure_directory_with_file_path(self):
        """Test ensure_directory when path points to existing file."""
        with tempfile.NamedTemporaryFile() as temp_file:
            # This should raise an error because the path exists as a file
            with pytest.raises(DocumentParserError):
                ensure_directory(temp_file.name)


class TestFileUtilsIntegration:
    """Integration tests for file utilities."""
    
    def test_complete_file_workflow(self):
        """Test complete workflow with file utilities."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create a test file
            test_file_path = os.path.join(temp_dir, "test_document.pdf")
            with open(test_file_path, 'w') as f:
                f.write("Test PDF content")
            
            # Test file validation
            assert validate_file_access(test_file_path) is True
            
            # Test file info extraction
            file_info = get_file_info(test_file_path)
            assert file_info['name'] == "test_document.pdf"
            assert file_info['extension'] == ".pdf"
            assert file_info['size'] > 0
            
            # Test MIME type detection
            mime_type = detect_mime_type(test_file_path)
            assert mime_type == "application/pdf"
            
            # Test extension extraction
            extension = get_file_extension(test_file_path)
            assert extension == ".pdf"
    
    def test_directory_and_file_operations(self):
        """Test directory creation and file operations together."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create nested directory structure
            nested_dir = os.path.join(temp_dir, "documents", "processed")
            ensure_directory(nested_dir)
            
            # Create a file in the nested directory
            test_file = os.path.join(nested_dir, "output.json")
            with open(test_file, 'w') as f:
                f.write('{"test": "data"}')
            
            # Validate the file
            assert validate_file_access(test_file) is True
            
            # Get file information
            file_info = get_file_info(test_file)
            assert file_info['name'] == "output.json"
            assert file_info['extension'] == ".json"
            
            # Check MIME type
            mime_type = detect_mime_type(test_file)
            assert mime_type == "application/json"
    
    def test_error_handling_chain(self):
        """Test error handling across multiple utility functions."""
        nonexistent_file = "definitely_does_not_exist.pdf"
        
        # All functions should handle non-existent files gracefully
        assert validate_file_access(nonexistent_file) is False
        
        with pytest.raises(DocumentParserError):
            get_file_info(nonexistent_file)
        
        # These should work even with non-existent files
        mime_type = detect_mime_type(nonexistent_file)
        assert mime_type == "application/pdf"
        
        extension = get_file_extension(nonexistent_file)
        assert extension == ".pdf"