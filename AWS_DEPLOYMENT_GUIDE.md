# AWS EC2 + RDS デプロイメントガイド

## 概要
eBay自動出品システムをAWS EC2 + RDSでデプロイする手順です。

## 必要なAWSサービス
- **EC2**: アプリケーションサーバー
- **RDS**: PostgreSQLデータベース
- **S3**: 静的ファイル保存（オプション）

## デプロイメント手順

### 1. EC2インスタンスの作成
1. AWS Management Consoleにログイン
2. EC2サービスに移動
3. 「インスタンスを起動」をクリック
4. 以下の設定で作成：
   - **AMI**: Ubuntu Server 22.04 LTS
   - **インスタンスタイプ**: t3.medium以上（Selenium用）
   - **ストレージ**: 20GB以上
   - **セキュリティグループ**: SSH(22), HTTP(80), HTTPS(443)

### 2. RDSデータベースの作成
1. RDSサービスに移動
2. 「データベースを作成」をクリック
3. 以下の設定で作成：
   - **エンジン**: PostgreSQL
   - **バージョン**: 13.x以上
   - **インスタンスクラス**: db.t3.micro
   - **ストレージ**: 20GB以上
   - **データベース名**: ebay_db

### 3. EC2インスタンスへの接続
```bash
# SSHでEC2インスタンスに接続
ssh -i your-key.pem ubuntu@your-ec2-ip
```

### 4. アプリケーションのセットアップ
```bash
# セットアップスクリプトをダウンロード
wget https://raw.githubusercontent.com/shorty0301/emilyavenue/main/aws_setup.sh

# 実行権限を付与
chmod +x aws_setup.sh

# セットアップを実行
sudo ./aws_setup.sh
```

### 5. 環境変数の設定
```bash
# 環境変数ファイルを編集
nano /home/ubuntu/ebay-app/.env

# 以下の値を設定：
# - eBay API設定
# - RDSデータベース接続情報
# - OpenAI API設定
# - Slack通知設定
```

### 6. アプリケーションの起動
```bash
# サービスの状態確認
sudo systemctl status ebay-app

# ログの確認
sudo journalctl -u ebay-app -f

# アプリケーションの再起動
sudo systemctl restart ebay-app
```

## 設定ファイル

### Nginx設定
- ファイル: `/etc/nginx/sites-available/ebay-app`
- リバースプロキシ設定済み

### systemdサービス
- ファイル: `/etc/systemd/system/ebay-app.service`
- 自動起動設定済み

## 監視とメンテナンス

### ログの確認
```bash
# アプリケーションログ
sudo journalctl -u ebay-app -f

# Nginxログ
sudo tail -f /var/log/nginx/access.log
sudo tail -f /var/log/nginx/error.log
```

### サービスの管理
```bash
# サービス開始
sudo systemctl start ebay-app

# サービス停止
sudo systemctl stop ebay-app

# サービス再起動
sudo systemctl restart ebay-app

# サービス状態確認
sudo systemctl status ebay-app
```

### アプリケーションの更新
```bash
# アプリケーションディレクトリに移動
cd /home/ubuntu/ebay-app

# 最新のコードを取得
git pull origin main

# 依存関係の更新
source /home/ubuntu/venv/bin/activate
pip install -r requirements.txt

# サービスを再起動
sudo systemctl restart ebay-app
```

## トラブルシューティング

### よくある問題

1. **Chrome/ChromeDriverエラー**
   ```bash
   # Chromeのバージョン確認
   google-chrome --version
   
   # ChromeDriverのバージョン確認
   chromedriver --version
   ```

2. **データベース接続エラー**
   ```bash
   # データベース接続テスト
   psql -h your-rds-endpoint -U username -d ebay_db
   ```

3. **メモリ不足エラー**
   ```bash
   # メモリ使用量確認
   free -h
   
   # スワップファイルの作成
   sudo fallocate -l 2G /swapfile
   sudo chmod 600 /swapfile
   sudo mkswap /swapfile
   sudo swapon /swapfile
   ```

## セキュリティ設定

### ファイアウォール設定
```bash
# 必要なポートのみ開放
sudo ufw allow 22    # SSH
sudo ufw allow 80    # HTTP
sudo ufw allow 443   # HTTPS
sudo ufw enable
```

### SSL証明書の設定（Let's Encrypt）
```bash
# Certbotのインストール
sudo apt install certbot python3-certbot-nginx

# SSL証明書の取得
sudo certbot --nginx -d your-domain.com
```

## コスト最適化

### インスタンスタイプの選択
- **開発環境**: t3.micro
- **本番環境**: t3.medium以上

### ストレージ最適化
- **EBS**: gp3（コスト効率が良い）
- **容量**: 必要最小限に設定

## バックアップ設定

### データベースバックアップ
```bash
# 自動バックアップスクリプト
#!/bin/bash
pg_dump -h your-rds-endpoint -U username ebay_db > backup_$(date +%Y%m%d).sql
aws s3 cp backup_$(date +%Y%m%d).sql s3://your-backup-bucket/
```

### アプリケーションバックアップ
```bash
# アプリケーションディレクトリのバックアップ
tar -czf app_backup_$(date +%Y%m%d).tar.gz /home/ubuntu/ebay-app/
aws s3 cp app_backup_$(date +%Y%m%d).tar.gz s3://your-backup-bucket/
```

## 完了！

これでAWS EC2 + RDSでのデプロイメントが完了です。

- **アプリケーションURL**: http://your-ec2-ip
- **管理**: systemctl status ebay-app
- **ログ**: journalctl -u ebay-app -f

