# ドキュメントパーサーライブラリ

Excel、Word、PDFドキュメントから構造化された情報を抽出するための包括的なPythonライブラリです。単純なテキスト抽出を超えて、AI駆動の意味解析を使用して画像、チャート、フローチャート、その他の視覚的要素を分析します。

## 🚀 機能

- **マルチフォーマット対応**: Excel (.xlsx, .xls)、Word (.docx)、PDFファイルの解析
- **視覚的要素解析**: 画像、チャート、表、フローチャート、UIスクリーンショットの抽出と解析
- **AI駆動の抽出**: 自然言語処理を使用した意味的情報の抽出
- **設定可能な出力**: JSON設定ファイルによる抽出対象の指定
- **構造化された結果**: 信頼度スコア付きの明確に定義されたJSON形式での結果取得
- **エラー回復**: 部分結果を含む解析エラーの適切な処理
- **バッチ処理**: 同じ設定での複数ドキュメントの処理
- **多言語対応**: 日本語を含む複数言語のドキュメント処理

## 📦 インストール

### 前提条件

ライブラリをインストールする前に、以下のシステム依存関係があることを確認してください：

**OCR機能のため:**
```bash
# Ubuntu/Debian
sudo apt-get update
sudo apt-get install tesseract-ocr tesseract-ocr-jpn

# macOS
brew install tesseract tesseract-lang

# Windows
# 以下からTesseractをダウンロードしてインストール: https://github.com/UB-Mannheim/tesseract/wiki
```

**画像処理のため:**
```bash
# Ubuntu/Debian
sudo apt-get install libgl1-mesa-glx libglib2.0-0

# macOS（通常は事前インストール済み）
# 追加手順は不要

# Windows（通常はpipで処理される）
# 追加手順は不要
```

### Pythonパッケージのインストール

**オプション1: Poetryでインストール（開発用推奨）**
```bash
# リポジトリをクローン
git clone <repository-url>
cd document-parser-library

# Poetryでインストール
poetry install

# 仮想環境をアクティベート
poetry shell
```

**オプション2: pipでインストール**
```bash
# ソースからインストール
pip install -e .

# または特定の依存関係をインストール
pip install -r requirements.txt
```

**オプション3: PyPIからインストール（利用可能時）**
```bash
pip install document-parser-library
```

### インストールの確認

```python
from document_parser import DocumentParserLibrary

# ライブラリインスタンスを作成
library = DocumentParserLibrary()

# 機能を確認
capabilities = library.get_processing_capabilities()
print(f"ライブラリバージョン: {capabilities['library_version']}")
print("対応フォーマット:", capabilities['supported_formats'])
```

## 🚀 クイックスタート

### 基本的な使用方法

```python
from document_parser import DocumentParserLibrary

# ライブラリインスタンスを作成
library = DocumentParserLibrary()

# デフォルト設定でドキュメントを処理
result = library.parse_document("your_document.xlsx")

# 処理が成功したかチェック
if hasattr(result, 'extracted_data'):
    print("✓ ドキュメントの処理が成功しました")
    print(f"タイトル: {result.extracted_data.get('document_title', '見つかりません')}")
    print(f"目的: {result.extracted_data.get('document_purpose', '見つかりません')}")
else:
    print("✗ 処理が失敗しました:", result.message)
```

### 設定ファイルの使用

```python
from document_parser import DocumentParserLibrary

library = DocumentParserLibrary()

# カスタム設定で処理し、出力を保存
result = library.parse_document(
    file_path="technical_spec.xlsx",
    config_path="config_samples/technical_specification.json",
    output_path="output/extracted_data.json"
)
```

### 便利な関数

```python
from document_parser import parse_document, create_sample_config

# サンプル設定ファイルを作成
create_sample_config("my_config.json")

# 便利な関数を使用してドキュメントを処理
result = parse_document(
    file_path="document.xlsx",
    config_path="my_config.json",
    output_path="output/result.json"
)
```

## 📖 使用例

### 1. カスタム設定辞書

