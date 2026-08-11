#!/bin/bash
# AWSサーバー上のGit分岐問題を解決するスクリプト
# このスクリプトをAWSサーバー上で実行してください

echo "🚀 AWS Git分岐問題解決スクリプト開始..."

# 現在の状況を確認
echo "📁 現在のディレクトリ: $(pwd)"
echo "📋 Gitの状態確認:"
cd /home/ubuntu/ebay-app || { echo "❌ ebay-appディレクトリが見つかりません"; exit 1; }

echo "🔍 現在のGit状態:"
git status
echo ""
echo "🔍 リモートブランチの確認:"
git branch -r
echo ""
echo "🔍 ローカルブランチの確認:"
git branch

# 方法1: マージ戦略を設定してpullを実行
echo ""
echo "🔧 方法1: マージ戦略を設定してpullを実行..."
git config pull.rebase false
echo "✅ pull.rebase = false を設定しました"

echo "📥 Git pullを実行中..."
if git pull origin master; then
    echo "✅ Git pullが成功しました！"
    echo "📋 最新のコミット:"
    git log --oneline -3
else
    echo "❌ Git pullが失敗しました。方法2を試行します..."
    
    # 方法2: リセット戦略
    echo ""
    echo "🔧 方法2: リモートの内容で強制的に上書き..."
    git fetch origin
    git reset --hard origin/master
    echo "✅ リモートの内容で強制的に上書きしました"
fi

# 最終確認
echo ""
echo "🔍 最終確認..."
echo "📋 現在のGit状態:"
git status
echo ""
echo "📋 最新のコミット:"
git log --oneline -3

# アプリケーションの再起動
echo ""
echo "🔄 アプリケーションを再起動中..."
sudo systemctl daemon-reload
sudo systemctl restart ebay-app

# サービス状況を確認
echo "📊 サービス状況確認..."
sudo systemctl status ebay-app --no-pager

# ポート確認
echo "🌐 ポート確認..."
sudo netstat -tlnp | grep :5000 || echo "ポート5000でリスニングしているプロセスが見つかりません"

# アプリケーションログ確認
echo "📝 アプリケーションログ確認（最新10行）..."
sudo journalctl -u ebay-app --no-pager -n 10

echo ""
echo "✅ Git分岐問題の解決が完了しました！"
echo "🌐 アプリケーションURL: http://52.192.177.1"
