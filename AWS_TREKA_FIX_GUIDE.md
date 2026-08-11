# AWSサーバーでのトレカカード機能修正ガイド

## 問題の概要
AWSサーバーでトレカカードの登録ができない問題を修正します。

## 修正手順

### 1. AWSサーバーに接続
```bash
ssh -i your-key.pem ubuntu@your-aws-server-ip
```

### 2. アプリケーションディレクトリに移動
```bash
cd /home/ubuntu/ebay-app
```

### 3. 現在の状況を確認
```bash
# アプリケーションの状態確認
sudo systemctl status ebay-app

# ログの確認
sudo journalctl -u ebay-app -f
```

### 4. トレカカードデータベースの初期化
```bash
# データベース初期化スクリプトを実行
python3 init_aws_treka_db.py
```

### 5. アプリケーションの再起動
```bash
# サービスを再起動
sudo systemctl restart ebay-app

# 状態確認
sudo systemctl status ebay-app
```

### 6. 動作確認
```bash
# ローカルからテスト（実際のIPに置き換え）
curl http://your-aws-server-ip/api/treka-cards/get
```

## トラブルシューティング

### 問題1: データベースファイルが存在しない
```bash
# データベースファイルの確認
ls -la treka_cards.db

# ファイルが存在しない場合は初期化スクリプトを実行
python3 init_aws_treka_db.py
```

### 問題2: 権限エラー
```bash
# ファイルの権限を確認
ls -la treka_cards.db

# 権限を修正
chmod 664 treka_cards.db
chown ubuntu:ubuntu treka_cards.db
```

### 問題3: アプリケーションが起動しない
```bash
# ログを確認
sudo journalctl -u ebay-app -f

# 手動でアプリケーションを起動してエラーを確認
cd /home/ubuntu/ebay-app
source /home/ubuntu/venv/bin/activate
python web_app.py
```

### 問題4: 依存関係の問題
```bash
# 仮想環境をアクティベート
source /home/ubuntu/venv/bin/activate

# 依存関係を再インストール
pip install -r requirements.txt

# 特に必要なパッケージ
pip install flask sqlite3 python-dotenv
```

## 確認方法

### 1. APIエンドポイントのテスト
```bash
# 全カード取得
curl http://your-aws-server-ip/api/treka-cards/get

# カード追加テスト
curl -X POST http://your-aws-server-ip/api/treka-cards/add \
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

### 2. ブラウザでの確認
1. `http://your-aws-server-ip` にアクセス
2. トレカカード管理ページに移動
3. カード登録フォームでテストカードを登録
4. 登録されたカードが表示されることを確認

## 完了後の確認事項

- [ ] データベースファイルが存在する
- [ ] アプリケーションが正常に起動している
- [ ] APIエンドポイントが応答する
- [ ] ブラウザでカード登録ができる
- [ ] 登録したカードが表示される

## 追加の修正が必要な場合

もし上記の手順で解決しない場合は、以下を確認してください：

1. **環境変数の設定**: `.env`ファイルの内容を確認
2. **データベース接続**: PostgreSQLの接続設定を確認
3. **ログの詳細確認**: エラーメッセージの詳細を確認
4. **ネットワーク設定**: セキュリティグループの設定を確認
