#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
日本語ドキュメント処理の設定ガイド

様々な設定パターンとカスタマイズ方法を示します。
"""

import json
from pathlib import Path
from document_parser import DocumentParserLibrary, create_sample_config


class JapaneseConfigurationGuide:
    """
    日本語設定ガイドクラス
    """
    
    def __init__(self):
        self.library = DocumentParserLibrary()
        self.config_dir = Path("config_samples")
        self.config_dir.mkdir(exist_ok=True)
    
    def create_basic_config(self) -> str:
        """
        基本的な日本語設定を作成
        """
        config = {
            "_comment": "基本的な日本語ドキュメント抽出設定",
            "_description": "一般的な日本語ドキュメントに適用可能な基本設定",
            "target_fields": [
                {
                    "name": "document_title",
                    "type": "string",
                    "required": True,
                    "description": "ドキュメントのタイトル",
                    "extraction_hints": [
                        "タイトル", "題名", "件名", "表題", "見出し",
                        "title", "heading", "subject"
                    ]
                },
                {
                    "name": "document_purpose",
                    "type": "string",
                    "required": False,
                    "description": "ドキュメントの目的",
                    "extraction_hints": [
                        "目的", "狙い", "意図", "趣旨",
                        "purpose", "objective", "goal", "aim"
                    ]
                },
                {
                    "name": "summary",
                    "type": "string",
                    "required": False,
                    "description": "ドキュメントの要約",
                    "extraction_hints": [
                        "要約", "概要", "まとめ", "サマリー", "概略",
                        "summary", "overview", "abstract"
                    ]
                }
            ],
            "document_type": "general",
            "confidence_threshold": 0.6,
            "fallback_strategy": "partial"
        }
        
        config_file = self.config_dir / "basic_japanese.json"
        self._save_config(config, config_file)
        return str(config_file)
    
    def create_meeting_minutes_config(self) -> str:
        """
        会議議事録用設定を作成
        """
        config = {
            "_comment": "会議議事録用の抽出設定",
            "_use_case": "会議の議事録、打ち合わせ記録、ミーティングメモ",
            "target_fields": [
                {
                    "name": "meeting_title",
                    "type": "string",
                    "required": True,
                    "description": "会議のタイトル・名称",
                    "extraction_hints": [
                        "会議名", "ミーティング", "打ち合わせ", "会議タイトル",
                        "定例会", "検討会", "説明会"
                    ]
                },
                {
                    "name": "meeting_date",
                    "type": "string",
                    "required": True,
                    "description": "会議開催日時",
                    "extraction_hints": [
                        "開催日", "日時", "実施日", "会議日",
                        "年月日", "時刻"
                    ]
                },
                {
                    "name": "attendees",
                    "type": "array",
                    "required": True,
                    "description": "参加者リスト",
                    "extraction_hints": [
                        "参加者", "出席者", "メンバー", "参加メンバー",
                        "出席", "同席者"
                    ]
                },
                {
                    "name": "agenda_items",
                    "type": "array",
                    "required": False,
                    "description": "議題・アジェンダ",
                    "extraction_hints": [
                        "議題", "アジェンダ", "検討事項", "討議事項",
                        "話し合い", "テーマ"
                    ]
                },
                {
                    "name": "decisions",
                    "type": "array",
                    "required": False,
                    "description": "決定事項",
                    "extraction_hints": [
                        "決定事項", "決定", "合意事項", "結論",
                        "決まったこと", "承認事項"
                    ]
                },
                {
                    "name": "action_items",
                    "type": "array",
                    "required": False,
                    "description": "アクションアイテム・TODO",
                    "extraction_hints": [
                        "アクション", "TODO", "課題", "宿題",
                        "次回までに", "対応事項", "フォローアップ"
                    ]
                },
                {
                    "name": "next_meeting",
                    "type": "object",
                    "required": False,
                    "description": "次回会議情報",
                    "extraction_hints": [
                        "次回", "次回会議", "次回予定",
                        "次の会議", "継続"
                    ]
                }
            ],
            "document_type": "meeting_minutes",
            "confidence_threshold": 0.7,
            "fallback_strategy": "partial"
        }
        
        config_file = self.config_dir / "meeting_minutes_jp.json"
        self._save_config(config, config_file)
        return str(config_file)
    
    def create_project_proposal_config(self) -> str:
        """
        プロジェクト提案書用設定を作成
        """
        config = {
            "_comment": "プロジェクト提案書用の抽出設定",
            "_use_case": "プロジェクト提案書、企画書、計画書",
            "target_fields": [
                {
                    "name": "project_name",
                    "type": "string",
                    "required": True,
                    "description": "プロジェクト名",
                    "extraction_hints": [
                        "プロジェクト名", "企画名", "計画名", "案件名",
                        "project", "plan"
                    ]
                },
                {
                    "name": "project_overview",
                    "type": "string",
                    "required": True,
                    "description": "プロジェクト概要",
                    "extraction_hints": [
                        "概要", "概観", "全体像", "背景",
                        "overview", "background"
                    ]
                },
                {
                    "name": "objectives",
                    "type": "array",
                    "required": True,
                    "description": "目標・目的",
                    "extraction_hints": [
                        "目標", "目的", "ゴール", "狙い",
                        "objective", "goal", "target"
                    ]
                },
                {
                    "name": "scope",
                    "type": "string",
                    "required": False,
                    "description": "プロジェクトスコープ",
                    "extraction_hints": [
                        "スコープ", "範囲", "対象範囲",
                        "scope", "coverage"
                    ]
                },
                {
                    "name": "deliverables",
                    "type": "array",
                    "required": False,
                    "description": "成果物・納品物",
                    "extraction_hints": [
                        "成果物", "納品物", "アウトプット", "結果",
                        "deliverable", "output", "result"
                    ]
                },
                {
                    "name": "timeline",
                    "type": "object",
                    "required": False,
                    "description": "スケジュール・タイムライン",
                    "extraction_hints": [
                        "スケジュール", "タイムライン", "工程", "期間",
                        "timeline", "schedule", "duration"
                    ]
                },
                {
                    "name": "budget",
                    "type": "object",
                    "required": False,
                    "description": "予算・コスト",
                    "extraction_hints": [
                        "予算", "コスト", "費用", "金額",
                        "budget", "cost", "expense"
                    ]
                },
                {
                    "name": "risks",
                    "type": "array",
                    "required": False,
                    "description": "リスク・課題",
                    "extraction_hints": [
                        "リスク", "課題", "問題", "懸念",
                        "risk", "issue", "concern"
                    ]
                }
            ],
            "document_type": "project_proposal",
            "confidence_threshold": 0.75,
            "fallback_strategy": "partial"
        }
        
        config_file = self.config_dir / "project_proposal_jp.json"
        self._save_config(config, config_file)
        return str(config_file)
    
    def create_training_material_config(self) -> str:
        """
        研修資料用設定を作成
        """
        config = {
            "_comment": "研修資料・教育資料用の抽出設定",
            "_use_case": "研修資料、教育資料、マニュアル、手順書",
            "target_fields": [
                {
                    "name": "training_title",
                    "type": "string",
                    "required": True,
                    "description": "研修タイトル",
                    "extraction_hints": [
                        "研修名", "講座名", "コース名", "教育プログラム",
                        "training", "course", "program"
                    ]
                },
                {
                    "name": "learning_objectives",
                    "type": "array",
                    "required": True,
                    "description": "学習目標",
                    "extraction_hints": [
                        "学習目標", "到達目標", "習得目標",
                        "learning objective", "goal"
                    ]
                },
                {
                    "name": "target_audience",
                    "type": "string",
                    "required": False,
                    "description": "対象者",
                    "extraction_hints": [
                        "対象者", "受講者", "参加者", "対象",
                        "target", "audience", "participant"
                    ]
                },
                {
                    "name": "prerequisites",
                    "type": "array",
                    "required": False,
                    "description": "前提知識・必要条件",
                    "extraction_hints": [
                        "前提知識", "必要条件", "事前準備",
                        "prerequisite", "requirement"
                    ]
                },
                {
                    "name": "content_outline",
                    "type": "array",
                    "required": True,
                    "description": "内容・カリキュラム",
                    "extraction_hints": [
                        "内容", "カリキュラム", "構成", "章立て",
                        "content", "curriculum", "outline"
                    ]
                },
                {
                    "name": "exercises",
                    "type": "array",
                    "required": False,
                    "description": "演習・実習",
                    "extraction_hints": [
                        "演習", "実習", "練習", "ワーク",
                        "exercise", "practice", "workshop"
                    ]
                },
                {
                    "name": "assessment",
                    "type": "object",
                    "required": False,
                    "description": "評価・テスト",
                    "extraction_hints": [
                        "評価", "テスト", "試験", "確認",
                        "assessment", "test", "evaluation"
                    ]
                }
            ],
            "document_type": "training_material",
            "confidence_threshold": 0.7,
            "fallback_strategy": "partial"
        }
        
        config_file = self.config_dir / "training_material_jp.json"
        self._save_config(config, config_file)
        return str(config_file)
    
    def create_custom_config_template(self) -> str:
        """
        カスタム設定のテンプレートを作成
        """
        config = {
            "_comment": "カスタム設定テンプレート - 必要に応じて編集してください",
            "_instructions": [
                "1. target_fieldsに抽出したいフィールドを定義",
                "2. extraction_hintsに関連キーワードを追加",
                "3. confidence_thresholdで信頼度の閾値を調整",
                "4. document_typeを適切に設定"
            ],
            "target_fields": [
                {
                    "name": "field_name_here",
                    "type": "string|number|array|object",
                    "required": True,
                    "description": "フィールドの説明をここに記入",
                    "extraction_hints": [
                        "キーワード1", "キーワード2", "関連語句"
                    ]
                }
            ],
            "document_type": "general|technical_specification|business_process|meeting_minutes|project_proposal|training_material",
            "confidence_threshold": 0.6,
            "fallback_strategy": "error|partial|skip"
        }
        
        config_file = self.config_dir / "custom_template_jp.json"
        self._save_config(config, config_file)
        return str(config_file)
    
    def _save_config(self, config: dict, config_file: Path):
        """
        設定をファイルに保存
        """
        try:
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
            print(f"設定ファイルを作成: {config_file}")
        except Exception as e:
            print(f"設定ファイルの保存に失敗: {e}")
    
    def validate_all_configs(self):
        """
        作成したすべての設定ファイルを検証
        """
        print("\n=== 設定ファイルの検証 ===")
        
        config_files = list(self.config_dir.glob("*.json"))
        
        for config_file in config_files:
            print(f"検証中: {config_file.name}")
            
            try:
                is_valid, error_msg = self.library.validate_configuration(
                    config_path=str(config_file)
                )
                
                if is_valid:
                    print(f"  ✓ 有効な設定です")
                else:
                    print(f"  ✗ エラー: {error_msg}")
                    
            except Exception as e:
                print(f"  ✗ 検証エラー: {e}")
        
        print()


def demonstrate_config_usage():
    """
    設定ファイルの使用方法を実演
    """
    print("=== 設定ファイルの使用方法 ===")
    
    library = DocumentParserLibrary()
    
    # 設定ファイルのパス
    config_files = [
        "config_samples/basic_japanese.json",
        "config_samples/meeting_minutes_jp.json",
        "config_samples/project_proposal_jp.json"
    ]
    
    for config_file in config_files:
        if Path(config_file).exists():
            print(f"\n設定ファイル: {config_file}")
            
            # 設定内容を表示
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                
                print(f"  ドキュメントタイプ: {config.get('document_type', 'general')}")
                print(f"  信頼度閾値: {config.get('confidence_threshold', 0.6)}")
                print(f"  抽出フィールド数: {len(config.get('target_fields', []))}")
                
                # 主要フィールドを表示
                for field in config.get('target_fields', [])[:3]:  # 最初の3つだけ
                    print(f"    - {field['name']}: {field['description']}")
                
                # 使用例
                print(f"  使用例:")
                print(f"    result = library.parse_document('document.xlsx', config_path='{config_file}')")
                
            except Exception as e:
                print(f"  エラー: 設定ファイルの読み込みに失敗 - {e}")


def create_domain_specific_configs():
    """
    特定ドメイン用の設定を作成
    """
    print("\n=== 特定ドメイン用設定の作成 ===")
    
    # 品質管理文書用設定
    quality_config = {
        "_comment": "品質管理文書用設定",
        "target_fields": [
            {
                "name": "quality_standard",
                "type": "string",
                "required": True,
                "description": "品質基準・規格",
                "extraction_hints": ["品質基準", "規格", "標準", "ISO", "JIS"]
            },
            {
                "name": "inspection_items",
                "type": "array",
                "required": True,
                "description": "検査項目",
                "extraction_hints": ["検査項目", "チェック項目", "確認事項"]
            },
            {
                "name": "acceptance_criteria",
                "type": "array",
                "required": True,
                "description": "合格基準",
                "extraction_hints": ["合格基準", "判定基準", "許容値"]
            }
        ],
        "document_type": "quality_management",
        "confidence_threshold": 0.8,
        "fallback_strategy": "partial"
    }
    
    # 人事文書用設定
    hr_config = {
        "_comment": "人事文書用設定",
        "target_fields": [
            {
                "name": "employee_info",
                "type": "object",
                "required": True,
                "description": "従業員情報",
                "extraction_hints": ["従業員", "社員", "職員", "氏名"]
            },
            {
                "name": "position",
                "type": "string",
                "required": False,
                "description": "役職・職位",
                "extraction_hints": ["役職", "職位", "ポジション", "部署"]
            },
            {
                "name": "evaluation",
                "type": "object",
                "required": False,
                "description": "評価・査定",
                "extraction_hints": ["評価", "査定", "成績", "パフォーマンス"]
            }
        ],
        "document_type": "human_resources",
        "confidence_threshold": 0.75,
        "fallback_strategy": "partial"
    }
    
    # 設定を保存
    configs = [
        (quality_config, "config_samples/quality_management_jp.json"),
        (hr_config, "config_samples/human_resources_jp.json")
    ]
    
    for config, filename in configs:
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
            print(f"作成: {filename}")
        except Exception as e:
            print(f"エラー: {filename} の作成に失敗 - {e}")


def main():
    """
    設定ガイドのメイン関数
    """
    print("日本語ドキュメント処理の設定ガイド")
    print("=" * 60)
    
    guide = JapaneseConfigurationGuide()
    
    # 基本設定を作成
    print("基本的な設定ファイルを作成中...")
    guide.create_basic_config()
    guide.create_meeting_minutes_config()
    guide.create_project_proposal_config()
    guide.create_training_material_config()
    guide.create_custom_config_template()
    
    # 特定ドメイン用設定を作成
    create_domain_specific_configs()
    
    # すべての設定を検証
    guide.validate_all_configs()
    
    # 使用方法を実演
    demonstrate_config_usage()
    
    print("=" * 60)
    print("設定ガイドが完了しました")
    print("\n作成された設定ファイル:")
    
    config_files = list(Path("config_samples").glob("*_jp.json"))
    config_files.extend(list(Path("config_samples").glob("*japanese*.json")))
    
    for config_file in sorted(config_files):
        print(f"  - {config_file}")
    
    print("\n使用方法:")
    print("1. 適切な設定ファイルを選択")
    print("2. 必要に応じて設定をカスタマイズ")
    print("3. parse_document()でconfig_pathパラメータに指定")


if __name__ == "__main__":
    main()