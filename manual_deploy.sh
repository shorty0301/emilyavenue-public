#!/bin/bash
# 手動デプロイメントスクリプト
# AWS EC2に直接SSH接続して実行する

echo "🚀 手動デプロイメント開始..."

# 現在のディレクトリを確認
echo "📁 現在のディレクトリ: $(pwd)"
echo "📋 現在のディレクトリ内容:"
ls -la

# 既存のディレクトリをクリーンアップ
echo "🧹 既存のディレクトリをクリーンアップ中..."
sudo rm -rf /home/ubuntu/ebay-app

# アプリケーションディレクトリを作成
echo "📁 アプリケーションディレクトリを作成中..."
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
sudo systemctl restart ebay-app

# サービス状況を確認
echo "📊 サービス状況確認..."
sudo systemctl status ebay-app --no-pager

# ポート確認
echo "🌐 ポート確認..."
sudo netstat -tlnp | grep :5000

# アプリケーションログ確認
echo "📝 アプリケーションログ確認（最新10行）..."
sudo journalctl -u ebay-app --no-pager -n 10

echo "✅ 手動デプロイメント完了！"
