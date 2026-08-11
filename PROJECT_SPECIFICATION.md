# eBay自動出品・在庫管理システム 完全仕様書

## プロジェクト概要

eBay自動出品・在庫管理システムは、複数のECサイトから商品情報を自動取得し、eBayへの出品と在庫監視を自動化するPythonベースのシステムです。

## システムアーキテクチャ

### 1. メインアプリケーション
- **デスクトップアプリ**: TkinterベースのGUIアプリケーション
- **Webアプリケーション**: FlaskベースのWebインターフェース
- **コマンドライン**: スクリプトベースの実行

### 2. コアモジュール構成
```
app/
├── main.py              # メインアプリケーション起動
├── ui/                  # ユーザーインターフェース
│   ├── main_window.py   # メインウィンドウ
│   ├── menu.py          # メニューパネル
│   └── panels/          # 各機能パネル
│       ├── ebay_search.py    # eBay検索
│       ├── bulk_search.py    # 一括検索
│       └── inventory.py      # 在庫管理
├── translator.py         # 翻訳機能（GPT-3.5/DeepL/Google）
├── image_extractor.py    # 画像URL抽出
├── category_manager.py   # eBayカテゴリー管理
└── theme.py              # ダークテーマ設定
```

### 3. Webアプリケーション構成
```
templates/
├── index.html           # メインページ
├── ebay_search.html     # eBay検索ページ
├── bulk_search.html     # 一括検索ページ
├── listing.html         # 出品管理ページ
├── bulk_listing.html    # 一括出品ページ
├── inventory.html       # 在庫管理ページ
├── shipping.html        # 送料一覧ページ
└── news.html            # ニュースページ
```

## 主要機能詳細

### 1. マルチサイトスクレイピング (`multi_site_scraper.py`)

#### 対応サイト
- **Amazon.co.jp**: 詳細商品情報取得
- **楽天市場**: 商品情報・価格・在庫
- **メルカリ**: Selenium使用の安全なスクレイピング
- **ヤフオク**: オークション情報
- **ヤフーショッピング**: 商品情報
- **PayPayフリマ**: フリマ情報
- **ラクマ**: フリマ情報
- **駿河屋**: 中古商品情報
- **トレジャーファクトリー**: 中古商品情報
- **GEO**: 中古商品情報
- **オフモール**: 中古商品情報

#### スクレイピング機能
- **超高速モード**: 在庫・価格のみ取得
- **詳細モード**: 商品説明・画像・詳細情報取得
- **Selenium対応**: JavaScript動的コンテンツ対応
- **エラーハンドリング**: 各サイト別の例外処理

### 2. 翻訳システム (`app/translator.py`)

#### 翻訳エンジン
1. **GPT-3.5 Turbo**: 最も自然な翻訳（優先）
2. **DeepL API**: 高品質翻訳（フォールバック）
3. **Google翻訳**: 無料翻訳（最終フォールバック）

#### 翻訳機能
- **日本語→英語**: 商品説明・タイトル翻訳
- **ブランド情報除去**: 商品の魅力は保持
- **eBay最適化**: 文字数制限・フォーマット対応
- **品質チェック**: 翻訳結果の検証

### 3. 画像抽出システム (`app/image_extractor.py`)

#### 画像抽出機能
- **ドメイン別抽出**: 各サイトの構造に最適化
- **最大12枚**: eBay制限対応
- **正方形化**: 1200x1200px強制変換
- **重複除去**: 同一画像の排除
- **品質フィルタ**: 低解像度画像の除外

#### 対応サイト別抽出
- **Amazon**: JSON-LD、画像ギャラリー
- **楽天**: 商品画像、サムネイル
- **メルカリ**: 商品画像、詳細画像
- **ヤフー**: 商品画像、関連画像

### 4. 在庫監視システム

#### Google Sheets連携 (`google_sheets_manager.py`)
- **自動接続**: サービスアカウント認証
- **リアルタイム更新**: 在庫・価格・最終チェック日時
- **一括処理**: 複数商品の同時更新
- **エラーログ**: 更新失敗時の詳細記録