```python
from document_parser import DocumentParserLibrary

# カスタム抽出設定を定義
config = {
    "target_fields": [
        {
            "name": "document_title",
            "type": "string",
            "required": True,
            "description": "ドキュメントのメインタイトル",
            "extraction_hints": ["title", "heading", "タイトル", "見出し"]
        },
        {
            "name": "key_points",
            "type": "array",
            "required": False,
            "description": "重要なポイントや主要なトピック",
            "extraction_hints": ["key point", "main topic", "important", "重要", "ポイント"]
        },
        {
            "name": "contact_info",
            "type": "object",
            "required": False,
            "description": "連絡先情報（存在する場合）",
            "extraction_hints": ["contact", "email", "phone", "連絡先", "メール", "電話"]
        }
    ],
    "confidence_threshold": 0.6,
    "fallback_strategy": "partial"
}

library = DocumentParserLibrary()
result = library.parse_document("document.xlsx", config=config)

if hasattr(result, 'extracted_data'):
    for field_name, value in result.extracted_data.items():
        print(f"{field_name}: {value}")
```

### 2. 複数ドキュメントのバッチ処理

```python
from document_parser import DocumentParserLibrary
from pathlib import Path

# 処理するドキュメントのリスト
documents = [
    "specs/system_requirements.xlsx",
    "reports/analysis_report.docx", 
    "manuals/user_guide.pdf"
]

library = DocumentParserLibrary()

# 同じ設定ですべてのドキュメントを処理
results = library.parse_multiple_documents(
    file_paths=documents,
    config_path="config_samples/basic_extraction.json",
    output_directory="output/batch_results"
)

# 結果を確認
for file_path, result in results.items():
    status = "✓ 成功" if hasattr(result, 'extracted_data') else "✗ 失敗"
    print(f"{Path(file_path).name}: {status}")
```

### 3. エラーハンドリングと回復

```python
from document_parser import DocumentParserLibrary

library = DocumentParserLibrary()

# エラーハンドリング付きでドキュメントを処理
result = library.parse_document("document.xlsx")

if hasattr(result, 'error_code'):
    print(f"エラータイプ: {result.error_type}")
    print(f"エラーメッセージ: {result.message}")
    
    # 部分結果をチェック
    if result.partial_results:
        print("部分結果が利用可能:")
        for field, value in result.partial_results.items():
            print(f"  {field}: {value}")
    
    # 問題解決のための提案を表示
    if result.suggestions:
        print("提案:")
        for suggestion in result.suggestions:
            print(f"  - {suggestion}")
```

### 4. 高度なAI設定

```python
from document_parser import DocumentParserLibrary
from document_parser.ai.processing_engine import AIProcessingConfig

# 高度なAI設定を作成
ai_config = AIProcessingConfig(
    enable_element_correlation=True,
    enable_advanced_nlp=True,
    confidence_threshold=0.8,
    max_processing_time=120.0  # 2分
)

# カスタムAI設定でライブラリを作成
library = DocumentParserLibrary(ai_config=ai_config)

# 高度なAI機能でドキュメントを処理
result = library.parse_document("complex_document.xlsx")
```

### 5. 設定の検証

```python
from document_parser import DocumentParserLibrary

library = DocumentParserLibrary()

# 処理前に設定を検証
is_valid, error_msg = library.validate_configuration(
    config_path="my_config.json"
)

if is_valid:
    print("✓ 設定は有効です")
    result = library.parse_document("document.xlsx", config_path="my_config.json")
else:
    print(f"✗ 設定エラー: {error_msg}")
```

## 📁 プロジェクト構造

