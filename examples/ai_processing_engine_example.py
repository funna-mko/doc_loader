"""Example demonstrating the AI Processing Engine functionality."""

import sys
import os
from pathlib import Path

# Add the parent directory to the path so we can import document_parser
sys.path.insert(0, str(Path(__file__).parent.parent))

from document_parser.ai import AIProcessingEngine, AIProcessingConfig, NLPConfig, SemanticExtractionConfig
from document_parser.models.document import (
    ParsedDocument, DocumentMetadata, TextContent, VisualElement, DocumentStructure,
    BoundingBox, TextFormatting, SemanticRole, VisualElementType
)
from document_parser.models.config import ExtractionConfig, FieldDefinition


def create_sample_document():
    """Create a sample document for demonstration."""
    metadata = DocumentMetadata(
        file_name="system_specification.docx",
        format="word",
        file_size=2048,
        created_date="2024-01-15T10:00:00Z",
        modified_date="2024-01-15T14:30:00Z"
    )
    
    text_content = [
        TextContent(
            id="title_1",
            text="システム仕様書 - ユーザー管理機能",
            formatting=TextFormatting(font_size=20, is_bold=True),
            position=BoundingBox(x=50, y=50, width=500, height=40),
            semantic_role=SemanticRole.TITLE
        ),
        TextContent(
            id="purpose_1",
            text="本仕様書は、ユーザー管理システムの機能と設定パラメータについて説明します。",
            formatting=TextFormatting(font_size=12, is_bold=False),
            position=BoundingBox(x=50, y=120, width=500, height=25),
            semantic_role=SemanticRole.BODY
        ),
        TextContent(
            id="heading_1",
            text="1. 機能概要",
            formatting=TextFormatting(font_size=14, is_bold=True),
            position=BoundingBox(x=50, y=170, width=200, height=25),
            semantic_role=SemanticRole.HEADING
        ),
        TextContent(
            id="function_1",
            text="ユーザー登録機能：新規ユーザーの登録と認証情報の管理を行います。",
            formatting=TextFormatting(font_size=12, is_bold=False),
            position=BoundingBox(x=70, y=210, width=480, height=25),
            semantic_role=SemanticRole.BODY
        ),
        TextContent(
            id="function_2", 
            text="権限管理機能：ユーザーの権限レベルと アクセス制御を管理します。",
            formatting=TextFormatting(font_size=12, is_bold=False),
            position=BoundingBox(x=70, y=240, width=480, height=25),
            semantic_role=SemanticRole.BODY
        ),
        TextContent(
            id="reference_1",
            text="システム構成については図1を参照してください。",
            formatting=TextFormatting(font_size=12, is_bold=False),
            position=BoundingBox(x=50, y=280, width=400, height=25),
            semantic_role=SemanticRole.BODY
        ),
        TextContent(
            id="heading_2",
            text="2. 設定パラメータ",
            formatting=TextFormatting(font_size=14, is_bold=True),
            position=BoundingBox(x=50, y=450, width=200, height=25),
            semantic_role=SemanticRole.HEADING
        ),
        TextContent(
            id="param_desc",
            text="以下の表に主要な設定パラメータを示します。",
            formatting=TextFormatting(font_size=12, is_bold=False),
            position=BoundingBox(x=50, y=490, width=400, height=25),
            semantic_role=SemanticRole.BODY
        ),
        TextContent(
            id="caption_1",
            text="表1: システム設定パラメータ一覧",
            formatting=TextFormatting(font_size=11, is_bold=True),
            position=BoundingBox(x=50, y=530, width=300, height=20),
            semantic_role=SemanticRole.CAPTION
        )
    ]
    
    visual_elements = [
        VisualElement(
            id="diagram_1",
            type=VisualElementType.IMAGE,
            position=BoundingBox(x=50, y=320, width=400, height=120),
            content={
                "description": "System architecture diagram",
                "elements": ["User Interface", "Authentication Service", "Database"]
            },
            relationships=["reference_1"]  # Referenced by text element
        ),
        VisualElement(
            id="table_1",
            type=VisualElementType.TABLE,
            position=BoundingBox(x=50, y=560, width=500, height=150),
            content={
                "headers": ["パラメータ名", "データ型", "デフォルト値", "説明"],
                "rows": [
                    ["max_users", "integer", "1000", "最大ユーザー数"],
                    ["session_timeout", "integer", "3600", "セッションタイムアウト（秒）"],
                    ["password_policy", "string", "strong", "パスワードポリシー"]
                ]
            },
            relationships=["caption_1", "param_desc"]  # Related to caption and description
        ),
        VisualElement(
            id="chart_1",
            type=VisualElementType.CHART,
            position=BoundingBox(x=50, y=730, width=300, height=200),
            content={
                "type": "bar_chart",
                "title": "ユーザー登録数推移",
                "data": [100, 150, 200, 250, 300]
            },
            relationships=[]
        )
    ]
    
    structure = DocumentStructure(
        sections=[
            {"title": "機能概要", "level": 1},
            {"title": "設定パラメータ", "level": 1}
        ],
        hierarchy={"main_sections": ["機能概要", "設定パラメータ"]},
        page_count=1
    )
    
    return ParsedDocument(
        metadata=metadata,
        text_content=text_content,
        visual_elements=visual_elements,
        structure=structure
    )


