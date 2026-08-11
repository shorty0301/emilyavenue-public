#!/usr/bin/env python3
"""
eBayトレカカード一覧管理クラス
"""

import sqlite3
import os
from dotenv import load_dotenv
from datetime import datetime
import json

# 環境変数を読み込み
load_dotenv()

class TrekaCardsManager:
    """トレカカード一覧管理クラス"""
    
    def __init__(self):
        """データベース接続情報を設定"""
        self.db_path = 'treka_cards.db'
        self.conn = None
        self.init_database()
    
    def init_database(self):
        """データベースとテーブルを初期化"""
        try:
            self.conn = sqlite3.connect(self.db_path)
            cursor = self.conn.cursor()
            
            # テーブルを作成
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS treka_cards (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    card_name TEXT NOT NULL,
                    card_number TEXT,
                    character TEXT,
                    series TEXT,
                    rarity TEXT,
                    image_url TEXT,
                    quantity INTEGER DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # 既存のテーブルに数量カラムを追加（マイグレーション）
            try:
                cursor.execute("ALTER TABLE treka_cards ADD COLUMN quantity INTEGER DEFAULT 1")
                print("✅ 数量カラムを追加しました")
            except sqlite3.OperationalError:
                # カラムが既に存在する場合はエラーを無視
                pass
            
            self.conn.commit()
            print("✅ データベースとテーブルが初期化されました")
            
        except Exception as e:
            print(f"❌ データベース初期化エラー: {e}")
        finally:
            if self.conn:
                self.conn.close()
                self.conn = None
    
    def add_card(self, card_data):
        """カードを追加"""
        try:
            self.conn = sqlite3.connect(self.db_path)
            cursor = self.conn.cursor()
            
            insert_sql = '''
            INSERT INTO treka_cards (card_name, card_number, character, series, rarity, image_url, quantity)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            '''
            
            cursor.execute(insert_sql, (
                card_data.get('card_name', ''),
                card_data.get('card_number', ''),
                card_data.get('character', ''),
                card_data.get('series', ''),
                card_data.get('rarity', ''),
                card_data.get('image_url', ''),
                card_data.get('quantity', 1)
            ))
            
            card_id = cursor.lastrowid
            self.conn.commit()
            
            return {'success': True, 'card_id': card_id}
            
        except Exception as e:
            print(f"❌ カード追加エラー: {e}")
            if self.conn:
                self.conn.rollback()
            return {'success': False, 'error': str(e)}
        finally:
            if self.conn:
                self.conn.close()
                self.conn = None
    
    def get_all_cards(self):
        """全てのカードを取得"""
        try:
            self.conn = sqlite3.connect(self.db_path)
            cursor = self.conn.cursor()
            
            select_sql = '''
            SELECT id, card_name, card_number, character, series, rarity, image_url, quantity, created_at
            FROM treka_cards
            ORDER BY card_number ASC
            '''
            
            cursor.execute(select_sql)
            rows = cursor.fetchall()
            
            cards = []
            for row in rows:
                cards.append({
                    'id': row[0],
                    'card_name': row[1],
                    'card_number': row[2],
                    'character': row[3],
                    'series': row[4],
                    'rarity': row[5],
                    'image_url': row[6],
                    'quantity': row[7],
                    'created_at': row[8]
                })
            
            return {'success': True, 'data': cards}
            
        except Exception as e:
            print(f"❌ カード取得エラー: {e}")
            return {'success': False, 'error': str(e)}
        finally:
            if self.conn:
                self.conn.close()
                self.conn = None
    
    def update_card(self, card_id, card_data):
        """カードを更新"""
        try:
            self.conn = sqlite3.connect(self.db_path)
            cursor = self.conn.cursor()
            
            update_sql = '''
            UPDATE treka_cards 
            SET card_name = ?, card_number = ?, character = ?, 
                series = ?, rarity = ?, image_url = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            '''
            
            cursor.execute(update_sql, (
                card_data.get('card_name', ''),
                card_data.get('card_number', ''),
                card_data.get('character', ''),
                card_data.get('series', ''),
                card_data.get('rarity', ''),
                card_data.get('image_url', ''),
                card_id
            ))
            
            self.conn.commit()
            return {'success': True}
            
        except Exception as e:
            print(f"❌ カード更新エラー: {e}")
            if self.conn:
                self.conn.rollback()
            return {'success': False, 'error': str(e)}
        finally:
            if self.conn:
                self.conn.close()
                self.conn = None
    
    def delete_card(self, card_id):
        """カードを削除"""
        try:
            self.conn = sqlite3.connect(self.db_path)
            cursor = self.conn.cursor()
            
            delete_sql = "DELETE FROM treka_cards WHERE id = ?"
            cursor.execute(delete_sql, (card_id,))
            
            self.conn.commit()
            return {'success': True}
            
        except Exception as e:
            print(f"❌ カード削除エラー: {e}")
            if self.conn:
                self.conn.rollback()
            return {'success': False, 'error': str(e)}
        finally:
            if self.conn:
                self.conn.close()
                self.conn = None
    
    def search_cards(self, search_term):
        """カードを検索"""
        try:
            self.conn = sqlite3.connect(self.db_path)
            cursor = self.conn.cursor()
            
            search_sql = '''
            SELECT id, card_name, card_number, character, series, rarity, image_url, created_at
            FROM treka_cards
            WHERE card_name LIKE ? OR series LIKE ? OR character LIKE ?
            ORDER BY created_at DESC
            '''
            
            search_pattern = f"%{search_term}%"
            cursor.execute(search_sql, (search_pattern, search_pattern, search_pattern))
            rows = cursor.fetchall()
            
            cards = []
            for row in rows:
                cards.append({
                    'id': row[0],
                    'card_name': row[1],
                    'card_number': row[2],
                    'character': row[3],
                    'series': row[4],
                    'rarity': row[5],
                    'image_url': row[6],
                    'quantity': row[7],
                    'created_at': row[8]
                })
            
            return {'success': True, 'data': cards}
            
        except Exception as e:
            print(f"❌ カード検索エラー: {e}")
            return {'success': False, 'error': str(e)}
        finally:
            if self.conn:
                self.conn.close()
    
    def search_cards_by_criteria(self, card_number='', rarity=''):
        """カード番号とレア度でカードを検索"""
        try:
            self.conn = sqlite3.connect(self.db_path)
            cursor = self.conn.cursor()
            
            # 検索条件を構築
            conditions = []
            params = []
            
            if card_number:
                conditions.append("card_number LIKE ?")
                params.append(f"%{card_number}%")
            
            if rarity:
                conditions.append("rarity = ?")
                params.append(rarity)
            
            if conditions:
                where_clause = " WHERE " + " AND ".join(conditions)
            else:
                where_clause = ""
            
            select_sql = f'''
            SELECT id, card_name, card_number, character, series, rarity, image_url, quantity, created_at, updated_at
            FROM treka_cards{where_clause}
            ORDER BY card_number ASC
            '''
            
            cursor.execute(select_sql, params)
            rows = cursor.fetchall()
            
            cards = []
            for row in rows:
                card = {
                    'id': row[0],
                    'card_name': row[1],
                    'card_number': row[2],
                    'character': row[3],
                    'series': row[4],
                    'rarity': row[5],
                    'image_url': row[6],
                    'quantity': row[7],
                    'created_at': row[8],
                    'updated_at': row[9]
                }
                cards.append(card)
            
            return {'success': True, 'data': cards}
            
        except Exception as e:
            print(f"❌ カード検索エラー: {e}")
            return {'success': False, 'error': str(e)}
        finally:
            if self.conn:
                self.conn.close()
                self.conn = None

if __name__ == "__main__":
    # テスト用
    manager = TrekaCardsManager()
    print("✅ トレカカード管理クラスが初期化されました")