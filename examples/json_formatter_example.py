"""Example usage of JSON formatter."""

import json
from datetime import datetime
from document_parser.formatters import JSONFormatter
from document_parser.models.analysis import (
    SemanticInfo, ParameterInfo, ElementReference
)
from document_parser.models.config import (
    ExtractionConfig, FieldDefinition, FieldType, FallbackStrategy
)
from document_parser.models.document import BoundingBox


def main():
    """Demonstrate JSON formatter usage."""
    print("=== JSON Formatter Example ===\n")
    
    # Create sample semantic information (as would be extracted by AI processing)
    semantic_info = SemanticInfo(
        document_title="API仕様書 - ユーザー管理システム",
        document_purpose="ユーザー管理システムのREST API仕様を定義する",
        document_summary="ユーザーの作成、更新、削除、検索機能を提供するAPIの詳細仕様",
        functional_overview=[
            "ユーザー登録機能",
            "ユーザー情報更新機能", 
            "ユーザー検索機能",
            "ユーザー削除機能"
        ],
        parameters=[
            ParameterInfo(
                name="user_id",
                type="string",
                description="ユーザーの一意識別子",
                default_value=None,
                constraints=["UUID形式", "必須項目"]
            ),
            ParameterInfo(
                name="email",
                type="string", 
                description="ユーザーのメールアドレス",
                default_value=None,
                constraints=["メール形式", "一意制約"]
            ),
            ParameterInfo(
                name="age",
                type="number",
                description="ユーザーの年齢",
                default_value=0,
                constraints=["0以上", "150以下"]
            )
        ],
        custom_fields={
            "api_version": "v1.2.0",
            "endpoints": [
                "/api/users",
                "/api/users/{id}",
                "/api/users/search"
            ],
            "authentication": {
                "type": "Bearer Token",
                "required": True
            }
        }
    )
    
    # Create extraction configuration
    config = ExtractionConfig(
        target_fields=[
            FieldDefinition(
                name="title",
                type=FieldType.STRING,
                required=True,
                description="ドキュメントのタイトル",
                extraction_hints=["title", "タイトル", "件名"]
            ),
            FieldDefinition(
                name="purpose",
                type=FieldType.STRING,
                required=True,
                description="ドキュメントの目的",
                extraction_hints=["purpose", "目的", "概要"]
            ),
            FieldDefinition(
                name="summary",
                type=FieldType.STRING,
                required=False,
                description="ドキュメントの要約",
                extraction_hints=["summary", "要約", "まとめ"]
            ),
            FieldDefinition(
                name="functions",
                type=FieldType.ARRAY,
                required=False,
                description="機能一覧",
                extraction_hints=["function", "機能", "feature"]
            ),
            FieldDefinition(
                name="parameters",
                type=FieldType.ARRAY,
                required=False,
                description="パラメータ一覧",
                extraction_hints=["parameter", "パラメータ", "param"]
            ),
            FieldDefinition(
                name="api_version",
                type=FieldType.STRING,
                required=False,
                description="APIバージョン",
                extraction_hints=["version", "バージョン", "api_version"]
            ),
            FieldDefinition(
                name="endpoints",
                type=FieldType.ARRAY,
                required=False,
                description="APIエンドポイント一覧",
                extraction_hints=["endpoint", "エンドポイント", "url"]
            ),
            FieldDefinition(
                name="authentication",
                type=FieldType.OBJECT,
                required=False,
                description="認証情報",
                extraction_hints=["auth", "authentication", "認証"]
            )
        ],
        document_type="api_specification",
        confidence_threshold=0.7,
        fallback_strategy=FallbackStrategy.PARTIAL
    )
    
    # Create JSON formatter
    formatter = JSONFormatter(version="1.0.0")
    
    print("1. Formatting semantic information...")
    formatted_output = formatter.format(semantic_info, config)
    
    # Fill in document info (normally done by the main processing pipeline)
    formatted_output.document_info.file_name = "api_spec.docx"
    formatted_output.document_info.format = "word"
    formatted_output.document_info.size = 2048
    formatted_output.metadata.processing_time = 1.25
    
    print("2. Extracted data:")
    for field_name, value in formatted_output.extracted_data.items():
        print(f"   {field_name}: {value}")
    
    print("\n3. Confidence scores:")
    for score in formatted_output.confidence:
        print(f"   {score.field_name}: {score.score:.2f} ({score.method})")
    
    print("\n4. Validating output...")
    validation_result = formatter.validate(formatted_output)
    
    if validation_result.is_valid:
        print("   ✓ Validation passed")
    else:
        print("   ✗ Validation failed")
        for error in validation_result.errors:
            print(f"     Error: {error}")
    
    if validation_result.warnings:
        print("   Warnings:")
        for warning in validation_result.warnings:
            print(f"     Warning: {warning}")
    
    print("\n5. Converting to JSON...")
    json_output = formatter.to_json(formatted_output, indent=2)
    
    print("JSON Output (first 500 characters):")
    print(json_output[:500] + "..." if len(json_output) > 500 else json_output)
    
    # Save to file
    with open("formatted_output.json", "w", encoding="utf-8") as f:
        f.write(json_output)
    
    print(f"\n6. Full JSON output saved to 'formatted_output.json'")
    
    # Demonstrate compact JSON
    print("\n7. Compact JSON format:")
    compact_json = formatter.to_json(formatted_output, indent=None)
    print(f"Compact size: {len(compact_json)} characters")
    print(f"Formatted size: {len(json_output)} characters")
    
    print("\n=== Example completed ===")


if __name__ == "__main__":
    main()