#!/usr/bin/env python3
"""
在庫管理データベース（SQLite）
"""

import sqlite3
import json
from datetime import datetime
from typing import Dict, List, Optional, Any
import logging

class InventoryDatabase:
    """在庫管理データベース"""
    
    def __init__(self, db_path: str = "y.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """データベースの初期化"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # 在庫テーブルの作成
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS inventory (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        product_name TEXT NOT NULL,
                        sku TEXT,
                        ebay_item_id TEXT,
                        url TEXT NOT NULL,
                        site TEXT,
                        current_price REAL,
                        last_price REAL,
                        current_stock TEXT,
                        last_check TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        note TEXT,
                        category TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                # 価格履歴テーブルの作成
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS price_history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        product_id INTEGER,
                        price REAL NOT NULL,
                        stock TEXT,
                        recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (product_id) REFERENCES inventory (id)
                    )
                ''')
                
                conn.commit()
                logging.info("データベースの初期化が完了しました")
                
        except Exception as e:
            logging.error(f"データベース初期化エラー: {str(e)}")
    
    def add_product(self, product_data: Dict[str, Any]) -> int:
        """商品を追加"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT INTO inventory (
                        product_name, sku, ebay_item_id, url, site, current_price, 
                        current_stock, category, note
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    product_data.get('product_name', ''),
                    product_data.get('sku', ''),
                    product_data.get('ebay_item_id', ''),
                    product_data.get('url', ''),
                    product_data.get('site', ''),
                    product_data.get('current_price'),
                    product_data.get('current_stock', ''),
                    product_data.get('category', ''),
                    product_data.get('note', '')
                ))
                
                product_id = cursor.lastrowid
                conn.commit()
                
                # 価格履歴に記録
                if product_data.get('current_price'):
                    self._add_price_history(product_id, product_data['current_price'], product_data.get('current_stock', ''))
                
                logging.info(f"商品を追加しました: ID {product_id}")
                return product_id
                
        except Exception as e:
            logging.error(f"商品追加エラー: {str(e)}")
            return -1
    
    def get_product_by_ebay_id(self, ebay_item_id: str) -> Optional[Dict[str, Any]]:
        """eBay商品IDで商品を検索"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                cursor.execute("""
                    SELECT * FROM inventory 
                    WHERE ebay_item_id = ?
                """, (ebay_item_id,))
                
                row = cursor.fetchone()
                if row:
                    return dict(row)
                return None
                
        except Exception as e:
            logging.error(f"eBay商品ID検索エラー: {str(e)}")
            return None
    
    def update_product(self, product_id: int, update_data: Dict[str, Any]) -> bool:
        """商品情報を更新"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # 更新可能なフィールド
                fields = ['product_name', 'sku', 'ebay_item_id', 'url', 'site', 'current_price', 
                         'current_stock', 'category', 'note']
                
                update_parts = []
                values = []
                
                for field in fields:
                    if field in update_data:
                        update_parts.append(f"{field} = ?")
                        values.append(update_data[field])
                
                if not update_parts:
                    return False
                
                update_parts.append("updated_at = CURRENT_TIMESTAMP")
                values.append(product_id)
                
                query = f"UPDATE inventory SET {', '.join(update_parts)} WHERE id = ?"
                cursor.execute(query, values)
                
                # 価格が変更された場合は履歴に記録
                if 'current_price' in update_data:
                    self._add_price_history(product_id, update_data['current_price'], update_data.get('current_stock', ''))
                
                conn.commit()
                logging.info(f"商品を更新しました: ID {product_id}")
                return True
                
        except Exception as e:
            logging.error(f"商品更新エラー: {str(e)}")
            return False
    
    def delete_product(self, product_id: int) -> bool:
        """商品を削除"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # 価格履歴も削除
                cursor.execute("DELETE FROM price_history WHERE product_id = ?", (product_id,))
                
                # 商品を削除
                cursor.execute("DELETE FROM inventory WHERE id = ?", (product_id,))
                
                conn.commit()
                logging.info(f"商品を削除しました: ID {product_id}")
                return True
                
        except Exception as e:
            logging.error(f"商品削除エラー: {str(e)}")
            return False
    
    def get_all_products(self) -> List[Dict[str, Any]]:
        """全商品を取得"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT id, product_name, sku, ebay_item_id, url, site, current_price, 
                           last_price, current_stock, last_check, note, category
                    FROM inventory
                    ORDER BY updated_at DESC
                ''')
                
                products = []
                for row in cursor.fetchall():
                                    products.append({
                    'id': row[0],
                    'product_name': row[1],
                    'sku': row[2],
                    'ebay_item_id': row[3],
                    'url': row[4],
                    'site': row[5],
                    'current_price': row[6],
                    'last_price': row[7],
                    'current_stock': row[8],
                    'last_check': row[9],
                    'note': row[10],
                    'category': row[11]
                })
                
                return products
                
        except Exception as e:
            logging.error(f"商品取得エラー: {str(e)}")
            return []
    
    def get_product(self, product_id: int) -> Optional[Dict[str, Any]]:
        """特定の商品を取得"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT id, product_name, sku, ebay_item_id, url, site, current_price, 
                           last_price, current_stock, last_check, note, category
                    FROM inventory
                    WHERE id = ?
                ''', (product_id,))
                
                row = cursor.fetchone()
                if row:
                    return {
                        'id': row[0],
                        'product_name': row[1],
                        'sku': row[2],
                        'ebay_item_id': row[3],
                        'url': row[4],
                        'site': row[5],
                        'current_price': row[6],
                        'last_price': row[7],
                        'current_stock': row[8],
                        'last_check': row[9],
                        'note': row[10],
                        'category': row[11]
                    }
                
                return None
                
        except Exception as e:
            logging.error(f"商品取得エラー: {str(e)}")
            return None
    
    def search_products(self, keyword: str) -> List[Dict[str, Any]]:
        """キーワードで商品を検索"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT id, product_name, sku, ebay_item_id, url, site, current_price, 
                           last_price, current_stock, last_check, note, category
                    FROM inventory
                    WHERE product_name LIKE ? OR sku LIKE ? OR note LIKE ?
                    ORDER BY updated_at DESC
                ''', (f'%{keyword}%', f'%{keyword}%', f'%{keyword}%'))
                
                products = []
                for row in cursor.fetchall():
                    products.append({
                        'id': row[0],
                        'product_name': row[1],
                        'sku': row[2],
                        'ebay_item_id': row[3],
                        'url': row[4],
                        'site': row[5],
                        'current_price': row[6],
                        'last_price': row[7],
                        'current_stock': row[8],
                        'last_check': row[9],
                        'note': row[10],
                        'category': row[11]
                    })
                
                return products
                
        except Exception as e:
            logging.error(f"商品検索エラー: {str(e)}")
            return []
    
    def _add_price_history(self, product_id: int, price: float, stock: str):
        """価格履歴を追加"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT INTO price_history (product_id, price, stock)
                    VALUES (?, ?, ?)
                ''', (product_id, price, stock))
                
                conn.commit()
                
        except Exception as e:
            logging.error(f"価格履歴追加エラー: {str(e)}")
    
    def get_price_history(self, product_id: int, limit: int = 10) -> List[Dict[str, Any]]:
        """価格履歴を取得"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT price, stock, recorded_at
                    FROM price_history
                    WHERE product_id = ?
                    ORDER BY recorded_at DESC
                    LIMIT ?
                ''', (product_id, limit))
                
                history = []
                for row in cursor.fetchall():
                    history.append({
                        'price': row[0],
                        'stock': row[1],
                        'recorded_at': row[2]
                    })
                
                return history
                
        except Exception as e:
            logging.error(f"価格履歴取得エラー: {str(e)}")
            return []
    
    def export_to_json(self, file_path: str) -> bool:
        """データをJSONファイルにエクスポート"""
        try:
            products = self.get_all_products()
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(products, f, ensure_ascii=False, indent=2)
            
            logging.info(f"データをエクスポートしました: {file_path}")
            return True
            
        except Exception as e:
            logging.error(f"エクスポートエラー: {str(e)}")
            return False
    
    def import_from_json(self, file_path: str) -> bool:
        """JSONファイルからデータをインポート"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                products = json.load(f)
            
            for product in products:
                # IDは除外して新規追加
                if 'id' in product:
                    del product['id']
                self.add_product(product)
            
            logging.info(f"データをインポートしました: {file_path}")
            return True
            
        except Exception as e:
            logging.error(f"インポートエラー: {str(e)}")
            return False