#### Slack通知 (`slack_notifier.py`)
- **在庫切れ通知**: 🚨 緊急アラート
- **在庫不足通知**: ⚠️ 注意アラート
- **ラスト1点通知**: 🚨 緊急チェック要請
- **リッチメッセージ**: 商品名・URL・在庫状況表示

### 5. eBay統合システム

#### カテゴリー管理 (`app/category_manager.py`)
- **標準カテゴリー**: 34のメインカテゴリー
- **階層構造**: 親子関係の管理
- **検索機能**: カテゴリー名での高速検索
- **JSON保存**: 永続化対応

#### 出品管理
- **商品情報作成**: タイトル・説明・価格設定
- **画像アップロード**: 最大12枚の画像
- **カテゴリー選択**: 適切なカテゴリー自動選択
- **送料設定**: 地域別送料計算

### 6. ユーザーインターフェース

#### デスクトップアプリ (`app/ui/`)
- **メインウィンドウ**: 1200x800pxのメインウィンドウ
- **ダークテーマ**: モダンなダークテーマ（`app/theme.py`）
- **メニューパネル**: 左側のナビゲーションメニュー
- **機能パネル**: 右側のコンテンツエリア

#### パネル構成
1. **eBay検索パネル** (`ebay_search.py`)
   - キーワード検索
   - 検索結果テーブル（商品名、価格、在庫、出品者、評価、操作）
   - ステータスバー

2. **一括サイト検索パネル** (`bulk_search.py`)
   - キーワード入力
   - サイト選択（Amazon、楽天、メルカリ、ラクマ、Yahoo!ショッピング、PayPayフリマ）
   - 検索結果テーブル（サイト、商品名、価格、在庫、URL、操作）

3. **在庫管理パネル** (`inventory.py`)
   - 商品追加（URL入力）
   - 監視制御（開始/停止）
   - 商品一覧テーブル（商品名、サイト、現在価格、在庫状況、最終確認、操作）
   - 右クリックメニュー（削除、手動更新）

#### Webアプリケーション (`web_app.py`)
- **Flaskベース**: モダンなWebインターフェース
- **Bootstrap 5**: レスポンシブデザイン
- **Font Awesome**: アイコン表示
- **グラデーション背景**: 美しいUIデザイン

## 技術仕様

### 1. 開発環境
- **Python**: 3.8以上
- **OS**: Windows 10/11、macOS、Linux
- **GUI**: Tkinter（デスクトップアプリ）
- **Web**: Flask（Webアプリ）

### 2. 依存関係 (`requirements.txt`)
```
# コア依存関係
google-auth==2.23.4
google-auth-oauthlib==1.1.0
google-auth-httplib2==0.1.1
google-api-python-client==2.108.0
gspread==5.12.0
requests==2.31.0
beautifulsoup4==4.12.2
python-dotenv==1.0.0
slack-sdk==3.26.1

# スクレイピング用
selenium==4.15.2
webdriver-manager==4.0.1
playwright==1.40.0
nest-asyncio==1.5.8

# Webアプリ用
flask==2.3.3

# その他
urllib3==2.0.7
```

### 3. 設定ファイル
- **環境変数**: `.env`ファイル
- **Google認証**: `credentials.json`
- **カテゴリー**: `categories.json`
- **ログ**: `inventory_monitor.log`

### 4. UIテーマ設定 (`app/theme.py`)
- **ダークテーマ**: モダンなダークカラーパレット
- **カスタムスタイル**: Tkinterウィジェットのカスタマイズ
- **カラーパレット**: 背景、テキスト、アクセント色の統一

## 環境設定

### 1. 環境変数設定 (`env_template.txt`)

#### Google Sheets設定
```env
GOOGLE_SERVICE_ACCOUNT_JSON=idyllic-axe-470417-h4-a1b6e81b4566.json
SHEET_ID=1bgs6D-FwfAVjVTW8r8dtrHKD5LGolu3PPVzRRv10zBM
SHEET_INV=Inventory
```

#### Slack設定
```env
SLACK_BOT_TOKEN=xoxb-your-bot-token-here
SLACK_CHANNEL_ID=C09CYM86K6V
```

