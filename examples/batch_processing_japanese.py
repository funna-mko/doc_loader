#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
日本語ドキュメントのバッチ処理例

複数の日本語ドキュメントを効率的に処理する方法を示します。
"""

import json
import time
from pathlib import Path
from typing import Dict, List, Any
from document_parser import DocumentParserLibrary


class JapaneseBatchProcessor:
    """
    日本語ドキュメント用バッチ処理クラス
    """
    
    def __init__(self, config_path: str = None):
        """
        初期化
        
        Args:
            config_path: 使用する設定ファイルのパス
        """
        self.library = DocumentParserLibrary()
        self.config_path = config_path or "config_samples/japanese_document_template.json"
        self.results = {}
        
    def process_documents(self, file_paths: List[str], output_dir: str = "output") -> Dict[str, Any]:
        """
        複数ドキュメントを処理
        
        Args:
            file_paths: 処理するファイルパスのリスト
            output_dir: 出力ディレクトリ
            
        Returns:
            処理結果の辞書
        """
        print(f"バッチ処理開始: {len(file_paths)}件のドキュメント")
        print(f"使用設定: {self.config_path}")
        print(f"出力先: {output_dir}")
        print("-" * 50)
        
        # 出力ディレクトリを作成
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        start_time = time.time()
        successful_count = 0
        
        for i, file_path in enumerate(file_paths, 1):
            file_name = Path(file_path).name
            print(f"[{i:2d}/{len(file_paths)}] 処理中: {file_name}")
            
            try:
                # ドキュメントを処理
                result = self.library.parse_document(
                    file_path=file_path,
                    config_path=self.config_path
                )
                
                if hasattr(result, 'extracted_data'):
                    # 成功した場合
                    print(f"         ✓ 抽出成功")
                    
                    # 結果をファイルに保存
                    output_file = output_path / f"{Path(file_path).stem}_extracted.json"
                    self._save_result(result.extracted_data, output_file)
                    
                    self.results[file_path] = {
                        'status': 'success',
                        'data': result.extracted_data,
                        'output_file': str(output_file)
                    }
                    successful_count += 1
                    
                    # 抽出されたフィールドを表示
                    self._display_extracted_fields(result.extracted_data)
                    
                elif hasattr(result, 'error_code'):
                    # エラーが発生した場合
                    print(f"         ✗ エラー: {result.message}")
                    
                    self.results[file_path] = {
                        'status': 'error',
                        'error': result.message,
                        'error_type': result.error_type if hasattr(result, 'error_type') else 'unknown'
                    }
                    
                    # 部分結果があれば保存
                    if hasattr(result, 'partial_results') and result.partial_results:
                        print(f"         → 部分結果あり")
                        output_file = output_path / f"{Path(file_path).stem}_partial.json"
                        self._save_result(result.partial_results, output_file)
                        self.results[file_path]['partial_output_file'] = str(output_file)
                
            except Exception as e:
                print(f"         ✗ 予期しないエラー: {str(e)}")
                self.results[file_path] = {
                    'status': 'exception',
                    'error': str(e)
                }
            
            print()  # 空行を追加
        
        # 処理結果のサマリーを表示
        elapsed_time = time.time() - start_time
        self._display_summary(successful_count, len(file_paths), elapsed_time)
        
        # 処理結果をファイルに保存
        summary_file = output_path / "batch_processing_summary.json"
        self._save_summary(summary_file)
        
        return self.results
    
    def _save_result(self, data: Dict[str, Any], output_file: Path):
        """
        結果をJSONファイルに保存
        """
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"         警告: 結果の保存に失敗 - {e}")
    
    def _display_extracted_fields(self, data: Dict[str, Any]):
        """
        抽出されたフィールドを表示
        """
        for field_name, value in data.items():
            if isinstance(value, str) and len(value) > 50:
                display_value = value[:47] + "..."
            elif isinstance(value, list) and len(value) > 3:
                display_value = f"[{len(value)}項目]"
            elif isinstance(value, dict):
                display_value = f"{{...}} ({len(value)}キー)"
            else:
                display_value = str(value)
            
            print(f"           {field_name}: {display_value}")
    
    def _display_summary(self, successful: int, total: int, elapsed_time: float):
        """
        処理結果のサマリーを表示
        """
        print("=" * 50)
        print("バッチ処理完了")
        print(f"成功: {successful}/{total}件 ({successful/total*100:.1f}%)")
        print(f"処理時間: {elapsed_time:.2f}秒")
        print(f"平均処理時間: {elapsed_time/total:.2f}秒/件")
        
        # エラーの内訳を表示
        error_types = {}
        for result in self.results.values():
            if result['status'] != 'success':
                error_type = result.get('error_type', result['status'])
                error_types[error_type] = error_types.get(error_type, 0) + 1
        
        if error_types:
            print("\nエラー内訳:")
            for error_type, count in error_types.items():
                print(f"  {error_type}: {count}件")
    
    def _save_summary(self, summary_file: Path):
        """
        処理サマリーをファイルに保存
        """
        summary = {
            'processing_time': time.strftime('%Y-%m-%d %H:%M:%S'),
            'config_used': self.config_path,
            'total_documents': len(self.results),
            'successful_documents': len([r for r in self.results.values() if r['status'] == 'success']),
            'results': self.results
        }
        
        try:
            with open(summary_file, 'w', encoding='utf-8') as f:
                json.dump(summary, f, ensure_ascii=False, indent=2)
            print(f"処理サマリーを保存: {summary_file}")
        except Exception as e:
            print(f"サマリーの保存に失敗: {e}")


def example_business_documents():
    """
    ビジネス文書のバッチ処理例
    """
    print("=== ビジネス文書のバッチ処理例 ===")
    
    # 処理対象ファイル（実際のファイルパスに置き換えてください）
    business_documents = [
        "documents/business/月次売上報告書.xlsx",
        "documents/business/四半期業績レビュー.docx",
        "documents/business/年間事業計画.pdf",
        "documents/business/競合分析資料.xlsx",
        "documents/business/マーケティング戦略.docx"
    ]
    
    # バッチ処理を実行
    processor = JapaneseBatchProcessor("config_samples/business_process.json")
    results = processor.process_documents(
        file_paths=business_documents,
        output_dir="output/business_batch"
    )
    
    return results


def example_technical_documents():
    """
    技術文書のバッチ処理例
    """
    print("=== 技術文書のバッチ処理例 ===")
    
    # 処理対象ファイル
    technical_documents = [
        "documents/technical/システム要件定義書.xlsx",
        "documents/technical/API仕様書.docx",
        "documents/technical/データベース設計書.pdf",
        "documents/technical/テスト計画書.xlsx",
        "documents/technical/運用手順書.docx"
    ]
    
    # 技術仕様書用設定でバッチ処理
    processor = JapaneseBatchProcessor("config_samples/technical_specification_jp.json")
    results = processor.process_documents(
        file_paths=technical_documents,
        output_dir="output/technical_batch"
    )
    
    return results


def example_mixed_documents():
    """
    混合文書タイプのバッチ処理例
    """
    print("=== 混合文書タイプのバッチ処理例 ===")
    
    # 様々なタイプの文書
    mixed_documents = [
        "documents/会議議事録_2024年1月.xlsx",
        "documents/プロジェクト提案書.docx",
        "documents/研修資料.pdf",
        "documents/品質管理マニュアル.xlsx",
        "documents/お客様アンケート結果.docx"
    ]
    
    # 汎用設定でバッチ処理
    processor = JapaneseBatchProcessor("config_samples/japanese_document_template.json")
    results = processor.process_documents(
        file_paths=mixed_documents,
        output_dir="output/mixed_batch"
    )
    
    return results


def main():
    """
    バッチ処理の使用例を実行
    """
    print("日本語ドキュメントのバッチ処理例")
    print("=" * 60)
    
    # 注意事項を表示
    print("注意: この例では実際のファイルパスを使用しています。")
    print("実行前に、適切なドキュメントファイルを準備してください。")
    print()
    
    # 各例を実行（実際のファイルがある場合のみ）
    try:
        # example_business_documents()
        # example_technical_documents()
        # example_mixed_documents()
        
        print("バッチ処理の例が準備されました。")
        print("実際のドキュメントファイルを配置して、コメントアウトを解除してください。")
        
    except Exception as e:
        print(f"エラーが発生しました: {e}")
        print("ファイルパスを確認して再実行してください。")


if __name__ == "__main__":
    main()