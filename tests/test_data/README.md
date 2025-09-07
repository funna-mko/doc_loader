# Test Data Directory

This directory contains test documents and configurations for integration testing.

## Structure

- `documents/` - Sample documents for testing
  - `excel/` - Excel test files
  - `word/` - Word test files  
  - `pdf/` - PDF test files
- `configs/` - Test configuration files
- `expected_outputs/` - Expected JSON outputs for validation

## Test Document Categories

### Simple Documents
- Basic text content with minimal formatting
- Single page/sheet documents
- Clear structure and content

### Complex Documents  
- Multi-page/sheet documents
- Mixed content types (text, images, charts)
- Complex layouts and formatting

### Edge Cases
- Empty or minimal content
- Corrupted or unusual formatting
- Mixed languages
- Large files

### Error Cases
- Invalid file formats
- Corrupted files
- Unsupported content types