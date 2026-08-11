#!/usr/bin/env python3
"""
カレンダーイベントテーブルをセットアップ
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database_manager import DatabaseManager

def setup_calendar_tables():
    """カレンダーイベントテーブルをセットアップ"""
    try:
        db_manager = DatabaseManager()
        
        # テーブルを作成
        print("📋 カレンダーイベントテーブルを作成中...")
        db_manager.create_tables()
        print("✅ カレンダーイベントテーブルの作成が完了しました")
        
        # 接続テスト
        print("🔗 データベース接続をテスト中...")
        if db_manager.test_connection():
            print("✅ データベース接続テスト成功")
        else:
            print("❌ データベース接続テスト失敗")
            
    except Exception as e:
        print(f"❌ エラーが発生しました: {e}")

if __name__ == "__main__":
    setup_calendar_tables()
