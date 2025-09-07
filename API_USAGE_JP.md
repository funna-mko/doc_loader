# ドキュメントパーサーライブラリ API使用ガイド

このドキュメントでは、ドキュメントパーサーライブラリの詳細なAPI使用方法を日本語で説明します。

## 目次

1. [基本的な使用方法](#基本的な使用方法)
2. [メインクラス](#メインクラス)
3. [設定オプション](#設定オプション)
4. [エラーハンドリング](#エラーハンドリング)
5. [高度な使用方法](#高度な使用方法)
6. [実用例](#実用例)

## 基本的な使用方法

### インポートとインスタンス作成

```python
from document_parser import DocumentParserLibrary

# ライブラリインスタンスを作成
library = DocumentParserLibrary()
```

### シンプルなドキュメント処理

```python
# デフォルト設定でドキュメントを処理
result = library.parse_document("document.xlsx")

# 結果を確認
if hasattr(result, 'extracted_data'):
    print("処理成功!")
    print(f"タイトル: {result.extracted_data.get('document_title')}")
else:
    print(f"処理失敗: {result.message}")
```

## メインクラス

### DocumentParserLibrary

メインのライブラリクラスです。すべての機能にアクセスできます。

#### コンストラクタ

```python
DocumentParserLibrary(ai_config=None, custom_parsers=None)
```

**パラメータ:**
- `ai_config` (AIProcessingConfig, optional): AI処理の設定
- `custom_parsers` (dict, optional): カスタムパーサーの辞書

#### 主要メソッド

##### parse_document()

単一のドキュメントを処理します。

```python
parse_document(
    file_path: str,
    config: dict = None,
    config_path: str = None,
    output_path: str = None
) -> ParseResult
```

**パラメータ:**
- `file_path` (str): 処理するファイルのパス
- `config` (dict, optional): 抽出設定の辞書
- `config_path` (str, optional): 設定ファイルのパス
- `output_path` (str, optional): 結果を保存するファイルパス

**戻り値:**
- `ParseResult`: 処理結果オブジェクト

**使用例:**

```python
# 設定辞書を使用
config = {
    "target_fields": [
        {
            "name": "title",
            "type": "string",
            "required": True,
            "description": "ドキュメントタイトル",
            "extraction_hints": ["タイトル", "題名"]
        }
    ]
}
result = library.parse_document("document.xlsx", config=config)

# 設定ファイルを使用
result = library.parse_document(
    "document.xlsx", 
    config_path="config.json",
    output_path="output.json"
)
```

##### parse_multiple_documents()

複数のドキュメントをバッチ処理します。

```python
parse_multiple_documents(
    file_paths: List[str],
    config: dict = None,
    config_path: str = None,
    output_directory: str = None
) -> Dict[str, ParseResult]
```

**パラメータ:**
- `file_paths` (List[str]): 処理するファイルパスのリスト
- `config` (dict, optional): 抽出設定の辞書
- `config_path` (str, optional): 設定ファイルのパス
- `output_directory` (str, optional): 結果を保存するディレクトリ

**戻り値:**
- `Dict[str, ParseResult]`: ファイルパスをキーとした結果の辞書

**使用例:**

```python
files = ["doc1.xlsx", "doc2.docx", "doc3.pdf"]
results = library.parse_multiple_documents(
    file_paths=files,
    config_path="config.json",
    output_directory="output/"
)

for file_path, result in results.items():
    if hasattr(result, 'extracted_data'):
        print(f"✓ {file_path}: 処理成功")
    else:
        print(f"✗ {file_path}: {result.message}")
```

##### validate_configuration()

設定ファイルまたは設定辞書を検証します。

```python
validate_configuration(
    config: dict = None,
    config_path: str = None
) -> Tuple[bool, str]
```

**パラメータ:**
- `config` (dict, optional): 検証する設定辞書
- `config_path` (str, optional): 検証する設定ファイルのパス

**戻り値:**
- `Tuple[bool, str]`: (有効かどうか, エラーメッセージ)

**使用例:**

```python
# 設定ファイルを検証
is_valid, error_msg = library.validate_configuration(
    config_path="my_config.json"
)

if is_valid:
    print("設定は有効です")
else:
    print(f"設定エラー: {error_msg}")
```

##### get_processing_capabilities()

ライブラリの処理能力を取得します。

```python
get_processing_capabilities() -> Dict[str, Any]
```

**戻り値:**
- `Dict[str, Any]`: 処理能力の情報

**使用例:**

```python
capabilities = library.get_processing_capabilities()
print(f"バージョン: {capabilities['library_version']}")
print(f"対応形式: {capabilities['supported_formats']}")
print(f"AI機能: {capabilities['ai_features']}")
```

## 設定オプション

### 基本設定構造

```json
{
  "target_fields": [
    {
      "name": "フィールド名",
      "type": "データ型",
      "required": true/false,
      "description": "フィールドの説明",
      "extraction_hints": ["キーワード1", "キーワード2"]
    }
  ],
  "document_type": "ドキュメントタイプ",
  "confidence_threshold": 0.0-1.0,
  "fallback_strategy": "エラー戦略"
}
```

### フィールド定義

#### データ型

- `"string"`: 文字列
- `"number"`: 数値
- `"array"`: 配列
- `"object"`: オブジェクト

#### 抽出ヒント

関連するキーワードを指定して抽出精度を向上させます。

```json
{
  "name": "document_title",
  "extraction_hints": [
    "タイトル", "題名", "件名", "表題",
    "title", "heading", "subject"
  ]
}
```

### ドキュメントタイプ

- `"general"`: 一般的なドキュメント
- `"technical_specification"`: 技術仕様書
- `"business_process"`: ビジネスプロセス文書
- `"meeting_minutes"`: 会議議事録
- `"project_proposal"`: プロジェクト提案書
- `"training_material"`: 研修資料

### フォールバック戦略

- `"error"`: エラー時に処理を停止
- `"partial"`: 部分結果を返す
- `"skip"`: エラーフィールドをスキップ

## エラーハンドリング

### 例外タイプ

```python
from document_parser.utils.exceptions import (
    DocumentParserError,      # ベース例外
    UnsupportedFormatError,   # サポートされていない形式
    ParseError,               # 解析エラー
    ConfigurationError,       # 設定エラー
    ExtractionError,          # 抽出エラー
    ValidationError           # 検証エラー
)
```

### エラーハンドリングの例

```python
try:
    result = library.parse_document("document.xlsx")
    
    if hasattr(result, 'extracted_data'):
        # 成功
        print("処理成功")
        data = result.extracted_data
        
    elif hasattr(result, 'error_code'):
        # エラーだが結果オブジェクトが返された
        print(f"エラー: {result.message}")
        
        # 部分結果があるかチェック
        if hasattr(result, 'partial_results'):
            print("部分結果を使用")
            data = result.partial_results
        
        # 提案があるかチェック
        if hasattr(result, 'suggestions'):
            print("解決提案:")
            for suggestion in result.suggestions:
                print(f"  - {suggestion}")

except UnsupportedFormatError as e:
    print(f"サポートされていない形式: {e}")
except ParseError as e:
    print(f"解析エラー: {e}")
except ConfigurationError as e:
    print(f"設定エラー: {e}")
except Exception as e:
    print(f"予期しないエラー: {e}")
```

## 高度な使用方法

### AI処理設定のカスタマイズ

```python
from document_parser.ai.processing_engine import AIProcessingConfig

# AI設定を作成
ai_config = AIProcessingConfig(
    enable_element_correlation=True,    # 要素関連付けを有効
    enable_advanced_nlp=True,          # 高度なNLP処理を有効
    confidence_threshold=0.8,          # 信頼度閾値
    max_processing_time=120.0          # 最大処理時間（秒）
)

# カスタムAI設定でライブラリを作成
library = DocumentParserLibrary(ai_config=ai_config)
```

### カスタムパーサーの追加

```python
from document_parser.parsers.interface import IDocumentParser

class CustomParser(IDocumentParser):
    def can_parse(self, file_path: str) -> bool:
        return file_path.endswith('.custom')
    
    def parse(self, file_path: str) -> ParsedDocument:
        # カスタム解析ロジック
        pass

# カスタムパーサーを登録
custom_parsers = {
    'custom': CustomParser()
}
library = DocumentParserLibrary(custom_parsers=custom_parsers)
```

### 進捗コールバック

```python
def progress_callback(current: int, total: int, message: str):
    print(f"進捗: {current}/{total} - {message}")

# バッチ処理で進捗を監視
results = library.parse_multiple_documents(
    file_paths=files,
    progress_callback=progress_callback
)
```

## 実用例

### 1. 会議議事録の一括処理

```python
import glob
from pathlib import Path

# 会議議事録ファイルを検索
meeting_files = glob.glob("meetings/*.xlsx")

# 会議議事録用設定
config = {
    "target_fields": [
        {
            "name": "meeting_title",
            "type": "string",
            "required": True,
            "description": "会議タイトル",
            "extraction_hints": ["会議名", "ミーティング"]
        },
        {
            "name": "attendees",
            "type": "array",
            "required": True,
            "description": "参加者",
            "extraction_hints": ["参加者", "出席者"]
        },
        {
            "name": "decisions",
            "type": "array",
            "required": False,
            "description": "決定事項",
            "extraction_hints": ["決定事項", "決定"]
        }
    ],
    "confidence_threshold": 0.7,
    "fallback_strategy": "partial"
}

# 一括処理
library = DocumentParserLibrary()
results = library.parse_multiple_documents(
    file_paths=meeting_files,
    config=config,
    output_directory="output/meetings"
)

# 結果をまとめて表示
for file_path, result in results.items():
    filename = Path(file_path).name
    if hasattr(result, 'extracted_data'):
        data = result.extracted_data
        print(f"✓ {filename}")
        print(f"  会議: {data.get('meeting_title', 'N/A')}")
        print(f"  参加者: {len(data.get('attendees', []))}名")
        print(f"  決定事項: {len(data.get('decisions', []))}件")
    else:
        print(f"✗ {filename}: {result.message}")
```

### 2. 技術仕様書の構造化

```python
# 技術仕様書用の詳細設定
tech_config = {
    "target_fields": [
        {
            "name": "system_name",
            "type": "string",
            "required": True,
            "description": "システム名",
            "extraction_hints": ["システム名", "プロダクト名"]
        },
        {
            "name": "functional_requirements",
            "type": "array",
            "required": True,
            "description": "機能要件",
            "extraction_hints": ["機能要件", "機能", "要件"]
        },
        {
            "name": "architecture",
            "type": "object",
            "required": False,
            "description": "アーキテクチャ",
            "extraction_hints": ["アーキテクチャ", "構成", "構造"]
        },
        {
            "name": "technologies",
            "type": "array",
            "required": False,
            "description": "使用技術",
            "extraction_hints": ["技術", "ツール", "フレームワーク"]
        }
    ],
    "document_type": "technical_specification",
    "confidence_threshold": 0.8,
    "fallback_strategy": "partial"
}

# 処理実行
result = library.parse_document(
    "technical_spec.docx",
    config=tech_config,
    output_path="output/tech_spec_structured.json"
)

if hasattr(result, 'extracted_data'):
    data = result.extracted_data
    
    # 構造化された情報を表示
    print(f"システム名: {data.get('system_name')}")
    
    requirements = data.get('functional_requirements', [])
    print(f"機能要件: {len(requirements)}件")
    for i, req in enumerate(requirements[:5], 1):  # 最初の5件
        print(f"  {i}. {req}")
    
    technologies = data.get('technologies', [])
    if technologies:
        print(f"使用技術: {', '.join(technologies)}")
```

### 3. エラー回復とログ記録

```python
import logging
from datetime import datetime

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('document_processing.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

def robust_document_processing(file_paths, config_path):
    """
    エラー回復機能付きドキュメント処理
    """
    library = DocumentParserLibrary()
    successful_results = []
    failed_files = []
    
    for file_path in file_paths:
        try:
            logging.info(f"処理開始: {file_path}")
            
            result = library.parse_document(
                file_path=file_path,
                config_path=config_path
            )
            
            if hasattr(result, 'extracted_data'):
                successful_results.append({
                    'file_path': file_path,
                    'data': result.extracted_data
                })
                logging.info(f"処理成功: {file_path}")
                
            elif hasattr(result, 'partial_results') and result.partial_results:
                # 部分結果も成功として扱う
                successful_results.append({
                    'file_path': file_path,
                    'data': result.partial_results,
                    'note': '部分結果'
                })
                logging.warning(f"部分成功: {file_path} - {result.message}")
                
            else:
                failed_files.append({
                    'file_path': file_path,
                    'error': result.message
                })
                logging.error(f"処理失敗: {file_path} - {result.message}")
                
        except Exception as e:
            failed_files.append({
                'file_path': file_path,
                'error': str(e)
            })
            logging.error(f"例外発生: {file_path} - {str(e)}")
    
    # 結果をまとめて保存
    summary = {
        'processing_time': datetime.now().isoformat(),
        'total_files': len(file_paths),
        'successful_files': len(successful_results),
        'failed_files': len(failed_files),
        'success_rate': len(successful_results) / len(file_paths) * 100,
        'results': successful_results,
        'failures': failed_files
    }
    
    # サマリーを保存
    import json
    with open('processing_summary.json', 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    
    logging.info(f"処理完了: 成功 {len(successful_results)}/{len(file_paths)}件")
    return summary

# 使用例
files = ["doc1.xlsx", "doc2.docx", "doc3.pdf"]
summary = robust_document_processing(files, "config.json")
```

## 便利な関数

### create_sample_config()

サンプル設定ファイルを作成します。

```python
from document_parser import create_sample_config

# サンプル設定を作成
create_sample_config("my_config.json")
```

### parse_document() (便利関数)

ライブラリインスタンスを作成せずに直接処理できます。

```python
from document_parser import parse_document

# 直接処理
result = parse_document(
    file_path="document.xlsx",
    config_path="config.json",
    output_path="output.json"
)
```

## パフォーマンス最適化

### 大量ファイル処理のベストプラクティス

```python
import concurrent.futures
from pathlib import Path

def process_file_batch(file_batch, config_path):
    """
    ファイルバッチを処理
    """
    library = DocumentParserLibrary()
    results = []
    
    for file_path in file_batch:
        try:
            result = library.parse_document(file_path, config_path=config_path)
            results.append((file_path, result))
        except Exception as e:
            results.append((file_path, None))
    
    return results

def parallel_processing(file_paths, config_path, batch_size=10, max_workers=4):
    """
    並列処理でファイルを処理
    """
    # ファイルをバッチに分割
    batches = [file_paths[i:i+batch_size] for i in range(0, len(file_paths), batch_size)]
    
    all_results = []
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        # バッチを並列処理
        future_to_batch = {
            executor.submit(process_file_batch, batch, config_path): batch 
            for batch in batches
        }
        
        for future in concurrent.futures.as_completed(future_to_batch):
            batch_results = future.result()
            all_results.extend(batch_results)
    
    return all_results

# 使用例
large_file_list = list(Path("documents").glob("*.xlsx"))
results = parallel_processing(
    file_paths=large_file_list,
    config_path="config.json",
    batch_size=5,
    max_workers=3
)
```

このAPIガイドを参考に、効率的にドキュメント処理を行ってください。