#### 通知設定
```env
NOTIFICATION_THRESHOLD=1
```

#### 翻訳API設定
```env
DEEPL_API_KEY=your_deepl_api_key_here
OPENAI_API_KEY=your_openai_api_key_here
```

### 2. eBay API設定 (`EBAY_SETUP_GUIDE.md`)

#### 必要なAPIキー
- **Client ID (App ID)**: eBayアプリケーション識別子
- **Client Secret (Cert ID)**: 認証用シークレット
- **Dev ID**: 開発者識別子
- **OAuth2.0 Refresh Token**: 認証トークン

#### 必要な権限
- **Sell Account API**: アカウント情報取得
- **Sell Inventory API**: 在庫管理
- **Sell Metadata API**: カテゴリ情報
- **Sell Fulfillment API**: 配送管理

#### 環境設定
- **SANDBOX**: テスト環境（推奨）
- **PRODUCTION**: 本番環境（注意が必要）

## データ構造

### 1. Google Sheets構造
| 列 | 項目 | 説明 | 更新タイミング |
|---|---|---|---|
| A | 商品名 | 商品の名前 | 手動 |
| B | SKU | 商品のSKU | 手動 |
| C | SupplierStock | 現在の在庫状況 | 自動 |
| D | SupplierPrice | 現在の価格 | 自動 |
| E | LastSupplierPrice | 前回の価格 | 自動 |
| F | ProductURL | 商品URL | 手動 |
| G | LastCheck | 最終チェック日時 | 自動 |
| H | Note | 通知履歴 | 自動 |

### 2. 商品情報構造
```python
{
    'row': 行番号,
    'product_name': '商品名',
    'sku': 'SKU',
    'current_stock': '在庫状況',
    'current_price': '現在価格',
    'last_price': '前回価格',
    'url': '商品URL',
    'last_check': '最終チェック日時',
    'note': 'メモ'
}
```

### 3. UIデータ構造
```python
# メニュー項目
menu_items = [
    ("🔍 eBay検索", "ebay_search"),
    ("🌐 一括サイト検索", "bulk_search"),
    ("📦 出品", "listing"),
    ("📊 在庫管理", "inventory")
]

# 検索サイト
sites = [
    ("Amazon", "amazon"),
    ("楽天", "rakuten"),
    ("メルカリ", "mercari"),
    ("ラクマ", "rakuma"),
    ("Yahoo!ショッピング", "yahoo_shopping"),
    ("PayPayフリマ", "paypay")
]
```

## セットアップ手順

### 1. 環境構築
```bash
# 依存関係インストール
pip install -r requirements.txt

# 環境変数設定
cp env_template.txt .env
# .envファイルを編集して必要な値を設定
```

### 2. Google Sheets API設定
1. Google Cloud Consoleでプロジェクト作成
2. Google Sheets API有効化
3. サービスアカウント作成
4. JSONキーファイルを`credentials.json`として保存
5. スプレッドシートにサービスアカウントのメールアドレスを共有

### 3. Slack設定
1. Slack APIでアプリ作成
2. Bot Token Scopes設定（`chat:write`, `chat:write.public`）
3. ワークスペースにインストール
4. Bot Token取得

### 4. eBay API設定
1. eBay Developer Portalでアプリケーション作成
2. 必要な権限を設定
3. OAuth2.0 Refresh Tokenを取得
4. 環境変数に設定値を追加

### 5. 翻訳API設定
- **OpenAI API**: GPT-3.5翻訳用
- **DeepL API**: 高品質翻訳用（オプション）

## 使用方法

### 1. デスクトップアプリ起動
```bash
python app/main.py
```

### 2. Webアプリ起動
```bash
python web_app.py
```

### 3. コマンドライン実行
```bash
# 在庫監視
python inventory_monitor.py

# 一括スクレイピング
python multi_site_scraper.py
```

### 4. 定期実行設定
```python
# 30分間隔での定期実行
monitor.run_scheduled_monitoring(interval_minutes=30)
```

## 通知システム

