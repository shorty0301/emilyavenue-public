#!/usr/bin/env python3
"""
売上データベースの内容を確認するスクリプト
"""

import sqlite3
import json
from datetime import datetime

def check_sales_database():
    """売上データベースの内容を確認"""
    try:
        # データベースに接続
        conn = sqlite3.connect('sales.db')
        cursor = conn.cursor()
        
        print("🔍 売上データベースの内容を確認中...")
        
        # テーブル一覧を取得
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        print(f"📋 テーブル一覧: {[table[0] for table in tables]}")
        
        # sales_dataテーブルが存在するかチェック
        if ('sales_data',) in tables:
            print("✅ sales_dataテーブルが存在します")
            
            # テーブル構造を確認
            cursor.execute("PRAGMA table_info(sales_data);")
            columns = cursor.fetchall()
            print("📊 テーブル構造:")
            for col in columns:
                print(f"  - {col[1]} ({col[2]})")
            
            # データ件数を確認
            cursor.execute("SELECT COUNT(*) FROM sales_data;")
            count = cursor.fetchone()[0]
            print(f"📈 データ件数: {count}件")
            
            if count > 0:
                # 最新の5件を表示
                cursor.execute('''
                    SELECT id, date, product, sales, cost, shipping, profit, profit_rate
                    FROM sales_data
                    ORDER BY date DESC
                    LIMIT 5
                ''')
                rows = cursor.fetchall()
                
                print("📋 最新の5件のデータ:")
                for i, row in enumerate(rows, 1):
                    print(f"  {i}. ID: {row[0]}, 日付: {row[1]}, 商品: {row[2][:30]}...")
                    print(f"     売上: ${row[3]:.2f}, 仕入: ${row[4]:.2f}, 送料: ${row[5]:.2f}")
                    print(f"     利益: ${row[6]:.2f}, 利益率: {row[7]:.1f}%")
                    print()
        else:
            print("❌ sales_dataテーブルが存在しません")
        
        conn.close()
        print("✅ データベース確認完了")
        
    except Exception as e:
        print(f"❌ エラー: {e}")

if __name__ == "__main__":
    check_sales_database()

