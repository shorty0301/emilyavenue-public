#!/usr/bin/env python3
"""
カレンダーイベント用SQLite管理クラス
"""

import sqlite3
import json
from datetime import datetime, date, time
from typing import List, Dict, Any, Optional

class CalendarSQLiteManager:
    """カレンダーイベント用SQLite管理クラス"""
    
    def __init__(self, db_path: str = "calendar.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """データベースを初期化"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # カレンダーイベントテーブルを作成
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS calendar_events (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        event_date TEXT NOT NULL,
                        event_time TEXT NOT NULL,
                        title TEXT NOT NULL,
                        url TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # インデックスを作成
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_calendar_events_date 
                    ON calendar_events(event_date)
                """)
                
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_calendar_events_datetime 
                    ON calendar_events(event_date, event_time)
                """)
                
                conn.commit()
                print("✅ カレンダーイベントデータベースの初期化が完了しました")
                
        except Exception as e:
            print(f"❌ データベース初期化エラー: {e}")
            raise
    
    def get_events(self, start_date: str = None, end_date: str = None) -> Dict[str, List[Dict]]:
        """イベントを取得"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                query = "SELECT * FROM calendar_events"
                params = []
                
                if start_date and end_date:
                    query += " WHERE event_date BETWEEN ? AND ?"
                    params.extend([start_date, end_date])
                elif start_date:
                    query += " WHERE event_date >= ?"
                    params.append(start_date)
                elif end_date:
                    query += " WHERE event_date <= ?"
                    params.append(end_date)
                
                query += " ORDER BY event_date, event_time"
                
                cursor.execute(query, params)
                rows = cursor.fetchall()
                
                # 日付ごとにグループ化
                events_by_date = {}
                for row in rows:
                    date_str = row[1]  # event_date
                    if date_str not in events_by_date:
                        events_by_date[date_str] = []
                    
                    events_by_date[date_str].append({
                        'id': row[0],
                        'time': row[2],  # event_time
                        'title': row[3],  # title
                        'url': row[4] or ''  # url
                    })
                
                return events_by_date
                
        except Exception as e:
            print(f"❌ イベント取得エラー: {e}")
            raise
    
    def add_event(self, event_date: str, event_time: str, title: str, url: str = '') -> int:
        """イベントを追加"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute("""
                    INSERT INTO calendar_events (event_date, event_time, title, url)
                    VALUES (?, ?, ?, ?)
                """, (event_date, event_time, title, url))
                
                event_id = cursor.lastrowid
                conn.commit()
                
                print(f"✅ イベントを追加しました (ID: {event_id})")
                return event_id
                
        except Exception as e:
            print(f"❌ イベント追加エラー: {e}")
            raise
    
    def update_event(self, event_id: int, event_date: str, event_time: str, title: str, url: str = '') -> bool:
        """イベントを更新"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute("""
                    UPDATE calendar_events 
                    SET event_date = ?, event_time = ?, title = ?, url = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (event_date, event_time, title, url, event_id))
                
                conn.commit()
                
                if cursor.rowcount > 0:
                    print(f"✅ イベントを更新しました (ID: {event_id})")
                    return True
                else:
                    print(f"❌ イベントが見つかりません (ID: {event_id})")
                    return False
                    
        except Exception as e:
            print(f"❌ イベント更新エラー: {e}")
            raise
    
    def delete_event(self, event_id: int) -> bool:
        """イベントを削除"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute("DELETE FROM calendar_events WHERE id = ?", (event_id,))
                
                conn.commit()
                
                if cursor.rowcount > 0:
                    print(f"✅ イベントを削除しました (ID: {event_id})")
                    return True
                else:
                    print(f"❌ イベントが見つかりません (ID: {event_id})")
                    return False
                    
        except Exception as e:
            print(f"❌ イベント削除エラー: {e}")
            raise

if __name__ == "__main__":
    # テスト
    manager = CalendarSQLiteManager()
    
    # テストイベントを追加
    event_id = manager.add_event("2025-01-15", "14:00", "テストイベント", "https://example.com")
    print(f"追加されたイベントID: {event_id}")
    
    # イベントを取得
    events = manager.get_events()
    print(f"取得されたイベント: {events}")
    
    # イベントを更新
    manager.update_event(event_id, "2025-01-15", "15:00", "更新されたテストイベント", "https://updated.com")
    
    # イベントを削除
    manager.delete_event(event_id)