def create_extraction_config():
    """Create extraction configuration for the example."""
    return ExtractionConfig(
        target_fields=[
            FieldDefinition(
                name="document_title",
                type="string",
                required=True,
                description="ドキュメントのタイトル",
                extraction_hints=["仕様書", "タイトル", "システム"]
            ),
            FieldDefinition(
                name="document_purpose",
                type="string",
                required=True,
                description="ドキュメントの目的",
                extraction_hints=["目的", "説明", "について"]
            ),
            FieldDefinition(
                name="functional_overview",
                type="array",
                required=True,
                description="機能概要のリスト",
                extraction_hints=["機能", "処理", "管理"]
            ),
            FieldDefinition(
                name="parameters",
                type="array",
                required=True,
                description="パラメータ一覧",
                extraction_hints=["パラメータ", "設定", "値"]
            )
        ],
        confidence_threshold=0.6,
        fallback_strategy="partial"
    )


def demonstrate_basic_processing():
    """Demonstrate basic AI processing functionality."""
    print("=== Basic AI Processing Engine Demo ===\n")
    
    # Create sample document and configuration
    document = create_sample_document()
    config = create_extraction_config()
    
    # Initialize AI processing engine with default settings
    engine = AIProcessingEngine()
    
    print(f"Processing document: {document.metadata.file_name}")
    print(f"Text elements: {len(document.text_content)}")
    print(f"Visual elements: {len(document.visual_elements)}")
    print()
    
    # Extract semantic information
    try:
        semantic_info = engine.extract_semantic_info(document, config)
        
        print("--- Extracted Semantic Information ---")
        print(f"Title: {semantic_info.document_title}")
        print(f"Purpose: {semantic_info.document_purpose}")
        
        if semantic_info.functional_overview:
            print(f"Functions ({len(semantic_info.functional_overview)}):")
            for i, func in enumerate(semantic_info.functional_overview, 1):
                print(f"  {i}. {func}")
        
        if semantic_info.parameters:
            print(f"Parameters ({len(semantic_info.parameters)}):")
            for param in semantic_info.parameters:
                print(f"  - {param.name}: {param.description}")
        
        # Show processing metadata
        if "ai_processing_metadata" in semantic_info.custom_fields:
            metadata = semantic_info.custom_fields["ai_processing_metadata"]
            print(f"\nProcessing time: {metadata['processing_time_seconds']} seconds")
            print(f"Components used: {', '.join(metadata['components_used'])}")
        
    except Exception as e:
        print(f"Error during processing: {e}")


