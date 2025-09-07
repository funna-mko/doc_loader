#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
日本語ドキュメント処理のエラーハンドリング例

様々なエラーケースとその対処法を示します。
"""

import json
from pathlib import Path
from document_parser import DocumentParserLibrary
from document_parser.utils.exceptions import (
    DocumentParserError,
    UnsupportedFormatError,
    ParseError,
    ConfigurationError,
    ExtractionError,
    ValidationError
)


class JapaneseErrorHandler:
    """
    日本語対応エラーハンドラー
    """
    
    def __init__(self):
        self.library = DocumentParserLibrary()
        self.error_messages = {
            'UnsupportedFormatError': 'サポートされていないファイル形式です',
            'ParseError': 'ドキュメントの解析に失敗しました',
            'ConfigurationError': '設定ファイルにエラーがあります',
            'ExtractionError': '情報の抽出に失敗しました',
            'ValidationError': '出力の検証に失敗しました',
            'FileNotFoundError': 'ファイルが見つかりません',
            'PermissionError': 'ファイルへのアクセス権限がありません'
        }
    
    def handle_document_processing(self, file_path: str, config_path: str = None) -> dict:
        """
        ドキュメント処理のエラーハンドリング
        
        Args:
            file_path: 処理するファイルのパス
            config_path: 設定ファイルのパス
            
        Returns:
            処理結果とエラー情報
        """
        result = {
            'file_path': file_path,
            'status': 'unknown',
            'data': None,
            'error': None,
            'suggestions': []
        }
        
        try:
            # ファイルの存在確認
            if not Path(file_path).exists():
                raise FileNotFoundError(f"ファイルが見つかりません: {file_path}")
            
            # 設定ファイルの検証（指定されている場合）
            if config_path:
                is_valid, error_msg = self.library.validate_configuration(config_path=config_path)
                if not is_valid:
                    raise ConfigurationError(f"設定エラー: {error_msg}")
            
            # ドキュメントを処理
            parse_result = self.library.parse_document(
                file_path=file_path,
                config_path=config_path
            )
            
            if hasattr(parse_result, 'extracted_data'):
                result['status'] = 'success'
                result['data'] = parse_result.extracted_data
                print(f"✓ 処理成功: {Path(file_path).name}")
                
            elif hasattr(parse_result, 'error_code'):
                result['status'] = 'partial_success'
                result['error'] = {
                    'code': parse_result.error_code,
                    'type': parse_result.error_type,
                    'message': parse_result.message
                }
                
                # 部分結果があるかチェック
                if hasattr(parse_result, 'partial_results') and parse_result.partial_results:
                    result['data'] = parse_result.partial_results
                    print(f"△ 部分的に成功: {Path(file_path).name}")
                    print(f"  エラー: {parse_result.message}")
                    print(f"  部分結果: {len(parse_result.partial_results)}フィールド")
                else:
                    result['status'] = 'failed'
                    print(f"✗ 処理失敗: {Path(file_path).name}")
                    print(f"  エラー: {parse_result.message}")
                
                # 提案があるかチェック
                if hasattr(parse_result, 'suggestions') and parse_result.suggestions:
                    result['suggestions'] = parse_result.suggestions
                    print("  提案:")
                    for suggestion in parse_result.suggestions:
                        print(f"    - {suggestion}")
            
        except UnsupportedFormatError as e:
            result['status'] = 'failed'
            result['error'] = self._format_error('UnsupportedFormatError', str(e))
            result['suggestions'] = [
                "サポートされている形式（.xlsx, .docx, .pdf）に変換してください",
                "ファイル拡張子が正しいか確認してください"
            ]
            print(f"✗ {self.error_messages['UnsupportedFormatError']}: {Path(file_path).name}")
            
        except ParseError as e:
            result['status'] = 'failed'
            result['error'] = self._format_error('ParseError', str(e))
            result['suggestions'] = [
                "ファイルが破損していないか確認してください",
                "ファイルがパスワード保護されていないか確認してください",
                "別のアプリケーションでファイルが開かれていないか確認してください"
            ]
            print(f"✗ {self.error_messages['ParseError']}: {Path(file_path).name}")
            
        except ConfigurationError as e:
            result['status'] = 'failed'
            result['error'] = self._format_error('ConfigurationError', str(e))
            result['suggestions'] = [
                "設定ファイルのJSON形式が正しいか確認してください",
                "必須フィールドが定義されているか確認してください",
                "サンプル設定ファイルを参考にしてください"
            ]
            print(f"✗ {self.error_messages['ConfigurationError']}")
            
        except FileNotFoundError as e:
            result['status'] = 'failed'
            result['error'] = self._format_error('FileNotFoundError', str(e))
            result['suggestions'] = [
                "ファイルパスが正しいか確認してください",
                "ファイルが存在するか確認してください",
                "相対パスではなく絶対パスを使用してみてください"
            ]
            print(f"✗ {self.error_messages['FileNotFoundError']}: {file_path}")
            
        except PermissionError as e:
            result['status'] = 'failed'
            result['error'] = self._format_error('PermissionError', str(e))
            result['suggestions'] = [
                "ファイルの読み取り権限があるか確認してください",
                "管理者権限で実行してみてください",
                "ファイルが他のアプリケーションで使用されていないか確認してください"
            ]
            print(f"✗ {self.error_messages['PermissionError']}: {Path(file_path).name}")
            
        except Exception as e:
            result['status'] = 'failed'
            result['error'] = self._format_error('UnknownError', str(e))
            result['suggestions'] = [
                "ログファイルを確認してください",
                "サポートに問い合わせてください"
            ]
            print(f"✗ 予期しないエラー: {Path(file_path).name} - {str(e)}")
        
        return result
    
    def _format_error(self, error_type: str, message: str) -> dict:
        """
        エラー情報をフォーマット
        """
        return {
            'type': error_type,
            'message': message,
            'japanese_message': self.error_messages.get(error_type, '不明なエラー')
        }


def example_1_file_not_found():
    """
    例1: ファイルが見つからない場合
    """
    print("=== 例1: ファイルが見つからない場合 ===")
    
    handler = JapaneseErrorHandler()
    result = handler.handle_document_processing("存在しないファイル.xlsx")
    
    print(f"ステータス: {result['status']}")
    if result['suggestions']:
        print("提案された解決策:")
        for suggestion in result['suggestions']:
            print(f"  - {suggestion}")
    print()


def example_2_unsupported_format():
    """
    例2: サポートされていない形式
    """
    print("=== 例2: サポートされていない形式 ===")
    
    # 一時的にサポートされていない形式のファイルを作成
    unsupported_file = "test_file.txt"
    try:
        with open(unsupported_file, 'w', encoding='utf-8') as f:
            f.write("これはテキストファイルです")
        
        handler = JapaneseErrorHandler()
        result = handler.handle_document_processing(unsupported_file)
        
        print(f"ステータス: {result['status']}")
        if result['error']:
            print(f"エラー: {result['error']['japanese_message']}")
        
    finally:
        # テストファイルを削除
        if Path(unsupported_file).exists():
            Path(unsupported_file).unlink()
    print()


def example_3_invalid_config():
    """
    例3: 無効な設定ファイル
    """
    print("=== 例3: 無効な設定ファイル ===")
    
    # 無効な設定ファイルを作成
    invalid_config = "invalid_config.json"
    try:
        with open(invalid_config, 'w', encoding='utf-8') as f:
            f.write('{"invalid": json}')  # 無効なJSON
        
        handler = JapaneseErrorHandler()
        result = handler.handle_document_processing(
            "test_document.xlsx",  # 存在しないファイルでもOK（設定チェックが先に実行される）
            config_path=invalid_config
        )
        
        print(f"ステータス: {result['status']}")
        if result['error']:
            print(f"エラー: {result['error']['japanese_message']}")
        
    finally:
        # テストファイルを削除
        if Path(invalid_config).exists():
            Path(invalid_config).unlink()
    print()


def example_4_recovery_strategies():
    """
    例4: エラー回復戦略
    """
    print("=== 例4: エラー回復戦略 ===")
    
    handler = JapaneseErrorHandler()
    
    # 複数のファイルを処理し、エラーがあっても継続
    test_files = [
        "documents/正常なファイル.xlsx",
        "documents/存在しないファイル.docx",
        "documents/破損したファイル.pdf",
        "documents/別の正常なファイル.xlsx"
    ]
    
    successful_results = []
    failed_results = []
    
    for file_path in test_files:
        print(f"処理中: {Path(file_path).name}")
        result = handler.handle_document_processing(file_path)
        
        if result['status'] == 'success':
            successful_results.append(result)
        elif result['status'] == 'partial_success':
            successful_results.append(result)  # 部分成功も成功として扱う
            print("  → 部分的な結果を保存")
        else:
            failed_results.append(result)
            print("  → エラーをログに記録")
        
        print()
    
    # 結果のサマリー
    print(f"処理結果: 成功 {len(successful_results)}件, 失敗 {len(failed_results)}件")
    
    # 成功した結果を保存
    if successful_results:
        output_file = "output/recovered_results.json"
        Path("output").mkdir(exist_ok=True)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(successful_results, f, ensure_ascii=False, indent=2)
        print(f"成功した結果を保存: {output_file}")


def example_5_detailed_error_logging():
    """
    例5: 詳細なエラーログ
    """
    print("=== 例5: 詳細なエラーログ ===")
    
    import logging
    from datetime import datetime
    
    # ログ設定
    log_file = f"logs/error_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    Path("logs").mkdir(exist_ok=True)
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler()
        ]
    )
    
    handler = JapaneseErrorHandler()
    
    # テストファイルでエラーログを生成
    test_cases = [
        ("存在しないファイル.xlsx", None),
        ("test.txt", None),  # サポートされていない形式
        ("documents/テストファイル.xlsx", "存在しない設定.json")
    ]
    
    for file_path, config_path in test_cases:
        logging.info(f"処理開始: {file_path}")
        
        result = handler.handle_document_processing(file_path, config_path)
        
        if result['status'] == 'success':
            logging.info(f"処理成功: {file_path}")
        else:
            logging.error(f"処理失敗: {file_path}")
            if result['error']:
                logging.error(f"エラー詳細: {result['error']}")
            if result['suggestions']:
                logging.info(f"提案: {result['suggestions']}")
    
    print(f"詳細なログを保存: {log_file}")


def main():
    """
    エラーハンドリングの例を実行
    """
    print("日本語ドキュメント処理のエラーハンドリング例")
    print("=" * 60)
    
    example_1_file_not_found()
    example_2_unsupported_format()
    example_3_invalid_config()
    example_4_recovery_strategies()
    example_5_detailed_error_logging()
    
    print("=" * 60)
    print("エラーハンドリングの例が完了しました")
    print("\n実用的なエラーハンドリングのポイント:")
    print("1. 適切な例外キャッチと分類")
    print("2. ユーザーフレンドリーなエラーメッセージ")
    print("3. 具体的な解決提案の提供")
    print("4. 部分結果の活用")
    print("5. 詳細なログ記録")


if __name__ == "__main__":
    main()