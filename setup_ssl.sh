#!/bin/bash
# Let's Encrypt SSL証明書取得スクリプト

echo "🔒 SSL証明書を取得中..."

# Certbotのインストール
sudo apt update
sudo apt install -y certbot python3-certbot-nginx

# ドメイン名を入力
read -p "ドメイン名を入力してください (例: your-domain.com): " DOMAIN

if [ -z "$DOMAIN" ]; then
    echo "❌ ドメイン名が入力されていません"
    exit 1
fi

# SSL証明書を取得
sudo certbot --nginx -d $DOMAIN

# 自動更新の設定
sudo crontab -e
# 以下の行を追加してください:
# 0 12 * * * /usr/bin/certbot renew --quiet

echo "✅ SSL証明書の取得が完了しました"
echo "🌐 https://$DOMAIN でアクセスできます"
