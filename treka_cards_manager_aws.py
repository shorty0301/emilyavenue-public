#!/usr/bin/env python3
"""
AWS PostgreSQL対応トレカカード一覧管理クラス
"""

import os
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv
from datetime import datetime
import json
import logging

# 環境変数を読み込み
load_dotenv()

# ログ設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TrekaCardsManagerAWS:
    """AWS PostgreSQL対応トレカカード一覧管理クラス"""
    
    def __init__(self):
        """データベース接続情報を設定"""
        self.db_config = {
            'host': os.getenv('RDS_HOST'),
            'port': int(os.getenv('RDS_PORT', 5432)),
            'database': os.getenv('DATABASE_NAME', 'ebay_db'),
            'user': os.getenv('DB_USERNAME'),
            'password': os.getenv('DB_PASSWORD')
        }
        
        # IAM認証を使用するかどうか
        self.use_iam_auth = os.getenv('USE_IAM_AUTH', 'false').lower() == 'true'
        self.iam_role_arn = os.getenv('IAM_ROLE_ARN')
        
        self.conn = None
        self.init_database()
    
    def get_connection(self):
        """データベース接続を取得"""
        try:
            if self.use_iam_auth and self.iam_role_arn:
                # IAM認証を使用
                import boto3
                session = boto3.Session()
                rds_client = session.client('rds')
                
                password = rds_client.generate_db_auth_token(
                    DBHostname=self.db_config['host'],
                    Port=self.db_config['port'],
                    DBUsername=self.db_config['user']
                )
                
                connection = psycopg2.connect(
                    host=self.db_config['host'],
                    port=self.db_config['port'],
                    database=self.db_config['database'],
                    user=self.db_config['user'],
                    password=password,
                    sslmode='require',
                    cursor_factory=RealDictCursor
                )
            else:
                # 従来の認証情報を使用
                connection = psycopg2.connect(
                    host=self.db_config['host'],
                    port=self.db_config['port'],
                    database=self.db_config['database'],
                    user=self.db_config['user'],
                    password=self.db_config['password'],
                    sslmode='require',
                    cursor_factory=RealDictCursor
                )
            
            logger.info("PostgreSQL接続に成功")
            return connection
            
        except Exception as e:
            logger.error(f"PostgreSQL接続エラー: {e}")
            raise
    
    def init_database(self):
        """データベースとテーブルを初期化"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # トレカカードテーブルを作成
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS treka_cards (
                    id SERIAL PRIMARY KEY,
                    card_name VARCHAR(255) NOT NULL,
                    card_number VARCHAR(100),
                    character VARCHAR(255),
                    series VARCHAR(255),
                    rarity VARCHAR(100),
                    image_url TEXT,
                    quantity INTEGER DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # インデックスを作成
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_treka_cards_card_name 
                ON treka_cards(card_name)
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_treka_cards_series 
                ON treka_cards(series)
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_treka_cards_rarity 
                ON treka_cards(rarity)
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_treka_cards_card_number 
                ON treka_cards(card_number)
            ''')
            
            conn.commit()
            logger.info("✅ PostgreSQLデータベースとテーブルが初期化されました")
            
        except Exception as e:
            logger.error(f"❌ データベース初期化エラー: {e}")
        finally:
            if conn:
                conn.close()
    
    def add_card(self, card_data):
        """カードを追加"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            insert_sql = '''
            INSERT INTO treka_cards (card_name, card_number, character, series, rarity, image_url, quantity)
            VALUES (%(card_name)s, %(card_number)s, %(character)s, %(series)s, %(rarity)s, %(image_url)s, %(quantity)s)
            RETURNING id
            '''
            
            cursor.execute(insert_sql, {
                'card_name': card_data.get('card_name', ''),
                'card_number': card_data.get('card_number', ''),
                'character': card_data.get('character', ''),
                'series': card_data.get('series', ''),
                'rarity': card_data.get('rarity', ''),
                'image_url': card_data.get('image_url', ''),
                'quantity': card_data.get('quantity', 1)
            })
            
            card_id = cursor.fetchone()['id']
            conn.commit()
            
            logger.info(f"カード追加成功: ID {card_id}")
            return {'success': True, 'card_id': card_id}
            
        except Exception as e:
            logger.error(f"❌ カード追加エラー: {e}")
            if conn:
                conn.rollback()
            return {'success': False, 'error': str(e)}
        finally:
            if conn:
                conn.close()
    
    def get_all_cards(self):
        """全てのカードを取得"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            select_sql = '''
            SELECT id, card_name, card_number, character, series, rarity, image_url, quantity, created_at, updated_at
            FROM treka_cards
            ORDER BY card_number ASC
            '''
            
            cursor.execute(select_sql)
            rows = cursor.fetchall()
            
            cards = []
            for row in rows:
                cards.append({
                    'id': row['id'],
                    'card_name': row['card_name'],
                    'card_number': row['card_number'],
                    'character': row['character'],
                    'series': row['series'],
                    'rarity': row['rarity'],
                    'image_url': row['image_url'],
                    'quantity': row['quantity'],
                    'created_at': row['created_at'].isoformat() if row['created_at'] else None,
                    'updated_at': row['updated_at'].isoformat() if row['updated_at'] else None
                })
            
            logger.info(f"全カード取得成功: {len(cards)}枚")
            return {'success': True, 'data': cards}
            
        except Exception as e:
            logger.error(f"❌ カード取得エラー: {e}")
            return {'success': False, 'error': str(e)}
        finally:
            if conn:
                conn.close()
    
    def update_card(self, card_id, card_data):
        """カードを更新"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            update_sql = '''
            UPDATE treka_cards 
            SET card_name = %(card_name)s, card_number = %(card_number)s, character = %(character)s, 
                series = %(series)s, rarity = %(rarity)s, image_url = %(image_url)s, 
                quantity = %(quantity)s, updated_at = CURRENT_TIMESTAMP
            WHERE id = %(card_id)s
            '''
            
            cursor.execute(update_sql, {
                'card_name': card_data.get('card_name', ''),
                'card_number': card_data.get('card_number', ''),
                'character': card_data.get('character', ''),
                'series': card_data.get('series', ''),
                'rarity': card_data.get('rarity', ''),
                'image_url': card_data.get('image_url', ''),
                'quantity': card_data.get('quantity', 1),
                'card_id': card_id
            })
            
            conn.commit()
            logger.info(f"カード更新成功: ID {card_id}")
            return {'success': True}
            
        except Exception as e:
            logger.error(f"❌ カード更新エラー: {e}")
            if conn:
                conn.rollback()
            return {'success': False, 'error': str(e)}
        finally:
            if conn:
                conn.close()
    
    def delete_card(self, card_id):
        """カードを削除"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            delete_sql = "DELETE FROM treka_cards WHERE id = %s"
            cursor.execute(delete_sql, (card_id,))
            
            conn.commit()
            logger.info(f"カード削除成功: ID {card_id}")
            return {'success': True}
            
        except Exception as e:
            logger.error(f"❌ カード削除エラー: {e}")
            if conn:
                conn.rollback()
            return {'success': False, 'error': str(e)}
        finally:
            if conn:
                conn.close()
    
    def search_cards(self, search_term):
        """カードを検索"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            search_sql = '''
            SELECT id, card_name, card_number, character, series, rarity, image_url, quantity, created_at, updated_at
            FROM treka_cards
            WHERE card_name ILIKE %s OR series ILIKE %s OR character ILIKE %s
            ORDER BY created_at DESC
            '''
            
            search_pattern = f"%{search_term}%"
            cursor.execute(search_sql, (search_pattern, search_pattern, search_pattern))
            rows = cursor.fetchall()
            
            cards = []
            for row in rows:
                cards.append({
                    'id': row['id'],
                    'card_name': row['card_name'],
                    'card_number': row['card_number'],
                    'character': row['character'],
                    'series': row['series'],
                    'rarity': row['rarity'],
                    'image_url': row['image_url'],
                    'quantity': row['quantity'],
                    'created_at': row['created_at'].isoformat() if row['created_at'] else None,
                    'updated_at': row['updated_at'].isoformat() if row['updated_at'] else None
                })
            
            logger.info(f"カード検索成功: {len(cards)}件")
            return {'success': True, 'data': cards}
            
        except Exception as e:
            logger.error(f"❌ カード検索エラー: {e}")
            return {'success': False, 'error': str(e)}
        finally:
            if conn:
                conn.close()
    
    def search_cards_by_criteria(self, card_number='', rarity=''):
        """カード番号とレア度でカードを検索"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # 検索条件を構築
            conditions = []
            params = []
            
            if card_number:
                conditions.append("card_number ILIKE %s")
                params.append(f"%{card_number}%")
            
            if rarity:
                conditions.append("rarity = %s")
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
                    'id': row['id'],
                    'card_name': row['card_name'],
                    'card_number': row['card_number'],
                    'character': row['character'],
                    'series': row['series'],
                    'rarity': row['rarity'],
                    'image_url': row['image_url'],
                    'quantity': row['quantity'],
                    'created_at': row['created_at'].isoformat() if row['created_at'] else None,
                    'updated_at': row['updated_at'].isoformat() if row['updated_at'] else None
                }
                cards.append(card)
            
            logger.info(f"カード検索成功: {len(cards)}件")
            return {'success': True, 'data': cards}
            
        except Exception as e:
            logger.error(f"❌ カード検索エラー: {e}")
            return {'success': False, 'error': str(e)}
        finally:
            if conn:
                conn.close()

    def test_connection(self):
        """データベース接続をテスト"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT version();")
            result = cursor.fetchone()
            logger.info(f"PostgreSQL接続テスト成功: {result['version']}")
            return True
        except Exception as e:
            logger.error(f"PostgreSQL接続テスト失敗: {e}")
            return False
        finally:
            if conn:
                conn.close()

if __name__ == "__main__":
    # テスト用
    manager = TrekaCardsManagerAWS()
    if manager.test_connection():
        print("✅ AWS PostgreSQL対応トレカカード管理クラスが初期化されました")
        
        # テストカードの追加
        test_card = {
            'card_name': 'AWSテストカード',
            'card_number': 'ST01-001',
            'character': 'テストキャラクター',
            'series': '受け継がれる意志',
            'rarity': 'SEC',
            'image_url': 'https://via.placeholder.com/200x280/FFD700/000000?text=AWS+Test',
            'quantity': 1
        }
        
        result = manager.add_card(test_card)
        if result['success']:
            print(f"✅ テストカード追加成功: ID {result['card_id']}")
        else:
            print(f"❌ テストカード追加失敗: {result['error']}")
    else:
        print("❌ データベース接続に失敗しました")
