"""Example demonstrating the NLP pipeline functionality."""

from document_parser.ai.nlp_pipeline import NLPPipeline
from document_parser.ai.text_analyzer import TextAnalyzer
from document_parser.ai.semantic_extractor import SemanticExtractor
from document_parser.models.document import (
    TextContent, TextFormatting, BoundingBox, SemanticRole,
    ParsedDocument, DocumentMetadata, DocumentFormat, DocumentStructure
)
from document_parser.models.config import ExtractionConfig, FieldDefinition, FieldType, FallbackStrategy


def main():
    """Demonstrate NLP pipeline functionality."""
    print("=== Document Parser NLP Pipeline Example ===\n")
    
    # Create sample document content
    text_content = [
        TextContent(
            id="text_1",
            text="API Design Specification Document",
            formatting=TextFormatting(font_size=18, is_bold=True),
            position=BoundingBox(0, 0, 300, 25),
            semantic_role=SemanticRole.BODY
        ),
        TextContent(
            id="text_2",
            text="Purpose: This document defines the REST API specifications for the user management system.",
            formatting=TextFormatting(font_size=12),
            position=BoundingBox(0, 30, 500, 15),
            semantic_role=SemanticRole.BODY
        ),
        TextContent(
            id="text_3",
            text="Main Functions:\n- User authentication and authorization\n- User profile management\n- Password reset functionality\n- Session management",
            formatting=TextFormatting(font_size=12),
            position=BoundingBox(0, 50, 400, 80),
            semantic_role=SemanticRole.BODY
        ),
        TextContent(
            id="text_4",
            text="Parameters:\napi_key | string | API authentication key\nuser_id | number | Unique user identifier\ntimeout | number | Request timeout in seconds (default: 30)",
            formatting=TextFormatting(font_size=10),
            position=BoundingBox(0, 140, 450, 60),
            semantic_role=SemanticRole.BODY
        )
    ]
    
    # Create parsed document
    metadata = DocumentMetadata(
        file_name="api_spec.pdf",
        format=DocumentFormat.PDF,
        file_size=4096
    )
    
    structure = DocumentStructure(
        sections=[],
        hierarchy={},
        page_count=1
    )
    
    parsed_document = ParsedDocument(
        metadata=metadata,
        text_content=text_content,
        visual_elements=[],
        structure=structure
    )
    
    # 1. Demonstrate NLP Pipeline
    print("1. NLP Pipeline Analysis")
    print("-" * 30)
    
    nlp_pipeline = NLPPipeline()
    nlp_results = nlp_pipeline.process_document_text(text_content)
    
    print(f"Total text elements processed: {nlp_results['processing_stats']['total_elements']}")
    print(f"Titles found: {nlp_results['processing_stats']['titles_found']}")
    print(f"Headings found: {nlp_results['processing_stats']['headings_found']}")
    print(f"Keywords extracted: {nlp_results['processing_stats']['keywords_extracted']}")
    
    # Show document type classification
    doc_type = nlp_results['semantic_classification']['document_type']
    print(f"Document type: {doc_type}")
    
    # Show main topics
    topics = nlp_results['semantic_classification']['main_topics']
    if topics:
        print(f"Main topics: {', '.join(topics[:3])}")
    
    print()
    
    # 2. Demonstrate Text Analyzer
    print("2. Text Analyzer - Semantic Extraction")
    print("-" * 40)
    
    text_analyzer = TextAnalyzer()
    semantic_info = text_analyzer.extract_semantic_information(text_content)
    
    print(f"Document Title: {semantic_info.document_title}")
    print(f"Document Purpose: {semantic_info.document_purpose}")
    print(f"Document Summary: {semantic_info.document_summary}")
    
    if semantic_info.functional_overview:
        print(f"Functions ({len(semantic_info.functional_overview)}):")
        for i, func in enumerate(semantic_info.functional_overview[:5], 1):
            print(f"  {i}. {func}")
    
    if semantic_info.parameters:
        print(f"Parameters ({len(semantic_info.parameters)}):")
        for param in semantic_info.parameters[:3]:
            print(f"  - {param.name} ({param.type}): {param.description}")
    
    print()
    
    # 3. Demonstrate Semantic Extractor with Configuration
    print("3. Semantic Extractor - Configured Extraction")
    print("-" * 45)
    
    # Create extraction configuration
    extraction_config = ExtractionConfig(
        target_fields=[
            FieldDefinition(
                name="document_title",
                type=FieldType.STRING,
                required=True,
                description="Document title",
                extraction_hints=["title", "specification"]
            ),
            FieldDefinition(
                name="document_purpose",
                type=FieldType.STRING,
                required=False,
                description="Document purpose",
                extraction_hints=["purpose", "objective"]
            ),
            FieldDefinition(
                name="functional_overview",
                type=FieldType.ARRAY,
                required=False,
                description="List of functions",
                extraction_hints=["functions", "features"]
            )
        ],
        confidence_threshold=0.6,
        fallback_strategy=FallbackStrategy.PARTIAL
    )
    
    semantic_extractor = SemanticExtractor()
    extracted_info = semantic_extractor.extract_semantic_info(parsed_document, extraction_config)
    
    print("Extracted Information (filtered by configuration):")
    print(f"  Title: {extracted_info.document_title}")
    print(f"  Purpose: {extracted_info.document_purpose}")
    
    if extracted_info.functional_overview:
        print(f"  Functions: {len(extracted_info.functional_overview)} items")
        for func in extracted_info.functional_overview[:3]:
            print(f"    - {func}")
    
    # Show processing metadata
    if "processing_metadata" in extracted_info.custom_fields:
        metadata = extracted_info.custom_fields["processing_metadata"]
        print(f"  Confidence threshold used: {metadata['confidence_threshold']}")
        print(f"  Visual correlation enabled: {metadata['visual_correlation_enabled']}")
    
    print()
    
    # 4. Demonstrate Document Structure Analysis
    print("4. Document Structure Analysis")
    print("-" * 35)
    
    structure_analysis = text_analyzer.analyze_document_structure(text_content)
    
    print(f"Total elements: {structure_analysis['total_elements']}")
    print(f"Document type: {structure_analysis['document_type']}")
    print(f"Complexity score: {structure_analysis['complexity_score']}")
    print(f"Readability score: {structure_analysis['readability_score']}")
    print(f"Keyword density: {structure_analysis['keyword_density']:.2f}")
    
    # Show element distribution
    distribution = structure_analysis['element_distribution']
    print("Element distribution:")
    for element_type, count in distribution.items():
        if count > 0:
            print(f"  {element_type}: {count}")
    
    print()
    
    # 5. Demonstrate Document Complexity Analysis
    print("5. Document Complexity Analysis")
    print("-" * 35)
    
    complexity_analysis = semantic_extractor.analyze_document_complexity(parsed_document)
    
    print(f"Overall complexity score: {complexity_analysis['overall_complexity_score']}")
    print(f"Visual elements: {complexity_analysis['visual']['total_visual_elements']}")
    print(f"Text-to-visual ratio: {complexity_analysis['visual']['text_to_visual_ratio']:.1f}")
    
    print("\n=== Example Complete ===")


if __name__ == "__main__":
    main()