# 🛠️ AWS環境でのトレカカード登録修正ガイド

## 🎯 問題の概要

AWS環境でトレカカードの登録ができない問題を修正します。

**原因:**
- ローカル環境: SQLite (`treka_cards.db`) を使用
- AWS環境: PostgreSQL (RDS) を使用
- `treka_cards_manager.py` はSQLite専用で書かれている

## 🔧 修正内容

### 1. 新しいファイルの作成
- `treka_cards_manager_aws.py`: PostgreSQL対応のトレカマネージャー
- `create_aws_treka_table.py`: AWS環境でのテーブル作成スクリプト

### 2. 既存ファイルの修正
- `web_app.py`: 環境自動検出機能を追加

## 🚀 修正手順

### ステップ1: AWSサーバーに接続
```bash
ssh -i your-key.pem ubuntu@your-aws-server-ip
```

### ステップ2: アプリケーションディレクトリに移動
```bash
cd /home/ubuntu/ebay-app
```

### ステップ3: 最新のコードを取得
```bash
# Gitから最新の変更を取得
git pull origin master

# または、手動でファイルをアップロード
scp -i your-key.pem treka_cards_manager_aws.py ubuntu@your-aws-server-ip:/home/ubuntu/ebay-app/
scp -i your-key.pem create_aws_treka_table.py ubuntu@your-aws-server-ip:/home/ubuntu/ebay-app/
scp -i your-key.pem web_app.py ubuntu@your-aws-server-ip:/home/ubuntu/ebay-app/
```

### ステップ4: 必要なパッケージをインストール
```bash
# 仮想環境をアクティベート
source /home/ubuntu/venv/bin/activate

# 必要なパッケージをインストール
pip install psycopg2-binary boto3
```

### ステップ5: 環境変数の確認
```bash
# .envファイルの内容を確認
cat .env | grep -E "(RDS_HOST|DB_USERNAME|DB_PASSWORD|DATABASE_NAME)"

# 必要な環境変数が設定されているか確認
# RDS_HOST=your-rds-endpoint.region.rds.amazonaws.com
# RDS_PORT=5432
# DATABASE_NAME=ebay_db
# DB_USERNAME=ebay-app-user
# DB_PASSWORD=your_password_here
```

### ステップ6: トレカカードテーブルを作成
```bash
# テーブル作成スクリプトを実行
python3 create_aws_treka_table.py
```

### ステップ7: アプリケーションの再起動
```bash
# サービスを再起動
sudo systemctl restart ebay-app

# 状態確認
sudo systemctl status ebay-app

# ログの確認
sudo journalctl -u ebay-app -f
```

### ステップ8: 動作確認
```bash
# APIエンドポイントのテスト
curl http://localhost/api/treka-cards/get

# カード追加テスト
curl -X POST http://localhost/api/treka-cards/add \
  -H "Content-Type: application/json" \
  -d '{
    "card_name": "テストカード",
    "card_number": "ST01-001",
    "character": "テストキャラ",
    "series": "受け継がれる意志",
    "rarity": "SEC",
    "image_url": "https://via.placeholder.com/200x280/FFD700/000000?text=Test",
    "quantity": 1
  }'
```

## 🔍 トラブルシューティング

### 問題1: データベース接続エラー
```bash
# データベース接続をテスト
python3 -c "
import os
from dotenv import load_dotenv
load_dotenv()
print('RDS_HOST:', os.getenv('RDS_HOST'))
print('DB_USERNAME:', os.getenv('DB_USERNAME'))
print('DATABASE_NAME:', os.getenv('DATABASE_NAME'))
"

# PostgreSQLクライアントで直接接続テスト
psql -h $RDS_HOST -p 5432 -U $DB_USERNAME -d $DATABASE_NAME
```

### 問題2: 権限エラー
```bash
# ファイルの権限を確認
ls -la treka_cards_manager_aws.py
ls -la create_aws_treka_table.py

# 権限を修正
chmod 644 treka_cards_manager_aws.py
chmod 644 create_aws_treka_table.py
```

### 問題3: 依存関係の問題
```bash
# 仮想環境をアクティベート
source /home/ubuntu/venv/bin/activate

# 依存関係を再インストール
pip install -r requirements.txt
pip install psycopg2-binary boto3
```

### 問題4: アプリケーションが起動しない
```bash
# ログを確認
sudo journalctl -u ebay-app -f

# 手動でアプリケーションを起動してエラーを確認
cd /home/ubuntu/ebay-app
source /home/ubuntu/venv/bin/activate
python web_app.py
```

## 📊 修正後の確認事項

- [ ] `treka_cards_manager_aws.py` が存在する
- [ ] `create_aws_treka_table.py` が存在する
- [ ] `web_app.py` が更新されている
- [ ] 必要なパッケージがインストールされている
- [ ] 環境変数が正しく設定されている
- [ ] PostgreSQLテーブルが作成されている
- [ ] アプリケーションが正常に起動している
- [ ] APIエンドポイントが応答する
- [ ] ブラウザでカード登録ができる

## 🌐 ブラウザでの確認

1. `http://your-aws-server-ip` にアクセス
2. トレカカード管理ページに移動
3. カード登録フォームでテストカードを登録
4. 登録されたカードが表示されることを確認

## 📝 ログの確認

```bash
# アプリケーションログ
sudo journalctl -u ebay-app -f

# システムログ
tail -f /var/log/syslog

# アプリケーションのデバッグログ
tail -f /home/ubuntu/ebay-app/logs/app.log
```

## ✅ 完了後の確認

修正が完了したら、以下のコマンドで動作確認を行ってください：

```bash
# 1. アプリケーションの状態確認
sudo systemctl status ebay-app

# 2. APIエンドポイントのテスト
curl -X GET http://localhost/api/treka-cards/get

# 3. カード追加のテスト
curl -X POST http://localhost/api/treka-cards/add \
  -H "Content-Type: application/json" \
  -d '{
    "card_name": "修正確認テスト",
    "card_number": "TEST-001",
    "character": "テストキャラ",
    "series": "テストシリーズ",
    "rarity": "R",
    "image_url": "https://via.placeholder.com/200x280/FFD700/000000?text=Test",
    "quantity": 1
  }'
```

これで、AWS環境でのトレカカード登録が正常に動作するはずです！