```
document_parser/
├── __init__.py                    # メインパッケージのエクスポート
├── document_parser_library.py    # メインライブラリクラス
├── models/                        # データモデルと型定義
│   ├── __init__.py
│   ├── document.py               # コアドキュメントモデル（ParsedDocumentなど）
│   ├── config.py                 # 設定モデル（ExtractionConfigなど）
│   └── analysis.py               # 解析結果モデル（SemanticInfoなど）
├── parsers/                       # ドキュメント形式パーサー
│   ├── __init__.py
│   ├── interface.py              # パーサーインターフェースとベースクラス
│   ├── factory.py                # 形式検出用パーサーファクトリー
│   ├── excel_parser.py           # Excelファイルパーサー実装
│   ├── word_parser.py            # Wordドキュメントパーサー実装
│   └── pdf_parser.py             # PDFパーサー実装
├── analyzers/                     # 視覚的・意味的解析
│   ├── __init__.py
│   ├── interfaces.py             # 解析インターフェース
│   ├── ocr_engine.py             # OCR処理エンジン
│   ├── image_analyzer.py         # 画像解析と認識
│   ├── chart_analyzer.py         # チャートとグラフの解析
│   └── flowchart_analyzer.py     # フローチャート構造解析
├── ai/                           # AI処理コンポーネント
│   ├── __init__.py
│   ├── interfaces.py             # AI処理インターフェース
│   ├── processing_engine.py      # メインAI処理エンジン
│   ├── nlp_pipeline.py           # 自然言語処理
│   ├── text_analyzer.py          # テキスト解析と分類
│   ├── semantic_extractor.py     # 意味的情報抽出
│   └── element_correlator.py     # 要素関係解析
├── formatters/                   # 出力フォーマット
│   ├── __init__.py
│   └── json_formatter.py         # JSON出力フォーマッター
└── utils/                        # 共通ユーティリティ
    ├── __init__.py
    ├── exceptions.py             # カスタム例外クラス
    ├── error_handler.py          # エラーハンドリングと回復
    ├── config_loader.py          # 設定ファイル読み込み
    ├── metadata_collector.py     # ドキュメントメタデータ収集
    └── partial_results.py        # 部分結果処理
```

## ⚙️ 設定

### 設定ファイル形式

ライブラリは抽出する情報を指定するためにJSON設定ファイルを使用します。完全な形式は以下の通りです：

```json
{
  "target_fields": [
    {
      "name": "field_name",
      "type": "string|number|array|object",
      "required": true|false,
      "description": "抽出する内容の説明",
      "extraction_hints": ["keyword1", "keyword2", "キーワード"]
    }
  ],
  "document_type": "technical_specification|business_process|data_analysis_report|general",
  "confidence_threshold": 0.0-1.0,
  "fallback_strategy": "error|partial|skip"
}
```

### 利用可能な設定テンプレート

ライブラリには事前構築された設定テンプレートがいくつか含まれています：

- **`config_samples/basic_extraction.json`**: 基本的なドキュメント情報
- **`config_samples/technical_specification.json`**: 技術仕様と要件
- **`config_samples/business_process.json`**: ビジネスプロセス文書
- **`config_samples/data_analysis_report.json`**: データ分析とレポート文書

### カスタム設定の作成

```python
from document_parser import create_sample_config

# カスタマイズ用のサンプル設定ファイルを作成
create_sample_config("my_custom_config.json")
```

## 🧪 テスト

### テストの実行

```bash
# すべてのテストを実行
pytest

# カバレッジレポート付きで実行
pytest --cov=document_parser --cov-report=html

# 特定のテストカテゴリを実行
pytest tests/test_parsers.py -v
pytest tests/test_ai_integration.py -v
pytest tests/test_e2e_integration.py -v

# 統合テストを実行
python tests/run_integration_tests.py
```

### テストデータ

ライブラリには様々なドキュメントタイプ用の包括的なテストデータが含まれています：

```bash
tests/test_data/
├── documents/           # テスト用サンプルドキュメント
├── configs/            # テスト設定ファイル
└── expected_outputs/   # 期待される抽出結果
```

## 🔧 コアコンポーネント

### ドキュメントパーサー
- **IDocumentParser**: すべてのドキュメントパーサーのインターフェース
- **DocumentParserFactory**: ファイル形式に基づいて適切なパーサーを作成
- **ExcelParser**: チャート、画像、複雑なレイアウトを含むExcelファイルを処理
- **WordParser**: 埋め込みオブジェクトを含むWordドキュメントを処理
- **PDFParser**: PDFファイルからテキストと画像を抽出

