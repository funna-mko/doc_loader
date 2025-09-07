#!/usr/bin/env python3
"""
Example demonstrating enhanced semantic information extraction (Task 4.2).

This example shows how the semantic extractor can:
- Extract document titles (Requirement 2.2)
- Extract document purpose and summary (Requirement 4.2)
- Extract functional overview (Requirement 2.3)
- Extract parameters and configuration (Requirement 2.4)
- Generate comprehensive summaries
- Provide confidence scores and metadata
"""

import json
from datetime import datetime
from document_parser.ai.semantic_extractor import SemanticExtractor, SemanticExtractionConfig
from document_parser.models.document import (
    ParsedDocument, DocumentMetadata, DocumentFormat, DocumentStructure,
    TextContent, VisualElement, VisualElementType, TextFormatting, BoundingBox, SemanticRole
)
from document_parser.models.config import ExtractionConfig, FieldDefinition, FieldType, FallbackStrategy


def create_sample_document():
    """Create a comprehensive sample document for testing."""
    metadata = DocumentMetadata(
        file_name="api_specification.pdf",
        format=DocumentFormat.PDF,
        file_size=4096,
        created_date=datetime.now(),
        modified_date=datetime.now()
    )
    
    text_content = [
        # Document title
        TextContent(
            id="title_1",
            text="REST API仕様書 v2.1",
            formatting=TextFormatting(font_size=24, is_bold=True),
            position=BoundingBox(0, 0, 400, 30),
            semantic_role=SemanticRole.TITLE
        ),
        
        # Purpose section
        TextContent(
            id="purpose_1",
            text="目的: 本APIは顧客データの管理と分析機能を提供し、リアルタイムでのデータアクセスを可能にする。",
            formatting=TextFormatting(font_size=12),
            position=BoundingBox(0, 50, 600, 15),
            semantic_role=SemanticRole.BODY
        ),
        
        # Overview section
        TextContent(
            id="overview_1",
            text="概要: このREST APIシステムは、JSON形式でのデータ交換をサポートし、認証機能とレート制限機能を備えています。",
            formatting=TextFormatting(font_size=12),
            position=BoundingBox(0, 80, 650, 15),
            semantic_role=SemanticRole.BODY
        ),
        
        # Functional overview
        TextContent(
            id="functions_1",
            text="""主な機能:
• 顧客データ取得機能 - GET /api/customers
• 顧客データ作成機能 - POST /api/customers  
• 顧客データ更新機能 - PUT /api/customers/{id}
• 顧客データ削除機能 - DELETE /api/customers/{id}
• 認証・認可機能 - OAuth 2.0対応
• レート制限機能 - 1分間に100リクエスト
• データ検索機能 - クエリパラメータによる絞り込み
• バッチ処理機能 - 複数データの一括操作""",
            formatting=TextFormatting(font_size=11),
            position=BoundingBox(0, 120, 500, 120),
            semantic_role=SemanticRole.BODY
        ),
        
        # Configuration parameters
        TextContent(
            id="config_1",
            text="""設定パラメータ:
api_version: APIバージョン (string) デフォルト: v2.1
base_url: ベースURL (string) デフォルト: https://api.example.com
timeout: タイムアウト時間 (number) デフォルト: 30
max_retries: 最大リトライ回数 (number) デフォルト: 3
rate_limit: レート制限 (number) デフォルト: 100
auth_method: 認証方式 (string) デフォルト: oauth2
response_format: レスポンス形式 (string) デフォルト: json
enable_logging: ログ出力有効 (boolean) デフォルト: true""",
            formatting=TextFormatting(font_size=10),
            position=BoundingBox(0, 280, 480, 100),
            semantic_role=SemanticRole.BODY
        ),
        
        # Additional technical details
        TextContent(
            id="tech_1",
            text="技術仕様: HTTP/1.1およびHTTP/2プロトコルをサポート。SSL/TLS暗号化必須。",
            formatting=TextFormatting(font_size=11),
            position=BoundingBox(0, 400, 450, 15),
            semantic_role=SemanticRole.BODY
        ),
        
        # Diagram caption
        TextContent(
            id="caption_1",
            text="図1: API アーキテクチャ図",
            formatting=TextFormatting(font_size=10, is_italic=True),
            position=BoundingBox(0, 450, 200, 12),
            semantic_role=SemanticRole.CAPTION
        )
    ]
    
    visual_elements = [
        VisualElement(
            id="architecture_diagram",
            type=VisualElementType.IMAGE,
            position=BoundingBox(0, 470, 500, 250),
            content={"diagram_type": "architecture", "components": ["client", "api_gateway", "database"]},
            relationships=[]
        )
    ]
    
    structure = DocumentStructure(
        sections=[],
        hierarchy={},
        page_count=1
    )
    
    return ParsedDocument(
        metadata=metadata,
        text_content=text_content,
        visual_elements=visual_elements,
        structure=structure
    )


