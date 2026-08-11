#!/bin/bash
# AWS EC2用のセットアップスクリプト
# Ubuntu 22.04 LTS用

echo "🚀 AWS EC2 セットアップ開始..."

# システムの更新
echo "📦 システムを更新中..."
apt update && apt upgrade -y

# 必要なパッケージのインストール
echo "📦 必要なパッケージをインストール中..."
apt install -y python3 python3-pip python3-venv git nginx curl wget unzip

# Google Chromeのインストール
echo "🌐 Google Chromeをインストール中..."
wget -q -O - https://dl.google.com/linux/linux_signing_key.pub | apt-key add -
echo "deb [arch=amd64] http://dl.google.com/linux/chrome/deb/ stable main" > /etc/apt/sources.list.d/google-chrome.list
apt update
apt install -y google-chrome-stable

# ChromeDriverのインストール
echo "🔧 ChromeDriverをインストール中..."
CHROME_VERSION=$(google-chrome --version | cut -d' ' -f3 | cut -d'.' -f1)
CHROMEDRIVER_VERSION=$(curl -s "https://chromedriver.storage.googleapis.com/LATEST_RELEASE_${CHROME_VERSION}")
wget -O /tmp/chromedriver.zip "https://chromedriver.storage.googleapis.com/${CHROMEDRIVER_VERSION}/chromedriver_linux64.zip"
unzip /tmp/chromedriver.zip -d /tmp/
mv /tmp/chromedriver /usr/local/bin/
chmod +x /usr/local/bin/chromedriver

# Python仮想環境の作成
echo "🐍 Python仮想環境を作成中..."
cd /home/ubuntu
python3 -m venv venv
source venv/bin/activate

# アプリケーションディレクトリの作成
echo "📁 アプリケーションディレクトリを作成中..."
mkdir -p /home/ubuntu/ebay-app
cd /home/ubuntu/ebay-app

# アプリケーションのクローン（GitHubから）
echo "📥 アプリケーションをクローン中..."
git clone https://github.com/shorty0301/emilyavenue.git .

# 依存関係のインストール
echo "📦 Python依存関係をインストール中..."
pip install -r requirements.txt

# 環境変数ファイルの作成
echo "⚙️ 環境変数ファイルを作成中..."
cat > .env << EOF
# eBay API設定
EBAY_CLIENT_ID=your_ebay_client_id
EBAY_CLIENT_SECRET=your_ebay_client_secret
EBAY_REFRESH_TOKEN=your_ebay_refresh_token
EBAY_ENV=PRODUCTION

# データベース設定
DATABASE_URL=postgresql://username:password@your-rds-endpoint:5432/ebay_db

# アプリケーション設定
FLASK_DEBUG=False
HOST=0.0.0.0
PORT=5000

# OpenAI API設定
OPENAI_API_KEY=your_openai_api_key

# Slack通知設定
SLACK_WEBHOOK_URL=your_slack_webhook_url
EOF

# Nginx設定
echo "🌐 Nginx設定中..."
cat > /etc/nginx/sites-available/ebay-app << EOF
server {
    listen 80;
    server_name _;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }

    location /static {
        alias /home/ubuntu/ebay-app/static;
        expires 1y;
        add_header Cache-Control "public, immutable";
    }
}
EOF

# Nginx設定を有効化
ln -sf /etc/nginx/sites-available/ebay-app /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default
nginx -t && systemctl reload nginx

# systemdサービスファイルの作成
echo "🔧 systemdサービスを作成中..."
cat > /etc/systemd/system/ebay-app.service << EOF
[Unit]
Description=eBay自動出品システム
After=network.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/home/ubuntu/ebay-app
Environment=PATH=/home/ubuntu/venv/bin
ExecStart=/home/ubuntu/venv/bin/python web_app.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# サービスの有効化と起動
echo "🚀 サービスを起動中..."
systemctl daemon-reload
systemctl enable ebay-app
systemctl start ebay-app

# ファイアウォール設定
echo "🔥 ファイアウォール設定中..."
ufw allow 22
ufw allow 80
ufw allow 443
ufw --force enable

echo "✅ AWS EC2 セットアップ完了！"
echo "🌐 アプリケーション: http://your-ec2-ip"
echo "📊 サービス状態: systemctl status ebay-app"
echo "📝 ログ確認: journalctl -u ebay-app -f"