### AI処理エンジン
- **AIProcessingEngine**: メインAI処理コーディネーター
- **NLPPipeline**: テキスト解析用の自然言語処理
- **SemanticExtractor**: 意味的情報（タイトル、目的、要約）を抽出
- **ElementCorrelator**: テキストと視覚的要素を関連付け

### 視覚的解析
- **OCREngine**: 画像の光学文字認識
- **ImageAnalyzer**: スクリーンショットと図表を解析
- **ChartAnalyzer**: チャートとグラフからデータを抽出
- **FlowchartAnalyzer**: フローチャート構造を理解

### 出力フォーマット
- **JSONFormatter**: 結果を構造化JSONにフォーマット
- **MetadataCollector**: 処理メタデータを収集
- **ErrorHandler**: 回復戦略でエラーを処理

## 🚨 エラーハンドリング

ライブラリは特定の例外タイプで包括的なエラーハンドリングを提供します：

```python
from document_parser.utils.exceptions import (
    DocumentParserError,      # すべてのパーサーエラーのベース例外
    UnsupportedFormatError,   # サポートされていないファイル形式
    ParseError,               # ドキュメント解析失敗
    ConfigurationError,       # 無効な抽出設定
    ExtractionError,          # 情報抽出失敗
    ValidationError           # 出力検証失敗
)
```

### エラーレスポンス構造

```python
{
    "error_code": "PARSE_001",
    "error_type": "FORMAT",
    "message": "サポートされていないファイル形式",
    "details": {
        "file_name": "document.xyz",
        "processing_stage": "document_parsing",
        "failed_fields": ["title", "content"]
    },
    "suggestions": [
        "ファイルをサポートされている形式（.xlsx、.docx、.pdf）に変換してください",
        "ファイルが破損していないか確認してください"
    ],
    "partial_results": {
        "metadata": {...}  # 正常に抽出されたデータ
    }
}
```

## 🌐 対応言語

ライブラリは多言語ドキュメント処理をサポートします：

- **英語**: すべての機能を完全サポート
- **日本語**: OCRと意味抽出を含む完全サポート
- **その他の言語**: 基本的なテキスト抽出とOCRサポート

## 📊 パフォーマンスの考慮事項

- **メモリ使用量**: 大きなドキュメントはメモリ管理のためにチャンクで処理されます
- **処理時間**: 多くの視覚的要素を含む複雑なドキュメントは時間がかかる場合があります
- **信頼度閾値**: 高い閾値は精度を向上させますが、抽出の完全性を低下させる可能性があります
- **バッチ処理**: 類似した複数のドキュメントを処理する場合により効率的です

## 🤝 コントリビューション

コントリビューションを歓迎します！コントリビューションガイドラインをご覧ください：

1. リポジトリをフォーク
2. 機能ブランチを作成（`git checkout -b feature/amazing-feature`）
3. 変更を加えてテストを追加
4. すべてのテストが通ることを確認（`pytest`）
5. 変更をコミット（`git commit -m 'Add amazing feature'`）
6. ブランチにプッシュ（`git push origin feature/amazing-feature`）
7. プルリクエストを開く

### 開発環境のセットアップ

```bash
# リポジトリをクローン
git clone <repository-url>
cd document-parser-library

# 開発依存関係をインストール
poetry install --with dev

# pre-commitフックをインストール
pre-commit install

# テストを実行
pytest
```

## 📄 ライセンス

このプロジェクトはMITライセンスの下でライセンスされています - 詳細は[LICENSE](LICENSE)ファイルをご覧ください。

## 🆘 サポート

- **ドキュメント**: 包括的な使用例については`examples/`ディレクトリをご確認ください
- **問題報告**: バグ報告と機能リクエストはGitHub Issuesで行ってください
- **ディスカッション**: GitHub Discussionsでコミュニティディスカッションに参加してください

## 🔄 変更履歴

### バージョン 1.0.0（現在）
- ✅ Excel、Word、PDFの完全なドキュメント解析
- ✅ AI駆動の意味抽出
- ✅ 視覚的要素解析（OCR、チャート、フローチャート）
- ✅ JSON設定による設定可能な抽出
- ✅ 包括的なエラーハンドリングと回復
- ✅ バッチ処理機能
- ✅ 多言語サポート