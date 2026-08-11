#!/bin/bash
# AWS EC2内で直接実行するデプロイメントスクリプト
# このスクリプトをEC2内にアップロードして実行

echo "🚀 AWS直接デプロイメント開始..."

# 現在の状況を確認
echo "📁 現在のディレクトリ: $(pwd)"
echo "👤 現在のユーザー: $(whoami)"
echo "📋 ホームディレクトリ内容:"
ls -la /home/ubuntu/

# 既存のebay-appディレクトリをバックアップ
if [ -d "/home/ubuntu/ebay-app" ]; then
    echo "📦 既存ディレクトリをバックアップ中..."
    sudo mv /home/ubuntu/ebay-app /home/ubuntu/ebay-app-backup-$(date +%Y%m%d-%H%M%S)
fi

# 新しいディレクトリを作成
echo "📁 新しいアプリケーションディレクトリを作成中..."
mkdir -p /home/ubuntu/ebay-app
cd /home/ubuntu/ebay-app

# Gitリポジトリをクローン
echo "📥 リポジトリをクローン中..."
echo "🌐 ネットワーク接続テスト..."
ping -c 3 github.com

if git clone https://github.com/shorty0301/emilyavenue.git . --depth 1; then
    echo "✅ リポジトリのクローンに成功"
    echo "📋 クローン後のファイル一覧:"
    ls -la
    echo "📄 requirements.txtの確認:"
    if [ -f "requirements.txt" ]; then
        echo "✅ requirements.txtが見つかりました"
        echo "📄 内容（最初の10行）:"
        head -10 requirements.txt
    else
        echo "❌ requirements.txtが見つかりません"
        echo "📋 全ファイル検索:"
        find . -name "*.txt" -type f
        exit 1
    fi
else
    echo "❌ リポジトリのクローンに失敗"
    echo "🔍 エラー詳細:"
    git --version
    exit 1
fi

# 仮想環境の確認・作成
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

echo "🐍 Python環境情報:"
echo "  Python: $(python --version)"
echo "  pip: $(pip --version)"
echo "  仮想環境: $VIRTUAL_ENV"

echo "📦 pip install実行中..."
if pip install -r requirements.txt; then
    echo "✅ 依存関係のインストールに成功"
else
    echo "❌ 依存関係のインストールに失敗"
    echo "🔍 エラー詳細を確認中..."
    pip install -r requirements.txt --verbose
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
sudo netstat -tlnp | grep :5000 || echo "ポート5000でリスニングしているプロセスが見つかりません"

# アプリケーションログ確認
echo "📝 アプリケーションログ確認（最新20行）..."
sudo journalctl -u ebay-app --no-pager -n 20

# 最終確認
echo "🔍 最終確認..."
echo "📁 アプリケーションディレクトリ:"
ls -la /home/ubuntu/ebay-app/
echo "🌐 アクセステスト:"
curl -I http://localhost:5000 || echo "ローカルアクセスに失敗"

echo "✅ AWS直接デプロイメント完了！"
echo "🌐 外部アクセス: http://52.192.177.1"
