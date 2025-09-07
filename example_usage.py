"""Example usage of the document parser library."""

import tempfile
from pathlib import Path

from document_parser import (
    DocumentParserFactory, create_default_factory,
    ExtractionConfig, FieldDefinition, FieldType, FallbackStrategy,
    DocumentParserError
)


def main():
    """Demonstrate basic usage of the document parser library."""
    
    print("Document Parser Library - Core Structure Demo")
    print("=" * 55)
    
    # Create parser factory with default parsers
    try:
        factory = create_default_factory()
        print("✓ Created document parser factory with default parsers")
    except ImportError as e:
        print(f"⚠ Some parsers not available: {e}")
        # Fallback to basic factory
        factory = DocumentParserFactory()
        print("✓ Created basic factory (some parsers may not be available)")
    
    # Show supported formats
    supported_formats = factory.get_supported_formats()
    print(f"\n✓ Supported formats:")
    for format_type, extensions in supported_formats.items():
        print(f"  {format_type.value}: {', '.join(extensions)}")
    
    # Create extraction configuration
    config = ExtractionConfig(
        target_fields=[
            FieldDefinition(
                name="title",
                type=FieldType.STRING,
                required=True,
                description="Document title",
                extraction_hints=["title", "heading", "name"]
            ),
            FieldDefinition(
                name="summary",
                type=FieldType.STRING,
                required=False,
                description="Document summary or purpose",
                extraction_hints=["summary", "abstract", "overview", "purpose"]
            ),
            FieldDefinition(
                name="parameters",
                type=FieldType.ARRAY,
                required=False,
                description="List of parameters or configuration items",
                extraction_hints=["parameter", "config", "setting", "option"]
            )
        ],
        document_type="technical_specification",
        confidence_threshold=0.7,
        fallback_strategy=FallbackStrategy.PARTIAL
    )
    print("✓ Created extraction configuration with 3 target fields")
    
    # Test with temporary files
    test_files = [
        ('test.xlsx', b'dummy excel content'),
        ('test.docx', b'dummy word content'),
        ('test.pdf', b'dummy pdf content')
    ]
    
    print("\n--- Testing File Format Detection ---")
    
    for filename, content in test_files:
        with tempfile.NamedTemporaryFile(suffix=f'.{filename.split(".")[-1]}', delete=False) as tmp:
            tmp.write(content)
            tmp_path = tmp.name
        
        try:
            # Test format detection
            if factory.is_supported(tmp_path):
                format_type = factory.detect_format(tmp_path)
                print(f"  {Path(tmp_path).name}: {format_type.value} ✓")
                
                # Create parser (would work with actual parser implementations)
                try:
                    parser = factory.create_parser(tmp_path)
                    print(f"    Created parser: {type(parser).__name__}")
                    
                    # Note: Actual parsing would require implemented parsers
                    # result = parser.parse(tmp_path)
                    # print(f"    Parsed successfully - File: {result.metadata.file_name}")
                    
                except Exception as e:
                    print(f"    Parser creation failed: {e} (expected - parsers not implemented yet)")
                    
            else:
                print(f"  {Path(tmp_path).name}: Not supported ✗")
                
        except Exception as e:
            print(f"  {Path(tmp_path).name}: Error - {e}")
        finally:
            Path(tmp_path).unlink()
    
    print("\n--- Project Structure Summary ---")
    print("✓ Core interfaces defined (IDocumentParser, IVisualAnalyzer, IAIProcessor)")
    print("✓ Data models implemented (ParsedDocument, ExtractionConfig, SemanticInfo)")
    print("✓ Factory pattern for parser creation")
    print("✓ Error handling with custom exceptions")
    print("✓ Configuration system for extraction settings")
    print("✓ Type hints and protocols for better IDE support")
    
    print("\n--- Next Implementation Steps ---")
    print("1. Implement concrete parsers (ExcelParser, WordParser, PDFParser)")
    print("2. Add visual analysis components (OCR, image recognition)")
    print("3. Implement AI processing engine for semantic extraction")
    print("4. Create JSON formatter for structured output")
    print("5. Add comprehensive test suite with real documents")
    
    print(f"\n✓ Core project structure setup complete!")


if __name__ == "__main__":
    main()