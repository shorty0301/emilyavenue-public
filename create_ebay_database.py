#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
eBayデータベース作成スクリプト
"""

import os
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

def create_ebay_database():
    """ebay_dbデータベースを作成"""
    print("🚀 eBayデータベース作成開始")
    print("=" * 50)
    
    # 環境変数を読み込み
    rds_host = os.getenv("RDS_HOST")
    db_username = os.getenv("DB_USERNAME")
    db_password = os.getenv("DB_PASSWORD")
    
    if not all([rds_host, db_username, db_password]):
        print("❌ エラー: RDS_HOST, DB_USERNAME, DB_PASSWORD 環境変数が設定されていません。")
        return False
    
    try:
        print("🔍 postgresデータベースに接続中...")
        
        # postgresデータベースに接続（データベース作成用）
        conn = psycopg2.connect(
            host=rds_host,
            port=5432,
            database="postgres",  # デフォルトデータベース
            user=db_username,
            password=db_password,
            sslmode='require'
        )
        
        # 自動コミットモードに設定
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()
        
        print("✅ postgresデータベースに接続成功")
        
        # ebay_dbデータベースが存在するかチェック
        cursor.execute("SELECT 1 FROM pg_database WHERE datname = 'ebay_db';")
        exists = cursor.fetchone()
        
        if exists:
            print("⚠️  ebay_dbデータベースは既に存在します")
            cursor.close()
            conn.close()
            return True
        
        print("🔄 ebay_dbデータベースを作成中...")
        
        # ebay_dbデータベースを作成
        cursor.execute("CREATE DATABASE ebay_db;")
        
        print("🎉 ebay_dbデータベースを作成しました！")
        
        cursor.close()
        conn.close()
        
        # 作成したデータベースに接続テスト
        print("\n🔍 作成したebay_dbデータベースに接続テスト中...")
        
        test_conn = psycopg2.connect(
            host=rds_host,
            port=5432,
            database="ebay_db",
            user=db_username,
            password=db_password,
            sslmode='require'
        )
        
        test_cursor = test_conn.cursor()
        test_cursor.execute("SELECT current_database();")
        db_name = test_cursor.fetchone()[0]
        
        print(f"✅ ebay_dbデータベースに接続成功: {db_name}")
        
        test_cursor.close()
        test_conn.close()
        
        return True
        
    except psycopg2.Error as e:
        print(f"❌ データベース作成エラー: {e}")
        return False
    except Exception as e:
        print(f"❌ 予期しないエラー: {e}")
        return False

if __name__ == "__main__":
    success = create_ebay_database()
    
    print("\n" + "=" * 50)
    if success:
        print("✅ eBayデータベース作成完了！")
    else:
        print("❌ eBayデータベース作成失敗")
