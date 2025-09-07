#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
日本語ドキュメント処理の実用的な使用例

このファイルには、日本語のドキュメントを処理するための
様々な使用例が含まれています。
"""

from pathlib import Path
from document_parser import DocumentParserLibrary, create_sample_config


def example_1_basic_japanese_document():
    """
    例1: 基本的な日本語ドキュメントの処理
    """
    print("=== 例1: 基本的な日本語ドキュメントの処理 ===")
    
    # ライブラリインスタンスを作成
    library = DocumentParserLibrary()
    
    # 日本語ドキュメント用の設定
    config = {
        "target_fields": [
            {
                "name": "document_title",
                "type": "string",
                "required": True,
                "description": "ドキュメントのタイトル",
                "extraction_hints": ["タイトル", "題名", "件名", "表題"]
            },
            {
                "name": "summary",
                "type": "string",
                "required": False,
                "description": "ドキュメントの要約",
                "extraction_hints": ["要約", "概要", "まとめ", "サマリー"]
            },
            {
                "name": "key_points",
                "type": "array",
                "required": False,
                "description": "重要なポイント",
                "extraction_hints": ["重要", "ポイント", "要点", "主要項目"]
            }
        ],
        "confidence_threshold": 0.6,
        "fallback_strategy": "partial"
    }
    
    # サンプルドキュメントを処理（実際のファイルパスに置き換えてください）
    # result = library.parse_document("sample_japanese_document.xlsx", config=config)
    
    print("設定が準備できました。実際のドキュメントファイルを指定して実行してください。")
    print("設定内容:")
    for field in config["target_fields"]:
        print(f"  - {field['name']}: {field['description']}")


def example_2_business_process_document():
    """
    例2: ビジネスプロセス文書の処理
    """
    print("\n=== 例2: ビジネスプロセス文書の処理 ===")
    
    library = DocumentParserLibrary()
    
    # ビジネスプロセス文書用の設定を使用
    config_path = "config_samples/business_process.json"
    
    # 設定ファイルが存在するかチェック
    if Path(config_path).exists():
        print(f"設定ファイル '{config_path}' を使用します")
        
        # 設定を検証
        is_valid, error_msg = library.validate_configuration(config_path=config_path)
        if is_valid:
            print("✓ 設定ファイルは有効です")
            # result = library.parse_document("business_process.xlsx", config_path=config_path)
        else:
            print(f"✗ 設定エラー: {error_msg}")
    else:
        print(f"設定ファイル '{config_path}' が見つかりません")


def example_3_technical_specification():
    """
    例3: 技術仕様書の処理
    """
    print("\n=== 例3: 技術仕様書の処理 ===")
    
    library = DocumentParserLibrary()
    
    # 技術仕様書用の日本語設定を使用
    config_path = "config_samples/technical_specification_jp.json"
    
    if Path(config_path).exists():
        print(f"技術仕様書用設定 '{config_path}' を使用します")
        
        # 複数のドキュメントを処理する例
        documents = [
            "specs/system_requirements.xlsx",
            "specs/api_specification.docx",
            "specs/database_design.pdf"
        ]
        
        print("処理対象ドキュメント:")
        for doc in documents:
            print(f"  - {doc}")
        
        # 実際の処理（ファイルが存在する場合）
        # results = library.parse_multiple_documents(
        #     file_paths=documents,
        #     config_path=config_path,
        #     output_directory="output/technical_specs"
        # )
        
        print("バッチ処理の準備が完了しました")
    else:
        print(f"設定ファイル '{config_path}' が見つかりません")


def example_4_error_handling_japanese():
    """
    例4: 日本語でのエラーハンドリング
    """
    print("\n=== 例4: 日本語でのエラーハンドリング ===")
    
    library = DocumentParserLibrary()
    
    # 存在しないファイルを処理してエラーハンドリングをテスト
    try:
        result = library.parse_document("存在しないファイル.xlsx")
        
        if hasattr(result, 'error_code'):
            print(f"エラーが発生しました:")
            print(f"  エラータイプ: {result.error_type}")
            print(f"  メッセージ: {result.message}")
            
            # 部分結果があるかチェック
            if hasattr(result, 'partial_results') and result.partial_results:
                print("  部分結果:")
                for field, value in result.partial_results.items():
                    print(f"    {field}: {value}")
            
            # 提案があるかチェック
            if hasattr(result, 'suggestions') and result.suggestions:
                print("  解決提案:")
                for suggestion in result.suggestions:
                    print(f"    - {suggestion}")
        
    except Exception as e:
        print(f"予期しないエラー: {e}")


def example_5_custom_japanese_config():
    """
    例5: カスタム日本語設定の作成
    """
    print("\n=== 例5: カスタム日本語設定の作成 ===")
    
    # 会議議事録用のカスタム設定
    meeting_config = {
        "_comment": "会議議事録用の抽出設定",
        "target_fields": [
            {
                "name": "meeting_title",
                "type": "string",
                "required": True,
                "description": "会議のタイトル",
                "extraction_hints": ["会議名", "ミーティング", "打ち合わせ", "会議タイトル"]
            },
            {
                "name": "meeting_date",
                "type": "string",
                "required": True,
                "description": "会議開催日",
                "extraction_hints": ["開催日", "日時", "実施日", "会議日"]
            },
            {
                "name": "attendees",
                "type": "array",
                "required": True,
                "description": "参加者リスト",
                "extraction_hints": ["参加者", "出席者", "メンバー", "参加メンバー"]
            },
            {
                "name": "agenda_items",
                "type": "array",
                "required": False,
                "description": "議題項目",
                "extraction_hints": ["議題", "アジェンダ", "検討事項", "討議事項"]
            },
            {
                "name": "decisions",
                "type": "array",
                "required": False,
                "description": "決定事項",
                "extraction_hints": ["決定事項", "決定", "合意事項", "結論"]
            },
            {
                "name": "action_items",
                "type": "array",
                "required": False,
                "description": "アクションアイテム",
                "extraction_hints": ["アクション", "TODO", "課題", "宿題", "次回までに"]
            },
            {
                "name": "next_meeting",
                "type": "object",
                "required": False,
                "description": "次回会議情報",
                "extraction_hints": ["次回", "次回会議", "次回予定", "フォローアップ"]
            }
        ],
        "document_type": "meeting_minutes",
        "confidence_threshold": 0.7,
        "fallback_strategy": "partial"
    }
    
    # 設定をファイルに保存
    import json
    config_file = "config_samples/meeting_minutes_jp.json"
    
    try:
        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump(meeting_config, f, ensure_ascii=False, indent=2)
        print(f"会議議事録用設定を '{config_file}' に保存しました")
        
        # 設定の内容を表示
        print("\n設定内容:")
        for field in meeting_config["target_fields"]:
            print(f"  - {field['name']}: {field['description']}")
            
    except Exception as e:
        print(f"設定ファイルの保存に失敗: {e}")


def example_6_batch_processing_with_progress():
    """
    例6: 進捗表示付きバッチ処理
    """
    print("\n=== 例6: 進捗表示付きバッチ処理 ===")
    
    library = DocumentParserLibrary()
    
    # 処理対象ファイルのリスト
    documents = [
        "documents/報告書1.xlsx",
        "documents/仕様書.docx", 
        "documents/マニュアル.pdf",
        "documents/議事録.xlsx"
    ]
    
    print(f"処理対象: {len(documents)}件のドキュメント")
    
    # 各ドキュメントを個別に処理して進捗を表示
    results = {}
    for i, doc_path in enumerate(documents, 1):
        print(f"\n[{i}/{len(documents)}] 処理中: {Path(doc_path).name}")
        
        try:
            # 実際の処理（ファイルが存在する場合）
            # result = library.parse_document(
            #     doc_path, 
            #     config_path="config_samples/japanese_document_template.json"
            # )
            # results[doc_path] = result
            
            print(f"  ✓ 完了: {Path(doc_path).name}")
            
        except Exception as e:
            print(f"  ✗ エラー: {Path(doc_path).name} - {e}")
            results[doc_path] = None
    
    print(f"\nバッチ処理完了: {len([r for r in results.values() if r is not None])}/{len(documents)}件成功")


def main():
    """
    すべての使用例を実行
    """
    print("日本語ドキュメント処理の使用例")
    print("=" * 50)
    
    # 各例を実行
    example_1_basic_japanese_document()
    example_2_business_process_document()
    example_3_technical_specification()
    example_4_error_handling_japanese()
    example_5_custom_japanese_config()
    example_6_batch_processing_with_progress()
    
    print("\n" + "=" * 50)
    print("すべての使用例が完了しました")
    print("\n実際にドキュメントを処理するには:")
    print("1. 適切な設定ファイルを選択または作成")
    print("2. ドキュメントファイルのパスを指定")
    print("3. parse_document()メソッドを呼び出し")


if __name__ == "__main__":
    main()