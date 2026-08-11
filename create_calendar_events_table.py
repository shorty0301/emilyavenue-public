#!/usr/bin/env python3
"""
カレンダーイベント用のデータベーステーブルを作成
"""

import os
import sys
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

# 環境変数を読み込み
load_dotenv()

def create_calendar_events_table():
    """カレンダーイベント用のテーブルを作成"""
    
    # データベース接続情報
    db_config = {
        'host': os.getenv('DB_HOST', 'localhost'),
        'port': os.getenv('DB_PORT', '5432'),
        'database': os.getenv('DB_NAME', 'ebay_db'),
        'user': os.getenv('DB_USER', 'postgres'),
        'password': os.getenv('DB_PASSWORD', 'password')
    }
    
    try:
        # データベースに接続
        conn = psycopg2.connect(**db_config)
        cursor = conn.cursor()
        
        # カレンダーイベントテーブルを作成
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS calendar_events (
            id SERIAL PRIMARY KEY,
            event_date DATE NOT NULL,
            event_time TIME NOT NULL,
            title VARCHAR(255) NOT NULL,
            url TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
        
        cursor.execute(create_table_sql)
        
        # インデックスを作成
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_calendar_events_date 
            ON calendar_events(event_date);
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_calendar_events_datetime 
            ON calendar_events(event_date, event_time);
        """)
        
        # 変更をコミット
        conn.commit()
        
        print("✅ カレンダーイベントテーブルが正常に作成されました")
        
        # テーブル構造を確認
        cursor.execute("""
            SELECT column_name, data_type, is_nullable 
            FROM information_schema.columns 
            WHERE table_name = 'calendar_events'
            ORDER BY ordinal_position;
        """)
        
        columns = cursor.fetchall()
        print("\n📋 テーブル構造:")
        for column in columns:
            print(f"  - {column[0]}: {column[1]} ({'NULL可' if column[2] == 'YES' else 'NOT NULL'})")
        
    except Exception as e:
        print(f"❌ エラーが発生しました: {e}")
        return False
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals():
            conn.close()
    
    return True

if __name__ == "__main__":
    create_calendar_events_table()
