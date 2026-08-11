#!/usr/bin/env python3
"""
AWS IAM認証対応データベース管理クラス
"""

import os
import boto3
import psycopg2
from psycopg2.extras import RealDictCursor
import logging
from typing import Optional, Dict, Any, List
from contextlib import contextmanager
import json
from botocore.exceptions import ClientError

# ログ設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DatabaseManager:
    """AWS IAM認証対応データベース管理クラス"""
    
    def __init__(self, 
                 rds_host: str = None,
                 rds_port: int = 5432,
                 database_name: str = "ebay_db",
                 iam_role_arn: str = None,
                 region: str = "ap-northeast-1"):
        """
        データベース管理クラスの初期化
        
        Args:
            rds_host: RDSエンドポイント
            rds_port: RDSポート（デフォルト: 5432）
            database_name: データベース名
            iam_role_arn: IAMロールARN
            region: AWSリージョン
        """
        self.rds_host = rds_host or os.getenv('RDS_HOST')
        self.rds_port = rds_port
        self.database_name = database_name
        self.iam_role_arn = iam_role_arn or os.getenv('IAM_ROLE_ARN')
        self.region = region
        
        # AWSクライアントの初期化
        self.session = boto3.Session(region_name=self.region)
        self.rds_client = self.session.client('rds')
        self.iam_client = self.session.client('iam')
        
        logger.info(f"DatabaseManager初期化完了: {self.rds_host}:{self.rds_port}/{self.database_name}")
    
    def get_db_token(self, username: str = "ebay-app-user") -> str:
        """
        IAM認証トークンを取得
        
        Args:
            username: データベースユーザー名
            
        Returns:
            IAM認証トークン
        """
        try:
            logger.info(f"IAM認証トークンを取得中... (ユーザー: {username})")
            
            # IAM認証トークンを生成
            token = self.session.client('rds').generate_db_auth_token(
                DBHostname=self.rds_host,
                Port=self.rds_port,
                DBUsername=username
            )
            
            logger.info("IAM認証トークンの取得に成功")
            return token
            
        except ClientError as e:
            logger.error(f"IAM認証トークン取得エラー: {e}")
            raise
        except Exception as e:
            logger.error(f"予期しないエラー: {e}")
            raise
    
    @contextmanager
    def get_connection(self, use_iam_auth: bool = False):
        """
        データベース接続のコンテキストマネージャー
        
        Args:
            use_iam_auth: IAM認証を使用するかどうか
        """
        connection = None
        try:
            if use_iam_auth:
                # IAM認証を使用
                password = self.get_db_token()
                connection = psycopg2.connect(
                    host=self.rds_host,
                    port=self.rds_port,
                    database=self.database_name,
                    user="ebay-app-user",
                    password=password,
                    sslmode='require',
                    cursor_factory=RealDictCursor
                )
            else:
                # 従来の認証情報を使用
                connection = psycopg2.connect(
                    host=self.rds_host,
                    port=self.rds_port,
                    database=self.database_name,
                    user=os.getenv('DB_USERNAME'),
                    password=os.getenv('DB_PASSWORD'),
                    sslmode='require',
                    cursor_factory=RealDictCursor
                )
            
            logger.info("データベース接続に成功")
            yield connection
            
        except Exception as e:
            logger.error(f"データベース接続エラー: {e}")
            if connection:
                connection.rollback()
            raise
        finally:
            if connection:
                connection.close()
                logger.info("データベース接続を閉じました")
    
    def test_connection(self, use_iam_auth: bool = False) -> bool:
        """
        データベース接続をテスト
        
        Args:
            use_iam_auth: IAM認証を使用するかどうか
            
        Returns:
            接続成功時True
        """
        try:
            with self.get_connection(use_iam_auth) as conn:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT version();")
                    result = cursor.fetchone()
                    logger.info(f"データベース接続テスト成功: {result['version']}")
                    return True
        except Exception as e:
            logger.error(f"データベース接続テスト失敗: {e}")
            return False
    
    def execute_query(self, query: str, params: list = None, fetch_one: bool = False, use_iam_auth: bool = False):
        """
        汎用クエリ実行メソッド
        
        Args:
            query: 実行するSQLクエリ
            params: クエリパラメータ
            fetch_one: 単一レコードを取得するかどうか
            use_iam_auth: IAM認証を使用するかどうか
            
        Returns:
            クエリ結果
        """
        try:
            with self.get_connection(use_iam_auth) as conn:
                with conn.cursor() as cursor:
                    cursor.execute(query, params)
                    
                    if fetch_one:
                        result = cursor.fetchone()
                    else:
                        result = cursor.fetchall()
                    
                    conn.commit()
                    return result
        except Exception as e:
            logger.error(f"クエリ実行エラー: {e}")
            raise
    
    # カレンダーイベント管理メソッド
    def get_calendar_events(self, start_date: str = None, end_date: str = None, use_iam_auth: bool = False) -> dict:
        """カレンダーイベントを取得"""
        try:
            query = "SELECT * FROM calendar_events"
            params = []
            
            if start_date and end_date:
                query += " WHERE event_date BETWEEN %s AND %s"
                params.extend([start_date, end_date])
            elif start_date:
                query += " WHERE event_date >= %s"
                params.append(start_date)
            elif end_date:
                query += " WHERE event_date <= %s"
                params.append(end_date)
            
            query += " ORDER BY event_date, event_time"
            
            events = self.execute_query(query, params, use_iam_auth=use_iam_auth)
            
            # 日付ごとにグループ化
            events_by_date = {}
            for event in events:
                date_str = event['event_date'].strftime('%Y-%m-%d')
                if date_str not in events_by_date:
                    events_by_date[date_str] = []
                
                events_by_date[date_str].append({
                    'id': event['id'],
                    'time': event['event_time'].strftime('%H:%M'),
                    'title': event['title'],
                    'url': event['url'] or ''
                })
            
            return events_by_date
            
        except Exception as e:
            logger.error(f"カレンダーイベント取得エラー: {e}")
            raise
    
    def add_calendar_event(self, event_date: str, event_time: str, title: str, url: str = '', use_iam_auth: bool = False) -> int:
        """カレンダーイベントを追加"""
        try:
            query = """
                INSERT INTO calendar_events (event_date, event_time, title, url)
                VALUES (%s, %s, %s, %s)
                RETURNING id
            """
            
            result = self.execute_query(query, [event_date, event_time, title, url], fetch_one=True, use_iam_auth=use_iam_auth)
            return result['id']
            
        except Exception as e:
            logger.error(f"カレンダーイベント追加エラー: {e}")
            raise
    
    def update_calendar_event(self, event_id: int, event_date: str, event_time: str, title: str, url: str = '', use_iam_auth: bool = False) -> bool:
        """カレンダーイベントを更新"""
        try:
            query = """
                UPDATE calendar_events 
                SET event_date = %s, event_time = %s, title = %s, url = %s, updated_at = CURRENT_TIMESTAMP
                WHERE id = %s
            """
            
            self.execute_query(query, [event_date, event_time, title, url, event_id], use_iam_auth=use_iam_auth)
            return True
            
        except Exception as e:
            logger.error(f"カレンダーイベント更新エラー: {e}")
            raise
    
    def delete_calendar_event(self, event_id: int, use_iam_auth: bool = False) -> bool:
        """カレンダーイベントを削除"""
        try:
            query = "DELETE FROM calendar_events WHERE id = %s"
            self.execute_query(query, [event_id], use_iam_auth=use_iam_auth)
            return True
            
        except Exception as e:
            logger.error(f"カレンダーイベント削除エラー: {e}")
            raise
    
    def create_tables(self, use_iam_auth: bool = False):
        """必要なテーブルを作成"""
        try:
            with self.get_connection(use_iam_auth) as conn:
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
                    
                    # 売上データテーブル
                    cursor.execute("""
                        CREATE TABLE IF NOT EXISTS sales_data (
                            id TEXT PRIMARY KEY,
                            date TEXT NOT NULL,
                            product TEXT NOT NULL,
                            sales DECIMAL(10,2) NOT NULL,
                            cost DECIMAL(10,2) NOT NULL,
                            shipping DECIMAL(10,2) NOT NULL,
                            profit DECIMAL(10,2) NOT NULL,
                            profit_rate DECIMAL(5,2) NOT NULL,
                            order_id TEXT,
                            quantity INTEGER,
                            ebay_fee DECIMAL(10,2) DEFAULT 0,
                            paypal_fee DECIMAL(10,2) DEFAULT 0,
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        );
                    """)
                    
                    # インデックスの作成
                    cursor.execute("""
                        CREATE INDEX IF NOT EXISTS idx_inventory_sku 
                        ON inventory(sku);
                    """)
                    
                    cursor.execute("""
                        CREATE INDEX IF NOT EXISTS idx_inventory_ebay_item_id 
                        ON inventory(ebay_item_id);
                    """)
                    
                    cursor.execute("""
                        CREATE INDEX IF NOT EXISTS idx_price_history_product_id 
                        ON price_history(product_id);
                    """)
                    
                    # カレンダーイベントテーブル
                    cursor.execute("""
                        CREATE TABLE IF NOT EXISTS calendar_events (
                            id SERIAL PRIMARY KEY,
                            event_date DATE NOT NULL,
                            event_time TIME NOT NULL,
                            title VARCHAR(255) NOT NULL,
                            url TEXT,
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        );
                    """)
                    
                    # カレンダーイベント用のインデックス
                    cursor.execute("""
                        CREATE INDEX IF NOT EXISTS idx_calendar_events_date 
                        ON calendar_events(event_date);
                    """)
                    
                    cursor.execute("""
                        CREATE INDEX IF NOT EXISTS idx_calendar_events_datetime 
                        ON calendar_events(event_date, event_time);
                    """)
                    
                    cursor.execute("""
                        CREATE INDEX IF NOT EXISTS idx_sales_data_date 
                        ON sales_data(date);
                    """)
                    
                    cursor.execute("""
                        CREATE INDEX IF NOT EXISTS idx_sales_data_order_id 
                        ON sales_data(order_id);
                    """)
                    
                    conn.commit()
                    logger.info("テーブルとインデックスの作成が完了しました")
                    
        except Exception as e:
            logger.error(f"テーブル作成エラー: {e}")
            raise
    
    def get_inventory_data(self, limit: int = 100) -> list:
        """在庫データを取得"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT * FROM inventory 
                        ORDER BY updated_at DESC 
                        LIMIT %s;
                    """, (limit,))
                    
                    results = cursor.fetchall()
                    logger.info(f"{len(results)}件の在庫データを取得しました")
                    return results
                    
        except Exception as e:
            logger.error(f"在庫データ取得エラー: {e}")
            return []
    
    def add_inventory_item(self, item_data: Dict[str, Any]) -> bool:
        """在庫アイテムを追加"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        INSERT INTO inventory (
                            product_name, current_price, url, site, 
                            note, category, current_stock
                        ) VALUES (
                            %(product_name)s, %(current_price)s, %(url)s, %(site)s,
                            %(note)s, %(category)s, %(current_stock)s
                        )
                    """, {
                        'product_name': item_data.get('product_name', ''),
                        'current_price': item_data.get('price', 0),
                        'url': item_data.get('product_url', ''),
                        'site': item_data.get('source_site', ''),
                        'note': f"検索キーワード: {item_data.get('search_term', '')}",
                        'category': item_data.get('search_term', ''),
                        'current_stock': item_data.get('status', 'available')
                    })
                    conn.commit()
                    logger.info(f"在庫アイテムを追加しました: {item_data.get('product_name')}")
                    return True
        except Exception as e:
            logger.error(f"在庫アイテム追加エラー: {e}")
            return False
    
    def update_inventory_item(self, item_id: int, item_data: Dict[str, Any]) -> bool:
        """在庫アイテムを更新"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    set_clauses = []
                    values = {'id': item_id}
                    
                    for key, value in item_data.items():
                        if key != 'id':
                            set_clauses.append(f"{key} = %({key})s")
                            values[key] = value
                    
                    if set_clauses:
                        query = f"""
                            UPDATE inventory 
                            SET {', '.join(set_clauses)}
                            WHERE id = %(id)s
                        """
                        cursor.execute(query, values)
                        conn.commit()
                        logger.info(f"在庫アイテムを更新しました: ID {item_id}")
                        return True
        except Exception as e:
            logger.error(f"在庫アイテム更新エラー: {e}")
            return False
    
    def delete_inventory_item(self, item_id: int) -> bool:
        """在庫アイテムを削除"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("DELETE FROM inventory WHERE id = %s", (item_id,))
                    conn.commit()
                    logger.info(f"在庫アイテムを削除しました: ID {item_id}")
                    return True
        except Exception as e:
            logger.error(f"在庫アイテム削除エラー: {e}")
            return False
    
    # 売上管理メソッド
    def get_sales_data(self, limit: int = None) -> List[Dict[str, Any]]:
        """売上データを取得"""
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    query = """
                        SELECT id, date, product, sales, cost, shipping, profit, 
                               profit_rate, order_id, quantity, ebay_fee, paypal_fee,
                               created_at, updated_at
                        FROM sales_data
                        ORDER BY date DESC
                    """
                    if limit:
                        query += f" LIMIT {limit}"
                    
                    cursor.execute(query)
                    results = cursor.fetchall()
                    logger.info(f"{len(results)}件の売上データを取得しました")
                    return results
                    
        except Exception as e:
            logger.error(f"売上データ取得エラー: {e}")
            return []
    
    def add_sales_data(self, sales_data: Dict[str, Any]) -> bool:
        """売上データを追加"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        INSERT INTO sales_data (
                            id, date, product, sales, cost, shipping, profit,
                            profit_rate, order_id, quantity, ebay_fee, paypal_fee
                        ) VALUES (
                            %(id)s, %(date)s, %(product)s, %(sales)s, %(cost)s, %(shipping)s,
                            %(profit)s, %(profit_rate)s, %(order_id)s, %(quantity)s,
                            %(ebay_fee)s, %(paypal_fee)s
                        )
                        ON CONFLICT (id) DO UPDATE SET
                            date = EXCLUDED.date,
                            product = EXCLUDED.product,
                            sales = EXCLUDED.sales,
                            cost = EXCLUDED.cost,
                            shipping = EXCLUDED.shipping,
                            profit = EXCLUDED.profit,
                            profit_rate = EXCLUDED.profit_rate,
                            order_id = EXCLUDED.order_id,
                            quantity = EXCLUDED.quantity,
                            ebay_fee = EXCLUDED.ebay_fee,
                            paypal_fee = EXCLUDED.paypal_fee,
                            updated_at = CURRENT_TIMESTAMP
                    """, sales_data)
                    conn.commit()
                    logger.info(f"売上データを追加しました: {sales_data.get('id')}")
                    return True
        except Exception as e:
            logger.error(f"売上データ追加エラー: {e}")
            return False
    
    def update_sales_data(self, sales_id: str, sales_data: Dict[str, Any]) -> bool:
        """売上データを更新"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    set_clauses = []
                    values = {'id': sales_id}
                    
                    for key, value in sales_data.items():
                        if key != 'id':
                            set_clauses.append(f"{key} = %({key})s")
                            values[key] = value
                    
                    if set_clauses:
                        values['updated_at'] = 'CURRENT_TIMESTAMP'
                        set_clauses.append("updated_at = %(updated_at)s")
                        
                        query = f"""
                            UPDATE sales_data 
                            SET {', '.join(set_clauses)}
                            WHERE id = %(id)s
                        """
                        cursor.execute(query, values)
                        conn.commit()
                        logger.info(f"売上データを更新しました: {sales_id}")
                        return True
        except Exception as e:
            logger.error(f"売上データ更新エラー: {e}")
            return False
    
    def delete_sales_data(self, sales_id: str) -> bool:
        """売上データを削除"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("DELETE FROM sales_data WHERE id = %s", (sales_id,))
                    conn.commit()
                    logger.info(f"売上データを削除しました: {sales_id}")
                    return True
        except Exception as e:
            logger.error(f"売上データ削除エラー: {e}")
            return False
    
    def get_sales_statistics(self) -> Dict[str, Any]:
        """売上統計を取得"""
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute("""
                        SELECT 
                            COUNT(*) as total_orders,
                            COALESCE(SUM(sales), 0) as total_sales,
                            COALESCE(SUM(profit), 0) as total_profit,
                            COALESCE(AVG(sales), 0) as avg_order_value,
                            COALESCE(AVG(profit_rate), 0) as avg_profit_rate
                        FROM sales_data
                    """)
                    result = cursor.fetchone()
                    return dict(result) if result else {}
        except Exception as e:
            logger.error(f"売上統計取得エラー: {e}")
            return {}
    
    def update_inventory_price(self, product_id: int, new_price: float, new_stock: str):
        """在庫価格と在庫数を更新"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    # 現在の価格を取得
                    cursor.execute("""
                        SELECT current_price FROM inventory WHERE id = %s;
                    """, (product_id,))
                    
                    result = cursor.fetchone()
                    if result:
                        old_price = result['current_price']
                        
                        # 在庫情報を更新
                        cursor.execute("""
                            UPDATE inventory 
                            SET current_price = %s, current_stock = %s, 
                                last_price = %s, updated_at = CURRENT_TIMESTAMP
                            WHERE id = %s;
                        """, (new_price, new_stock, old_price, product_id))
                        
                        # 価格履歴を追加
                        cursor.execute("""
                            INSERT INTO price_history (product_id, price, stock)
                            VALUES (%s, %s, %s);
                        """, (product_id, new_price, new_stock))
                        
                        conn.commit()
                        logger.info(f"商品ID {product_id} の価格と在庫を更新しました")
                    else:
                        logger.warning(f"商品ID {product_id} が見つかりませんでした")
                        
        except Exception as e:
            logger.error(f"在庫更新エラー: {e}")
            raise

def main():
    """テスト実行"""
    try:
        # 環境変数の確認
        required_vars = ['RDS_HOST', 'IAM_ROLE_ARN']
        missing_vars = [var for var in required_vars if not os.getenv(var)]
        
        if missing_vars:
            logger.error(f"必要な環境変数が設定されていません: {missing_vars}")
            return
        
        # データベース管理クラスの初期化
        db_manager = DatabaseManager()
        
        # 接続テスト
        if db_manager.test_connection():
            logger.info("✅ データベース接続テスト成功")
            
            # テーブル作成
            db_manager.create_tables()
            
            # サンプルデータの取得
            inventory_data = db_manager.get_inventory_data(limit=5)
            logger.info(f"取得した在庫データ: {len(inventory_data)}件")
            
        else:
            logger.error("❌ データベース接続テスト失敗")
            
    except Exception as e:
        logger.error(f"テスト実行エラー: {e}")

if __name__ == "__main__":
    main()
