#!/usr/bin/env python3
"""
AWS EC2 + RDS デプロイメントスクリプト
簡単なデプロイメントを自動化
"""

import os
import sys
import subprocess
import json
from pathlib import Path

def check_requirements():
    """必要なファイルの存在確認"""
    print("🔍 必要なファイルを確認中...")
    
    required_files = [
        'web_app.py',
        'requirements.txt',
        'aws_setup.sh',
        'aws_env_template.txt'
    ]
    
    missing_files = []
    for file in required_files:
        if not os.path.exists(file):
            missing_files.append(file)
    
    if missing_files:
        print(f"❌ 以下のファイルが見つかりません: {missing_files}")
        return False
    
    print("✅ 必要なファイルがすべて存在します")
    return True

def create_deployment_package():
    """デプロイメント用パッケージを作成"""
    print("📦 デプロイメントパッケージを作成中...")
    
    # 必要なファイルのリスト
    files_to_include = [
        'web_app.py',
        'requirements.txt',
        'aws_setup.sh',
        'aws_env_template.txt',
        'app/',
        'templates/',
        'static/',
        'ebay_listing_manager.py',
        'ebay_sales_api.py',
        'ebay_publisher.py',
        'multi_site_scraper.py',
        'bulk_search_scraper.py',
        'inventory_database.py',
        'slack_notifier.py'
    ]
    
    # 存在するファイルのみを追加
    existing_files = []
    for file in files_to_include:
        if os.path.exists(file):
            existing_files.append(file)
        else:
            print(f"⚠️ ファイルが見つかりません: {file}")
    
    # ZIPファイルを作成
    import zipfile
    with zipfile.ZipFile('aws_deployment.zip', 'w', zipfile.ZIP_DEFLATED) as zipf:
        for file in existing_files:
            if os.path.isfile(file):
                zipf.write(file)
            elif os.path.isdir(file):
                for root, dirs, files in os.walk(file):
                    for f in files:
                        file_path = os.path.join(root, f)
                        zipf.write(file_path)
    
    print("✅ デプロイメントパッケージ作成完了: aws_deployment.zip")
    return True

def generate_instructions():
    """デプロイメント手順を生成"""
    print("📝 デプロイメント手順を生成中...")
    
    instructions = """
# AWS EC2 + RDS デプロイメント手順

## 1. AWS EC2インスタンスの作成
1. AWS Management Console → EC2
2. 「インスタンスを起動」
3. 設定:
   - AMI: Ubuntu Server 22.04 LTS
   - インスタンスタイプ: t3.medium以上
   - ストレージ: 20GB以上
   - セキュリティグループ: SSH(22), HTTP(80), HTTPS(443)

## 2. RDSデータベースの作成
1. AWS Management Console → RDS
2. 「データベースを作成」
3. 設定:
   - エンジン: PostgreSQL
   - インスタンスクラス: db.t3.micro
   - データベース名: ebay_db

## 3. EC2インスタンスへの接続
```bash
ssh -i your-key.pem ubuntu@your-ec2-ip
```

## 4. アプリケーションのデプロイ
```bash
# デプロイメントパッケージをアップロード
scp -i your-key.pem aws_deployment.zip ubuntu@your-ec2-ip:~/

# EC2インスタンスで実行
ssh -i your-key.pem ubuntu@your-ec2-ip
unzip aws_deployment.zip
chmod +x aws_setup.sh
sudo ./aws_setup.sh
```

## 5. 環境変数の設定
```bash
# 環境変数ファイルを編集
nano /home/ubuntu/ebay-app/.env

# 以下の値を設定:
# - eBay API設定
# - RDSデータベース接続情報
# - OpenAI API設定
```

## 6. アプリケーションの起動
```bash
# サービスの状態確認
sudo systemctl status ebay-app

# ログの確認
sudo journalctl -u ebay-app -f
```

## 完了！
アプリケーションURL: http://your-ec2-ip
"""
    
    with open('AWS_DEPLOYMENT_INSTRUCTIONS.md', 'w', encoding='utf-8') as f:
        f.write(instructions)
    
    print("✅ デプロイメント手順生成完了: AWS_DEPLOYMENT_INSTRUCTIONS.md")
    return True

def main():
    """メイン処理"""
    print("🚀 AWS EC2 + RDS デプロイメント準備開始...")
    
    # 1. 必要なファイルの確認
    if not check_requirements():
        print("❌ 必要なファイルが不足しています")
        sys.exit(1)
    
    # 2. デプロイメントパッケージの作成
    if not create_deployment_package():
        print("❌ デプロイメントパッケージの作成に失敗しました")
        sys.exit(1)
    
    # 3. デプロイメント手順の生成
    if not generate_instructions():
        print("❌ デプロイメント手順の生成に失敗しました")
        sys.exit(1)
    
    print("\n✅ AWS デプロイメント準備完了！")
    print("\n📁 作成されたファイル:")
    print("  - aws_deployment.zip (デプロイメントパッケージ)")
    print("  - AWS_DEPLOYMENT_INSTRUCTIONS.md (デプロイメント手順)")
    print("  - aws_setup.sh (EC2セットアップスクリプト)")
    print("  - aws_env_template.txt (環境変数テンプレート)")
    
    print("\n🚀 次のステップ:")
    print("1. AWS EC2インスタンスを作成")
    print("2. RDSデータベースを作成")
    print("3. aws_deployment.zipをEC2にアップロード")
    print("4. aws_setup.shを実行")
    print("5. 環境変数を設定")
    print("6. アプリケーションを起動")

if __name__ == "__main__":
    main()

