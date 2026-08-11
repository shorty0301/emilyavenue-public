#!/usr/bin/env python3
"""
SQLite → PostgreSQL 簡単移行スクリプト
"""

import sqlite3
import psycopg2
import os
import logging
from datetime import datetime

# ログ設定
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def get_postgres_connection():
    """PostgreSQL接続を取得"""
    try:
        connection = psycopg2.connect(
            host=os.getenv('RDS_HOST'),
            port=os.getenv('RDS_PORT', 5432),
            database=os.getenv('DATABASE_NAME', 'ebay_db'),
            user=os.getenv('DB_USERNAME'),
            password=os.getenv('DB_PASSWORD')
        )
        logger.info("✅ PostgreSQL接続成功")
        return connection
    except Exception as e:
        logger.error(f"❌ PostgreSQL接続エラー: {e}")
        return None

def create_postgres_tables():
    """PostgreSQLテーブルを作成"""
    conn = get_postgres_connection()
    if not conn:
        return False
    
    try:
        with conn.cursor() as cursor:
            # 在庫テーブル
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS inventory (
                    id SERIAL PRIMARY KEY,
                    product_name VARCHAR(255) NOT NULL,
                    sku VARCHAR(100),
                    ebay_item_id VARCHAR(50),
                    url TEXT NOT NULL,
                    site VARCHAR(50),
                    current_price DECIMAL(10,2),
                    last_price DECIMAL(10,2),
                    current_stock TEXT,
                    last_check TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    note TEXT,
                    category VARCHAR(100),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            
            # 価格履歴テーブル
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS price_history (
                    id SERIAL PRIMARY KEY,
                    product_id INTEGER REFERENCES inventory(id),
                    price DECIMAL(10,2) NOT NULL,
                    stock TEXT,
                    recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            
            conn.commit()
            logger.info("✅ PostgreSQLテーブル作成完了")
            return True
            
    except Exception as e:
        logger.error(f"❌ テーブル作成エラー: {e}")
        return False
    finally:
        conn.close()

def migrate_inventory_data():
    """在庫データを移行"""
    sqlite_files = ['inventory.db', 'y.db']
    migrated_count = 0
    
    for db_file in sqlite_files:
        if not os.path.exists(db_file):
            logger.warning(f"⚠️ {db_file} が存在しません")
            continue
        
        try:
            # SQLiteからデータを取得
            with sqlite3.connect(db_file) as sqlite_conn:
                sqlite_cursor = sqlite_conn.cursor()
                
                try:
                    sqlite_cursor.execute("SELECT * FROM inventory;")
                    rows = sqlite_cursor.fetchall()
                    column_names = [description[0] for description in sqlite_cursor.description]
                    
                    logger.info(f"📊 {db_file}: {len(rows)} 件のデータを発見")
                    
                    # PostgreSQLに挿入
                    pg_conn = get_postgres_connection()
                    if not pg_conn:
                        continue
                    
                    try:
                        with pg_conn.cursor() as pg_cursor:
                            for row in rows:
                                row_data = dict(zip(column_names, row))
                                
                                # データを挿入
                                pg_cursor.execute("""
                                    INSERT INTO inventory (
                                        product_name, sku, ebay_item_id, url, site,
                                        current_price, last_price, current_stock,
                                        note, category, created_at, updated_at
                                    ) VALUES (
                                        %(product_name)s, %(sku)s, %(ebay_item_id)s, %(url)s, %(site)s,
                                        %(current_price)s, %(last_price)s, %(current_stock)s,
                                        %(note)s, %(category)s, %(created_at)s, CURRENT_TIMESTAMP
                                    ) ON CONFLICT (sku) DO UPDATE SET
                                        current_price = EXCLUDED.current_price,
                                        current_stock = EXCLUDED.current_stock,
                                        updated_at = CURRENT_TIMESTAMP
                                """, row_data)
                                
                                migrated_count += 1
                        
                        pg_conn.commit()
                        logger.info(f"✅ {db_file} から {migrated_count} 件移行完了")
                        
                    finally:
                        pg_conn.close()
                
                except sqlite3.OperationalError as e:
                    if "no such table: inventory" in str(e):
                        logger.warning(f"⚠️ {db_file} にinventoryテーブルが存在しません")
                    else:
                        logger.error(f"❌ SQLiteエラー ({db_file}): {e}")
                    continue
        
        except Exception as e:
            logger.error(f"❌ ファイル処理エラー ({db_file}): {e}")
            continue
    
    return migrated_count

def main():
    """メイン実行関数"""
    logger.info("🚀 SQLite → PostgreSQL 移行開始")
    
    # 環境変数チェック
    required_vars = ['RDS_HOST', 'DB_USERNAME', 'DB_PASSWORD']
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        logger.error(f"❌ 必要な環境変数が設定されていません: {missing_vars}")
        logger.info("📋 設定手順:")
        logger.info("1. AWS RDSインスタンスを作成")
        logger.info("2. 環境変数を設定:")
        logger.info("   set RDS_HOST=your-endpoint.region.rds.amazonaws.com")
        logger.info("   set DB_USERNAME=ebay-app-user")
        logger.info("   set DB_PASSWORD=your-password")
        return
    
    # テーブル作成
    if not create_postgres_tables():
        logger.error("❌ テーブル作成に失敗")
        return
    
    # データ移行
    migrated_count = migrate_inventory_data()
    
    logger.info(f"🎉 移行完了: {migrated_count} 件")
    logger.info("✅ これでPostgreSQLデータベースが使用できます")

if __name__ == "__main__":
    main()