### 1. 通知条件
- **在庫切れ**: 商品が在庫切れ
- **在庫不足**: 在庫が1点以下
- **価格変更**: 価格が5%以上変動（オプション）

### 2. 通知内容
- 商品名
- 在庫状況
- 商品URL
- 最終チェック日時
- 価格変動情報

## エラーハンドリング

### 1. スクレイピングエラー
- ネットワーク接続エラー
- サイト構造変更対応
- レート制限対応
- タイムアウト処理

### 2. API接続エラー
- Google Sheets接続失敗
- Slack通知失敗
- 翻訳API接続失敗
- eBay API接続失敗

### 3. ログ管理
- 詳細エラーログ
- 実行履歴記録
- パフォーマンス監視

## パフォーマンス最適化

### 1. スクレイピング最適化
- **並列処理**: 複数サイトの同時スクレイピング
- **キャッシュ**: 重複リクエストの回避
- **タイムアウト**: 適切なタイムアウト設定
- **リトライ**: 失敗時の自動リトライ

### 2. メモリ管理
- **セッション再利用**: HTTPセッションの効率化
- **画像処理**: 必要最小限の画像処理
- **データ構造**: 効率的なデータ構造

## セキュリティ

### 1. API認証
- サービスアカウント認証
- 環境変数での機密情報管理
- 最小権限の原則
- OAuth2.0認証

### 2. データ保護
- 個人情報の適切な管理
- 機密情報の暗号化
- アクセス制御
- APIキーの安全な管理

## 拡張性

### 1. 新サイト追加
- サイト別スクレイピングクラス
- 設定ファイルでの管理
- プラグイン形式での拡張

### 2. 新機能追加
- モジュラー設計
- インターフェース統一
- 設定ファイルでの機能制御

## 現在の実装状況

### 1. 完了済み機能
- ✅ マルチサイトスクレイピング（11サイト対応）
- ✅ 翻訳システム（GPT-3.5/DeepL/Google）
- ✅ 画像抽出システム（ドメイン別最適化）
- ✅ Google Sheets連携
- ✅ Slack通知システム
- ✅ eBayカテゴリー管理
- ✅ デスクトップアプリUI（基本構造）
- ✅ Webアプリケーション（基本構造）
- ✅ ダークテーマ
- ✅ 環境設定テンプレート
- ✅ eBay API設定ガイド

### 2. 実装中・未実装機能
- 🔄 eBay検索パネル（UI完成、API連携未実装）
- 🔄 一括サイト検索パネル（UI完成、検索機能未実装）
- ❌ 出品管理パネル（未実装）
- 🔄 在庫管理パネル（UI完成、監視機能部分実装）

### 3. 今後の実装予定
- eBay API連携
- 出品管理機能
- 一括出品機能
- 価格分析機能
- 競合監視機能

## トラブルシューティング

### 1. よくある問題
- **Google Sheets接続エラー**: 認証設定確認
- **スクレイピングエラー**: サイト構造変更確認
- **Slack通知エラー**: Bot権限確認
- **翻訳エラー**: APIキー設定確認
- **eBay API接続エラー**: 認証情報・権限確認

### 2. ログ確認
- `inventory_monitor.log`での詳細エラー確認
- 各モジュールのログ出力確認
- パフォーマンス監視

### 3. 設定確認
- 環境変数の設定値確認
- APIキーの有効性確認
- 権限設定の確認

## 今後の開発予定

### 1. 短期目標（1-2ヶ月）
- eBay API連携の実装
- 出品管理パネルの完成
- 一括検索機能の実装
- エラーハンドリングの強化

### 2. 中期目標（3-6ヶ月）
- 価格分析機能の追加
- 競合監視機能の実装
- 売上予測機能の開発
- 新サイト対応の追加

### 3. 長期目標（6ヶ月以上）
- AIによる自動価格設定
- 高度な競合分析機能
- マーケティング自動化
- モバイルアプリ対応

## ライセンス

MIT License

---

**作成日**: 2024年12月
**バージョン**: 1.0.0
**作成者**: 開発チーム
**最終更新**: 2024年12月
**実装状況**: 基本機能70%完了、UI 80%完了、設定・ドキュメント90%完了