def demonstrate_advanced_processing():
    """Demonstrate advanced AI processing with all features enabled."""
    print("\n=== Advanced AI Processing Engine Demo ===\n")
    
    # Create sample document and configuration
    document = create_sample_document()
    config = create_extraction_config()
    
    # Initialize AI processing engine with advanced features
    ai_config = AIProcessingConfig(
        enable_advanced_nlp=True,
        enable_element_correlation=True,
        confidence_threshold=0.5,
        max_processing_time=60.0
    )
    
    engine = AIProcessingEngine(ai_config)
    
    print("Advanced processing configuration:")
    print(f"  - Advanced NLP: {ai_config.enable_advanced_nlp}")
    print(f"  - Element correlation: {ai_config.enable_element_correlation}")
    print(f"  - Confidence threshold: {ai_config.confidence_threshold}")
    print()
    
    # Perform comprehensive analysis
    try:
        analysis_results = engine.analyze_document_comprehensively(document, config)
        
        print("--- Comprehensive Analysis Results ---")
        
        # Semantic information
        if "semantic_info" in analysis_results:
            semantic_info = analysis_results["semantic_info"]
            print(f"Title: {semantic_info.document_title}")
            print(f"Purpose: {semantic_info.document_purpose}")
            
            # Show NLP insights if available
            if "nlp_insights" in semantic_info.custom_fields:
                nlp_insights = semantic_info.custom_fields["nlp_insights"]
                print(f"Document type: {nlp_insights.get('document_type', 'unknown')}")
                if nlp_insights.get('main_topics'):
                    print(f"Main topics: {', '.join(nlp_insights['main_topics'][:3])}")
        
        # Element correlations
        if "element_correlations" in analysis_results:
            correlations = analysis_results["element_correlations"]
            print(f"\nElement correlations found: {len(correlations)}")
            for corr in correlations[:3]:  # Show top 3
                print(f"  - {corr.correlation_type}: {corr.description} (confidence: {corr.confidence:.2f})")
        
        # Complexity analysis
        if "complexity_analysis" in analysis_results:
            complexity = analysis_results["complexity_analysis"]
            if "overall_complexity_score" in complexity:
                print(f"\nDocument complexity score: {complexity['overall_complexity_score']}")
        
        # Processing summary
        if "processing_summary" in analysis_results:
            summary = analysis_results["processing_summary"]
            print(f"\nProcessing completed in {summary['total_processing_time']} seconds")
            print(f"Components analyzed: {summary['components_analyzed']}")
            print(f"Success: {summary['success']}")
        
    except Exception as e:
        print(f"Error during advanced processing: {e}")


def demonstrate_element_correlation():
    """Demonstrate element correlation functionality."""
    print("\n=== Element Correlation Demo ===\n")
    
    document = create_sample_document()
    engine = AIProcessingEngine()
    
    print("Analyzing element correlations...")
    print(f"Text elements: {len(document.text_content)}")
    print(f"Visual elements: {len(document.visual_elements)}")
    print()
    
    try:
        correlations = engine.correlate_elements(document.text_content, document.visual_elements)
        
        print(f"Found {len(correlations)} correlations:")
        for i, corr in enumerate(correlations, 1):
            print(f"{i}. {corr.correlation_type}")
            print(f"   Text: {corr.text_element_id}")
            print(f"   Visual: {corr.visual_element_id}")
            print(f"   Confidence: {corr.confidence:.2f}")
            print(f"   Description: {corr.description}")
            print()
        
        # Analyze correlation patterns
        patterns = engine.element_correlator.analyze_correlation_patterns(correlations)
        print("--- Correlation Patterns ---")
        print(f"Total correlations: {patterns['total_correlations']}")
        if "correlation_types" in patterns:
            print("Types:")
            for corr_type, count in patterns["correlation_types"].items():
                print(f"  - {corr_type}: {count}")
        
    except Exception as e:
        print(f"Error during correlation analysis: {e}")


def demonstrate_engine_capabilities():
    """Demonstrate engine capabilities information."""
    print("\n=== Engine Capabilities Demo ===\n")
    
    engine = AIProcessingEngine()
    capabilities = engine.get_processing_capabilities()
    
    print(f"Engine version: {capabilities['engine_version']}")
    print(f"Supported languages: {', '.join(capabilities['supported_languages'])}")
    print(f"Supported document types: {', '.join(capabilities['supported_document_types'])}")
    print()
    
    print("Components:")
    for component, info in capabilities["components"].items():
        print(f"  {component}:")
        print(f"    Enabled: {info['enabled']}")
        print(f"    Capabilities: {', '.join(info['capabilities'])}")
    print()
    
    print("Configuration:")
    for key, value in capabilities["configuration"].items():
        print(f"  {key}: {value}")


def main():
    """Run all demonstrations."""
    print("AI Processing Engine Examples")
    print("=" * 50)
    
    try:
        demonstrate_basic_processing()
        demonstrate_advanced_processing()
        demonstrate_element_correlation()
        demonstrate_engine_capabilities()
        
        print("\n" + "=" * 50)
        print("All demonstrations completed successfully!")
        
    except Exception as e:
        print(f"\nDemo failed with error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()