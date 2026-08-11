#!/usr/bin/env python3
"""
既存のデータベーススキーマを更新するスクリプト
"""

import sqlite3
import os

def update_database_schema():
    """データベーススキーマを更新"""
    db_path = "inventory.db"
    
    if not os.path.exists(db_path):
        print("データベースファイルが見つかりません。新規作成します。")
        return
    
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            
            # 既存のテーブル構造を確認
            cursor.execute("PRAGMA table_info(inventory)")
            columns = cursor.fetchall()
            column_names = [col[1] for col in columns]
            
            print(f"現在の列: {column_names}")
            
            # ebay_item_id列が存在しない場合は追加
            if 'ebay_item_id' not in column_names:
                print("ebay_item_id列を追加しています...")
                cursor.execute("ALTER TABLE inventory ADD COLUMN ebay_item_id TEXT")
                print("ebay_item_id列を追加しました")
            else:
                print("ebay_item_id列は既に存在します")
            
            # テーブル構造を再確認
            cursor.execute("PRAGMA table_info(inventory)")
            updated_columns = cursor.fetchall()
            updated_column_names = [col[1] for col in updated_columns]
            
            print(f"更新後の列: {updated_column_names}")
            
            conn.commit()
            print("データベーススキーマの更新が完了しました")
            
    except Exception as e:
        print(f"スキーマ更新エラー: {str(e)}")

if __name__ == "__main__":
    update_database_schema()