def demonstrate_basic_extraction():
    """Demonstrate basic semantic extraction functionality."""
    print("=== Basic Semantic Extraction Demo ===\n")
    
    # Create sample document
    document = create_sample_document()
    
    # Initialize semantic extractor
    extractor = SemanticExtractor()
    
    # Create extraction configuration for all fields
    config = ExtractionConfig(
        target_fields=[
            FieldDefinition(
                name="document_title",
                type=FieldType.STRING,
                required=True,
                description="Document title",
                extraction_hints=["title", "タイトル", "仕様書"]
            ),
            FieldDefinition(
                name="document_purpose",
                type=FieldType.STRING,
                required=True,
                description="Document purpose",
                extraction_hints=["purpose", "目的", "概要"]
            ),
            FieldDefinition(
                name="functional_overview",
                type=FieldType.ARRAY,
                required=True,
                description="Functional overview",
                extraction_hints=["functions", "機能", "API"]
            ),
            FieldDefinition(
                name="parameters",
                type=FieldType.ARRAY,
                required=True,
                description="Configuration parameters",
                extraction_hints=["parameters", "設定", "config"]
            )
        ],
        confidence_threshold=0.6,
        fallback_strategy=FallbackStrategy.PARTIAL
    )
    
    # Extract semantic information
    semantic_info = extractor.extract_semantic_info(document, config)
    
    # Display results
    print(f"📄 Document Title: {semantic_info.document_title}")
    print(f"🎯 Purpose: {semantic_info.document_purpose}")
    print(f"📝 Summary: {semantic_info.document_summary}")
    
    print(f"\n🔧 Functions ({len(semantic_info.functional_overview)} items):")
    for i, func in enumerate(semantic_info.functional_overview[:5], 1):
        print(f"  {i}. {func}")
    
    print(f"\n⚙️ Parameters ({len(semantic_info.parameters)} items):")
    for param in semantic_info.parameters[:5]:
        print(f"  • {param.name}: {param.description}")
        if param.default_value:
            print(f"    Default: {param.default_value}")
    
    # Display confidence scores
    if "confidence_scores" in semantic_info.custom_fields:
        print(f"\n📊 Confidence Scores:")
        for field, score in semantic_info.custom_fields["confidence_scores"].items():
            print(f"  {field}: {score:.2f}")
    
    # Display processing metadata
    if "processing_metadata" in semantic_info.custom_fields:
        metadata = semantic_info.custom_fields["processing_metadata"]
        print(f"\n🔍 Processing Info:")
        print(f"  Methods used: {', '.join(metadata['extraction_methods_used'])}")
        print(f"  Confidence threshold: {metadata['confidence_threshold']}")
        print(f"  Visual correlation: {metadata['visual_correlation_enabled']}")
    
    return semantic_info


def demonstrate_targeted_extraction():
    """Demonstrate targeted extraction for specific fields."""
    print("\n\n=== Targeted Extraction Demo ===\n")
    
    document = create_sample_document()
    extractor = SemanticExtractor()
    
    # Extract only title and functions
    targeted_config = ExtractionConfig(
        target_fields=[
            FieldDefinition(
                name="document_title",
                type=FieldType.STRING,
                required=True,
                description="Document title",
                extraction_hints=[]
            ),
            FieldDefinition(
                name="functional_overview",
                type=FieldType.ARRAY,
                required=True,
                description="Functions only",
                extraction_hints=[]
            )
        ],
        confidence_threshold=0.7,
        fallback_strategy=FallbackStrategy.PARTIAL
    )
    
    targeted_info = extractor.extract_semantic_info(document, targeted_config)
    
    print("🎯 Targeted Extraction Results:")
    print(f"  Title: {targeted_info.document_title}")
    print(f"  Purpose: {targeted_info.document_purpose}")  # Should be None
    print(f"  Functions: {len(targeted_info.functional_overview) if targeted_info.functional_overview else 0} items")
    print(f"  Parameters: {len(targeted_info.parameters) if targeted_info.parameters else 0} items")
    print(f"  Summary: {'Yes' if targeted_info.document_summary else 'No'}")


