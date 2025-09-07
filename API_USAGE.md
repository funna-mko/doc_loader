# Document Parser Library - API Usage Guide

## Quick Start

The Document Parser Library provides a simple, unified API for extracting structured information from Excel, Word, and PDF documents.

### Basic Usage

```python
from document_parser import DocumentParserLibrary

# Create library instance
library = DocumentParserLibrary()

# Process a document with default configuration
result = library.parse_document("document.xlsx")

# Check if processing was successful
if hasattr(result, 'extracted_data'):
    print("Success!")
    print(f"Title: {result.extracted_data.get('document_title')}")
    print(f"Purpose: {result.extracted_data.get('document_purpose')}")
else:
    print(f"Error: {result.message}")
```

### Using Configuration Files

```python
# Process with custom configuration
result = library.parse_document(
    file_path="document.xlsx",
    config_path="config.json",
    output_path="extracted_data.json"
)
```

### Using Configuration Dictionary

```python
config = {
    "target_fields": [
        {
            "name": "document_title",
            "type": "string",
            "required": True,
            "description": "The main title of the document",
            "extraction_hints": ["title", "heading", "タイトル"]
        }
    ],
    "confidence_threshold": 0.7,
    "fallback_strategy": "partial"
}

result = library.parse_document("document.xlsx", config=config)
```

### Convenience Functions

```python
from document_parser import parse_document, create_sample_config

# Simple one-line processing
result = parse_document("document.xlsx", config_path="config.json")

# Create sample configuration file
create_sample_config("my_config.json")
```

## Main API Classes

### DocumentParserLibrary

The main class that provides the unified API for document processing.

#### Constructor

```python
DocumentParserLibrary(
    parser_factory=None,      # Custom parser factory (optional)
    ai_config=None,          # AI processing configuration (optional)
    enable_logging=True      # Enable logging output
)
```

#### Methods

##### parse_document()

Process a single document and extract structured information.

```python
parse_document(
    file_path: str,                    # Path to document file
    config_path: Optional[str] = None, # Path to JSON config file
    config: Optional[Union[Dict, ExtractionConfig]] = None, # Config dict/object
    output_path: Optional[str] = None  # Path to save output JSON
) -> Union[FormattedOutput, ErrorResponse]
```

##### parse_multiple_documents()

Process multiple documents with the same configuration.

```python
parse_multiple_documents(
    file_paths: List[str],             # List of document paths
    config_path: Optional[str] = None, # Path to JSON config file
    config: Optional[Union[Dict, ExtractionConfig]] = None, # Config dict/object
    output_directory: Optional[str] = None # Directory for output files
) -> Dict[str, Union[FormattedOutput, ErrorResponse]]
```

##### validate_configuration()

Validate extraction configuration without processing documents.

```python
validate_configuration(
    config_path: Optional[str] = None,
    config: Optional[Union[Dict, ExtractionConfig]] = None
) -> Tuple[bool, Optional[str]]  # (is_valid, error_message)
```

##### get_supported_formats()

Get information about supported document formats.

```python
get_supported_formats() -> Dict[str, List[str]]
# Returns: {"excel": [".xlsx", ".xls"], "word": [".docx"], "pdf": [".pdf"]}
```

##### get_processing_capabilities()

Get information about the library's processing capabilities.

```python
get_processing_capabilities() -> Dict[str, Any]
```

##### create_sample_configuration()

Create a sample configuration file for reference.

```python
create_sample_configuration(output_path: str) -> None
```

## Configuration Format

Configuration files are JSON documents that specify what information to extract from documents.

### Basic Structure

```json
{
  "target_fields": [
    {
      "name": "document_title",
      "type": "string",
      "required": true,
      "description": "The main title of the document",
      "extraction_hints": ["title", "heading", "タイトル"]
    }
  ],
  "document_type": "general",
  "confidence_threshold": 0.7,
  "fallback_strategy": "partial"
}
```

### Field Definition

