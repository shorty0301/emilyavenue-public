#!/bin/bash
# AWS EC2でファイルを更新するためのコマンド集

echo "🔄 AWS EC2でファイルを更新中..."

# 1. アプリケーションディレクトリに移動
cd /home/ubuntu/ebay-app

# 2. 最新のコードを取得
echo "📥 最新のコードを取得中..."
git pull origin master

# 3. ファイルの権限を確認・修正
echo "🔧 ファイル権限を確認中..."
chmod -R 755 /home/ubuntu/ebay-app

# 4. アプリケーションを再起動
echo "🔄 アプリケーションを再起動中..."
sudo systemctl restart ebay-app

# 5. サービス状況を確認
echo "📊 サービス状況を確認中..."
sudo systemctl status ebay-app

# 6. ログを確認
echo "📋 最新のログを確認中..."
sudo journalctl -u ebay-app -n 20

echo "✅ 更新完了！"
echo "🌐 ブラウザでキャッシュをクリアして確認してください"