def demonstrate_visual_correlation():
    """Demonstrate visual element correlation."""
    print("\n\n=== Visual Element Correlation Demo ===\n")
    
    document = create_sample_document()
    
    # Enable visual correlation
    config = SemanticExtractionConfig(enable_visual_correlation=True)
    extractor = SemanticExtractor(config)
    
    # Extract with visual correlation
    extraction_config = ExtractionConfig(
        target_fields=[
            FieldDefinition(name="document_title", type=FieldType.STRING, required=True, description="", extraction_hints=[])
        ],
        confidence_threshold=0.5,
        fallback_strategy=FallbackStrategy.PARTIAL
    )
    
    semantic_info = extractor.extract_semantic_info(document, extraction_config)
    
    # Display correlations
    if "element_correlations" in semantic_info.custom_fields:
        correlations = semantic_info.custom_fields["element_correlations"]
        print(f"🔗 Found {len(correlations)} visual correlations:")
        
        for correlation in correlations:
            print(f"  • {correlation.correlation_type}: {correlation.description}")
            print(f"    Confidence: {correlation.confidence:.2f}")
    else:
        print("🔗 No visual correlations found")


def demonstrate_error_handling():
    """Demonstrate error handling with incomplete data."""
    print("\n\n=== Error Handling Demo ===\n")
    
    # Create minimal document
    minimal_document = ParsedDocument(
        metadata=DocumentMetadata(
            file_name="minimal.txt",
            format=DocumentFormat.PDF,
            file_size=100
        ),
        text_content=[
            TextContent(
                id="minimal_1",
                text="Some basic text without clear structure.",
                formatting=TextFormatting(),
                position=BoundingBox(0, 0, 200, 15),
                semantic_role=SemanticRole.BODY
            )
        ],
        visual_elements=[],
        structure=DocumentStructure(sections=[], hierarchy={}, page_count=1)
    )
    
    extractor = SemanticExtractor()
    config = ExtractionConfig(
        target_fields=[
            FieldDefinition(name="document_title", type=FieldType.STRING, required=True, description="", extraction_hints=[]),
            FieldDefinition(name="parameters", type=FieldType.ARRAY, required=True, description="", extraction_hints=[])
        ],
        confidence_threshold=0.8,
        fallback_strategy=FallbackStrategy.PARTIAL
    )
    
    semantic_info = extractor.extract_semantic_info(minimal_document, config)
    
    print("⚠️ Extraction from minimal document:")
    print(f"  Title: {'Found' if semantic_info.document_title else 'Not found'}")
    print(f"  Purpose: {'Found' if semantic_info.document_purpose else 'Not found'}")
    print(f"  Functions: {len(semantic_info.functional_overview) if semantic_info.functional_overview else 0}")
    print(f"  Parameters: {len(semantic_info.parameters) if semantic_info.parameters else 0}")
    
    # Show confidence scores for available data
    if "confidence_scores" in semantic_info.custom_fields:
        print(f"  Confidence scores: {semantic_info.custom_fields['confidence_scores']}")


def export_results_to_json(semantic_info, filename="semantic_extraction_results.json"):
    """Export extraction results to JSON format."""
    print(f"\n\n=== Exporting Results to {filename} ===\n")
    
    # Convert to serializable format
    results = {
        "document_title": semantic_info.document_title,
        "document_purpose": semantic_info.document_purpose,
        "document_summary": semantic_info.document_summary,
        "functional_overview": semantic_info.functional_overview,
        "parameters": [
            {
                "name": param.name,
                "type": param.type,
                "description": param.description,
                "default_value": param.default_value,
                "constraints": param.constraints
            }
            for param in (semantic_info.parameters or [])
        ],
        "metadata": semantic_info.custom_fields
    }
    
    # Write to file
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    
    print(f"✅ Results exported to {filename}")
    print(f"📊 Total data size: {len(json.dumps(results, ensure_ascii=False))} characters")


def main():
    """Run all semantic extraction demonstrations."""
    print("🚀 Enhanced Semantic Information Extraction Demo")
    print("=" * 60)
    
    try:
        # Run demonstrations
        semantic_info = demonstrate_basic_extraction()
        demonstrate_targeted_extraction()
        demonstrate_visual_correlation()
        demonstrate_error_handling()
        
        # Export results
        export_results_to_json(semantic_info)
        
        print("\n✅ All demonstrations completed successfully!")
        print("\nKey Features Demonstrated:")
        print("  ✓ Document title extraction (Requirement 2.2)")
        print("  ✓ Document purpose extraction (Requirement 4.2)")
        print("  ✓ Functional overview extraction (Requirement 2.3)")
        print("  ✓ Parameter extraction (Requirement 2.4)")
        print("  ✓ Document summary generation (Requirement 4.2)")
        print("  ✓ Confidence scoring and metadata")
        print("  ✓ Visual element correlation")
        print("  ✓ Configurable field filtering")
        print("  ✓ Error handling and graceful degradation")
        
    except Exception as e:
        print(f"❌ Error during demonstration: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()