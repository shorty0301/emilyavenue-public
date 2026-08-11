#!/usr/bin/env python3
"""
eBayトレカカード一覧用のテーブルを作成
"""

import psycopg2
import os
from dotenv import load_dotenv

# 環境変数を読み込み
load_dotenv()

def create_treka_cards_table():
    """トレカカード一覧用のテーブルを作成"""
    
    # データベース接続情報
    db_config = {
        'host': os.getenv('AWS_RDS_HOST'),
        'port': os.getenv('AWS_RDS_PORT', '5432'),
        'database': os.getenv('AWS_RDS_DATABASE'),
        'user': os.getenv('AWS_RDS_USER'),
        'password': os.getenv('AWS_RDS_PASSWORD')
    }
    
    try:
        # データベースに接続
        conn = psycopg2.connect(**db_config)
        cursor = conn.cursor()
        
        # トレカカード一覧テーブルを作成
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS treka_cards (
            id SERIAL PRIMARY KEY,
            card_name VARCHAR(255) NOT NULL,
            card_number VARCHAR(100),
            character VARCHAR(255),
            series VARCHAR(255),
            rarity VARCHAR(100),
            image_url TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
        
        cursor.execute(create_table_sql)
        
        # インデックスを作成
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_treka_cards_card_name 
            ON treka_cards(card_name);
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_treka_cards_series 
            ON treka_cards(series);
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_treka_cards_rarity 
            ON treka_cards(rarity);
        """)
        
        # 変更をコミット
        conn.commit()
        print("✅ トレカカード一覧テーブルが作成されました")
        
    except Exception as e:
        print(f"❌ エラーが発生しました: {e}")
        if conn:
            conn.rollback()
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

if __name__ == "__main__":
    create_treka_cards_table()
