#!/usr/bin/env python3
"""
SQLite売上データ管理クラス
"""

import sqlite3
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

class SQLiteSalesManager:
    """SQLite売上データ管理クラス"""
    
    def __init__(self, db_path: str = "sales.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """データベースの初期化"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # 売上データテーブルの作成
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS sales_data (
                        id TEXT PRIMARY KEY,
                        date TEXT NOT NULL,
                        product TEXT NOT NULL,
                        sales REAL NOT NULL,
                        cost REAL NOT NULL,
                        shipping REAL DEFAULT 0,
                        profit REAL DEFAULT 0,
                        profit_rate REAL DEFAULT 0,
                        order_id TEXT,
                        quantity INTEGER DEFAULT 1,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        ebay_fee REAL DEFAULT 0,
                        paypal_fee REAL DEFAULT 0
                    )
                ''')
                
                conn.commit()
                logger.info("SQLite売上データベースの初期化が完了しました")
                
        except Exception as e:
            logger.error(f"データベース初期化エラー: {str(e)}")
    
    def get_sales_data(self, limit: int = None) -> List[Dict[str, Any]]:
        """売上データを取得"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row  # 辞書形式で結果を取得
                cursor = conn.cursor()
                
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
                
                # 辞書形式に変換
                sales_data = []
                for row in results:
                    sales_data.append(dict(row))
                
                logger.info(f"{len(sales_data)}件の売上データを取得しました")
                return sales_data
                
        except Exception as e:
            logger.error(f"売上データ取得エラー: {e}")
            return []
    
    def get_sales_statistics(self) -> Dict[str, Any]:
        """売上統計を取得"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # 基本統計を計算
                cursor.execute("""
                    SELECT 
                        COUNT(*) as total_orders,
                        SUM(sales) as total_sales,
                        SUM(profit) as total_profit,
                        AVG(sales) as avg_order_value
                    FROM sales_data
                """)
                
                result = cursor.fetchone()
                
                if result and result[0] > 0:
                    return {
                        'total_orders': result[0],
                        'total_sales': result[1] or 0,
                        'total_profit': result[2] or 0,
                        'avg_order_value': result[3] or 0
                    }
                else:
                    return {
                        'total_orders': 0,
                        'total_sales': 0,
                        'total_profit': 0,
                        'avg_order_value': 0
                    }
                    
        except Exception as e:
            logger.error(f"売上統計取得エラー: {e}")
            return {
                'total_orders': 0,
                'total_sales': 0,
                'total_profit': 0,
                'avg_order_value': 0
            }
    
    def add_sales_data(self, sales_data: Dict[str, Any]) -> bool:
        """売上データを追加"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute("""
                    INSERT OR REPLACE INTO sales_data (
                        id, date, product, sales, cost, shipping, profit,
                        profit_rate, order_id, quantity, ebay_fee, paypal_fee
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    sales_data.get('id', ''),
                    sales_data.get('date', ''),
                    sales_data.get('product', ''),
                    sales_data.get('sales', 0),
                    sales_data.get('cost', 0),
                    sales_data.get('shipping', 0),
                    sales_data.get('profit', 0),
                    sales_data.get('profit_rate', 0),
                    sales_data.get('order_id', ''),
                    sales_data.get('quantity', 1),
                    sales_data.get('ebay_fee', 0),
                    sales_data.get('paypal_fee', 0)
                ))
                
                conn.commit()
                logger.info(f"売上データを追加しました: {sales_data.get('id', 'unknown')}")
                return True
                
        except Exception as e:
            logger.error(f"売上データ追加エラー: {e}")
            return False
    
    def update_sales_data(self, sales_data: List[Dict[str, Any]]) -> bool:
        """売上データを一括更新"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                for data in sales_data:
                    cursor.execute("""
                        INSERT OR REPLACE INTO sales_data (
                            id, date, product, sales, cost, shipping, profit,
                            profit_rate, order_id, quantity, ebay_fee, paypal_fee
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        data.get('id', ''),
                        data.get('date', ''),
                        data.get('product', ''),
                        data.get('sales', 0),
                        data.get('cost', 0),
                        data.get('shipping', 0),
                        data.get('profit', 0),
                        data.get('profit_rate', 0),
                        data.get('order_id', ''),
                        data.get('quantity', 1),
                        data.get('ebay_fee', 0),
                        data.get('paypal_fee', 0)
                    ))
                
                conn.commit()
                logger.info(f"{len(sales_data)}件の売上データを更新しました")
                return True
                
        except Exception as e:
            logger.error(f"売上データ更新エラー: {e}")
            return False

if __name__ == "__main__":
    # テスト用
    manager = SQLiteSalesManager()
    data = manager.get_sales_data()
    stats = manager.get_sales_statistics()
    
    print(f"売上データ件数: {len(data)}")
    print(f"統計情報: {stats}")
