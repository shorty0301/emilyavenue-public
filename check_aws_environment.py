#!/usr/bin/env python3
"""
AWS環境の設定状況を確認するスクリプト
"""

import os
import sys
from dotenv import load_dotenv
import logging

# ログ設定
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def check_env_file():
    """環境変数ファイルの確認"""
    logger.info("🔍 環境変数ファイルを確認中...")
    
    env_files = ['.env', '.env.local', '.env.production']
    
    for env_file in env_files:
        if os.path.exists(env_file):
            logger.info(f"✅ {env_file} が存在します")
            
            # ファイルの内容を確認（パスワードは隠す）
            with open(env_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                
            logger.info(f"📋 {env_file} の内容:")
            for line in lines:
                line = line.strip()
                if line and not line.startswith('#'):
                    key, value = line.split('=', 1)
                    if 'password' in key.lower() or 'secret' in key.lower():
                        logger.info(f"   {key}=***")
                    else:
                        logger.info(f"   {key}={value}")
        else:
            logger.info(f"❌ {env_file} が存在しません")
    
    # 環境変数を読み込み
    load_dotenv()
    
    return True

def check_required_env_vars():
    """必要な環境変数の確認"""
    logger.info("🔍 必要な環境変数を確認中...")
    
    required_vars = {
        'RDS_HOST': 'PostgreSQLホスト',
        'RDS_PORT': 'PostgreSQLポート',
        'DATABASE_NAME': 'データベース名',
        'DB_USERNAME': 'データベースユーザー名',
        'DB_PASSWORD': 'データベースパスワード'
    }
    
    missing_vars = []
    
    for var, description in required_vars.items():
        value = os.getenv(var)
        if value:
            if 'password' in var.lower():
                logger.info(f"✅ {var}: {description} = ***")
            else:
                logger.info(f"✅ {var}: {description} = {value}")
        else:
            logger.error(f"❌ {var}: {description} = 未設定")
            missing_vars.append(var)
    
    if missing_vars:
        logger.error(f"❌ 不足している環境変数: {missing_vars}")
        return False
    
    logger.info("✅ 必要な環境変数は全て設定されています")
    return True

def check_python_packages():
    """必要なPythonパッケージの確認"""
    logger.info("🔍 必要なPythonパッケージを確認中...")
    
    required_packages = [
        'psycopg2',
        'psycopg2-binary',
        'boto3',
        'flask',
        'python-dotenv'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
            logger.info(f"✅ {package}: インストール済み")
        except ImportError:
            logger.error(f"❌ {package}: 未インストール")
            missing_packages.append(package)
    
    if missing_packages:
        logger.error(f"❌ 不足しているパッケージ: {missing_packages}")
        logger.info("💡 インストール方法: pip install " + " ".join(missing_packages))
        return False
    
    logger.info("✅ 必要なパッケージは全てインストールされています")
    return True

def check_file_permissions():
    """ファイルの権限確認"""
    logger.info("🔍 ファイルの権限を確認中...")
    
    important_files = [
        'treka_cards_manager_aws.py',
        'create_aws_treka_table.py',
        'web_app.py',
        'debug_aws_treka_registration.py'
    ]
    
    for file in important_files:
        if os.path.exists(file):
            stat = os.stat(file)
            logger.info(f"✅ {file}: 存在 (権限: {oct(stat.st_mode)[-3:]})")
        else:
            logger.error(f"❌ {file}: 存在しません")
    
    return True

def check_current_directory():
    """現在のディレクトリとファイル構造の確認"""
    logger.info("🔍 現在のディレクトリとファイル構造を確認中...")
    
    current_dir = os.getcwd()
    logger.info(f"📁 現在のディレクトリ: {current_dir}")
    
    # 重要なファイルの存在確認
    important_files = [
        'web_app.py',
        'treka_cards_manager.py',
        'treka_cards_manager_aws.py',
        'create_aws_treka_table.py',
        '.env'
    ]
    
    logger.info("📋 重要なファイルの存在確認:")
    for file in important_files:
        if os.path.exists(file):
            logger.info(f"✅ {file}: 存在")
        else:
            logger.error(f"❌ {file}: 存在しません")
    
    # ディレクトリ構造の確認
    logger.info("📁 ディレクトリ構造:")
    for item in os.listdir('.'):
        if os.path.isdir(item):
            logger.info(f"   📁 {item}/")
        else:
            logger.info(f"   📄 {item}")
    
    return True

def main():
    """メイン処理"""
    logger.info("🚀 AWS環境の設定状況確認開始...")
    
    checks = [
        ("環境変数ファイル", check_env_file),
        ("必要な環境変数", check_required_env_vars),
        ("Pythonパッケージ", check_python_packages),
        ("ファイル権限", check_file_permissions),
        ("ディレクトリ構造", check_current_directory)
    ]
    
    results = {}
    
    for check_name, check_func in checks:
        logger.info(f"\n{'='*50}")
        logger.info(f"🔍 {check_name} の確認")
        logger.info(f"{'='*50}")
        
        try:
            results[check_name] = check_func()
        except Exception as e:
            logger.error(f"❌ {check_name} の確認中にエラー: {e}")
            results[check_name] = False
    
    # 結果のサマリー
    logger.info(f"\n{'='*50}")
    logger.info("📊 確認結果サマリー")
    logger.info(f"{'='*50}")
    
    all_passed = True
    for check_name, result in results.items():
        status = "✅ 成功" if result else "❌ 失敗"
        logger.info(f"{check_name}: {status}")
        if not result:
            all_passed = False
    
    if all_passed:
        logger.info("\n🎉 全ての確認が完了しました！")
        logger.info("💡 次のステップ: python3 debug_aws_treka_registration.py を実行してください")
    else:
        logger.info("\n⚠️ いくつかの問題が見つかりました")
        logger.info("💡 上記のエラーを修正してから再度実行してください")
    
    return all_passed

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
