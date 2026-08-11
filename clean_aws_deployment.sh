#!/bin/bash
# AWSサーバーを完全にクリーンアップして再デプロイするスクリプト
# 既存の変更をすべて破棄して、最新のコードで完全にリセット

echo "🚀 AWS完全クリーンデプロイメント開始..."

# 現在のディレクトリを確認
echo "📁 現在のディレクトリ: $(pwd)"

# アプリケーションを停止
echo "⏹️ アプリケーションを停止中..."
sudo systemctl stop ebay-app

# 既存のディレクトリをバックアップ
echo "📦 既存ディレクトリをバックアップ中..."
if [ -d "/home/ubuntu/ebay-app" ]; then
    sudo mv /home/ubuntu/ebay-app /home/ubuntu/ebay-app-backup-$(date +%Y%m%d-%H%M%S)
    echo "✅ バックアップ完了"
else
    echo "⚠️ 既存のebay-appディレクトリが見つかりません"
fi

# 新しいディレクトリを作成
echo "📁 新しいアプリケーションディレクトリを作成中..."
mkdir -p /home/ubuntu/ebay-app
cd /home/ubuntu/ebay-app

# Gitリポジトリをクローン
echo "📥 リポジトリをクローン中..."
if git clone https://github.com/shorty0301/emilyavenue.git . --depth 1; then
    echo "✅ リポジトリのクローンに成功"
    echo "📋 クローン後のファイル一覧:"
    ls -la
    echo "🔍 requirements.txtを確認:"
    if [ -f "requirements.txt" ]; then
        echo "✅ requirements.txtが見つかりました"
        echo "📄 requirements.txtの内容（最初の5行）:"
        head -5 requirements.txt
    else
        echo "❌ requirements.txtが見つかりません"
        echo "📋 全ファイル検索:"
        find . -name "*.txt" -type f
        exit 1
    fi
else
    echo "❌ リポジトリのクローンに失敗"
    exit 1
fi

# 仮想環境が存在しない場合は作成
echo "🐍 Python仮想環境を確認中..."
if [ ! -d "/home/ubuntu/venv" ]; then
    echo "🐍 Python仮想環境を作成中..."
    cd /home/ubuntu
    python3 -m venv venv
    echo "✅ 仮想環境を作成しました"
else
    echo "✅ 仮想環境は既に存在します"
fi

# 依存関係をインストール
echo "📦 依存関係をインストール中..."
cd /home/ubuntu/ebay-app
source /home/ubuntu/venv/bin/activate
echo "🐍 Pythonバージョン: $(python --version)"
echo "📦 pipバージョン: $(pip --version)"

if pip install -r requirements.txt; then
    echo "✅ 依存関係のインストールに成功"
else
    echo "❌ 依存関係のインストールに失敗"
    exit 1
fi

# アプリケーションを再起動
echo "🔄 アプリケーションを再起動中..."
sudo systemctl daemon-reload
sudo systemctl start ebay-app

# サービス状況を確認
echo "📊 サービス状況確認..."
sudo systemctl status ebay-app --no-pager

# ポート確認
echo "🌐 ポート確認..."
sudo netstat -tlnp | grep :5000 || echo "ポート5000でリスニングしているプロセスが見つかりません"

# アプリケーションログ確認
echo "📝 アプリケーションログ確認（最新10行）..."
sudo journalctl -u ebay-app --no-pager -n 10

# アクセステスト
echo "🌐 アクセステスト..."
curl -I http://localhost:5000 || echo "ローカルアクセスに失敗"

echo ""
echo "✅ AWS完全クリーンデプロイメント完了！"
echo "🌐 アプリケーションURL: http://52.192.177.1"
echo ""
echo "📋 デプロイメント情報:"
echo "  - ディレクトリ: /home/ubuntu/ebay-app"
echo "  - 仮想環境: /home/ubuntu/venv"
echo "  - サービス: ebay-app"
echo "  - ポート: 5000"
