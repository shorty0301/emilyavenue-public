#!/bin/bash
# 超簡単デプロイメントスクリプト
# AWS EC2内で実行するだけ

echo "🚀 簡単デプロイメント開始..."

cd /home/ubuntu/ebay-app
echo "📥 最新コードを取得中..."
git pull origin master

echo "🔄 アプリケーションを再起動中..."
sudo systemctl restart ebay-app

echo "✅ 完了！"
echo "🌐 サイト: http://52.192.177.1"