Each field in `target_fields` has the following properties:

- **name**: Field name in the output JSON
- **type**: Data type (`"string"`, `"number"`, `"array"`, `"object"`)
- **required**: Whether the field is mandatory
- **description**: Description of what to extract
- **extraction_hints**: Keywords to help identify the information

### Configuration Options

- **document_type**: Hint about document type (`"general"`, `"technical_specification"`, `"business_process"`, `"analysis_report"`)
- **confidence_threshold**: Minimum confidence score (0.0-1.0)
- **fallback_strategy**: What to do when extraction fails (`"error"`, `"partial"`, `"skip"`)

## Sample Configurations

The library includes several sample configurations in the `config_samples/` directory:

- `basic_extraction.json` - Basic document information
- `technical_specification.json` - Technical specifications and requirements
- `business_process.json` - Business process documentation
- `data_analysis_report.json` - Data analysis reports

## Output Format

### Successful Processing

```json
{
  "document_info": {
    "file_name": "document.xlsx",
    "format": "excel",
    "file_size": 12345,
    "processed_at": "2024-01-01T12:00:00Z"
  },
  "extracted_data": {
    "document_title": "Sample Document",
    "document_purpose": "This is a sample document",
    "functional_overview": ["Feature 1", "Feature 2"]
  },
  "metadata": {
    "processing_time": 2.5,
    "library_version": "0.1.0",
    "confidence_scores": {
      "document_title": 0.95,
      "document_purpose": 0.82
    }
  }
}
```

### Error Response

```json
{
  "error_code": "PARSE_ERROR",
  "error_type": "FORMAT",
  "message": "Unable to parse document",
  "details": {
    "file_name": "document.xlsx",
    "processing_stage": "document_parsing",
    "diagnostic_info": {}
  },
  "suggestions": [
    "Check if the file is corrupted",
    "Verify the file format is supported"
  ]
}
```

## Error Handling

The library provides comprehensive error handling with detailed error messages and suggestions for resolution.

### Error Types

- **FORMAT**: File format issues
- **CONFIG**: Configuration problems
- **CONTENT**: Missing or insufficient content
- **PROCESSING**: AI processing failures
- **OUTPUT**: JSON generation issues

### Best Practices

1. Always check if the result has `extracted_data` (success) or `error_code` (failure)
2. Use `validate_configuration()` to check config files before processing
3. Set appropriate `confidence_threshold` values based on your accuracy requirements
4. Use `fallback_strategy: "partial"` to get partial results when some fields fail

## Advanced Usage

### Custom AI Configuration

```python
from document_parser.ai.processing_engine import AIProcessingConfig

ai_config = AIProcessingConfig(
    enable_element_correlation=True,
    enable_advanced_nlp=True,
    confidence_threshold=0.8,
    max_processing_time=120.0
)

library = DocumentParserLibrary(ai_config=ai_config)
```

### Batch Processing

```python
documents = ["doc1.xlsx", "doc2.docx", "doc3.pdf"]
results = library.parse_multiple_documents(
    file_paths=documents,
    config_path="config.json",
    output_directory="results/"
)

for file_path, result in results.items():
    if hasattr(result, 'extracted_data'):
        print(f"✓ {file_path}: Success")
    else:
        print(f"✗ {file_path}: {result.message}")
```

## Supported Document Types

- **Excel** (.xlsx, .xls, .xlsm): Spreadsheets with text, charts, images
- **Word** (.docx, .doc): Documents with text, images, tables, shapes
- **PDF** (.pdf): Text and image extraction with layout analysis

## Features

- ✅ Multi-format document parsing
- ✅ AI-powered semantic extraction
- ✅ Visual element analysis (charts, images, diagrams)
- ✅ Element correlation (linking text with visuals)
- ✅ Multilingual support (English, Japanese)
- ✅ Configurable extraction fields
- ✅ Confidence scoring
- ✅ Error recovery and partial results
- ✅ Batch processing
- ✅ JSON output formatting