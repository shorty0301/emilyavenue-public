#!/usr/bin/env python3
"""
eBay出品管理・在庫自動追加システム
"""

import logging
from typing import Dict, Any, Optional
from inventory_database import InventoryDatabase

class EbayListingManager:
    """eBay出品管理・在庫自動追加"""
    
    def __init__(self):
        self.db = InventoryDatabase()
        logging.basicConfig(level=logging.INFO)
    
    def add_listed_product_to_inventory(self, listing_data: Dict[str, Any]) -> bool:
        """出品完了後の商品を在庫管理に自動追加"""
        try:
            # 在庫管理用の商品データを作成（eBayの価格・URLは使用しない）
            product_data = {
                'sku': listing_data.get('sku', ''),
                'ebay_id': listing_data.get('ebay_item_id', ''),
                'url': '',  # 空（元の仕入れ先URLは別途設定）
                'site': 'eBay',
                'price': '',  # 空（元の仕入れ先からスクレイピング）
                'previous_price': '',
                'stock': '出品中',
                'memo': f"eBay出品完了 - {listing_data.get('listing_date', '')}"
            }
            
            # データベースに追加（eBayの価格・URLは使用しない）
            db_product_data = {
                'product_name': '',  # 商品名は空にする
                'sku': listing_data.get('sku', ''),
                'ebay_item_id': listing_data.get('ebay_item_id', ''),
                'url': '',  # 空（元の仕入れ先URLは別途設定）
                'site': 'eBay',
                'current_price': '',  # 空（元の仕入れ先からスクレイピング）
                'current_stock': '',  # 在庫状況は空にする（後で手動で管理）
                'category': '',  # カテゴリは空にする
                'note': f"eBay出品完了 - {listing_data.get('listing_date', '')}"
            }
            
            product_id = self.db.add_product(db_product_data)
            
            if product_id > 0:
                logging.info(f"出品商品をデータベースに追加しました: ID {product_id}, eBay番号 {listing_data.get('ebay_item_id', '')}")
                return True
            else:
                logging.error("出品商品の在庫管理追加に失敗しました")
                return False
                
        except Exception as e:
            logging.error(f"出品商品追加エラー: {str(e)}")
            return False
    
    def update_ebay_item_id(self, product_id: int, ebay_item_id: str) -> bool:
        """既存商品のeBay番号を更新"""
        try:
            update_data = {
                'ebay_item_id': ebay_item_id,
                'note': f"eBay番号更新: {ebay_item_id}"
            }
            
            if self.db.update_product(product_id, update_data):
                logging.info(f"eBay番号を更新しました: 商品ID {product_id} -> eBay番号 {ebay_item_id}")
                return True
            else:
                logging.error(f"eBay番号の更新に失敗しました: 商品ID {product_id}")
                return False
                
        except Exception as e:
            logging.error(f"eBay番号更新エラー: {str(e)}")
            return False
    
    def get_ebay_listings(self) -> list:
        """eBay出品商品一覧を取得"""
        try:
            # eBay商品のみを取得
            products = self.db.get_all_products()
            ebay_products = [p for p in products if p.get('site') == 'eBay']
            
            return ebay_products
            
        except Exception as e:
            logging.error(f"eBay出品一覧取得エラー: {str(e)}")
            return []
    
    def sync_ebay_inventory(self, ebay_api_data: list) -> bool:
        """eBay APIから在庫情報を同期"""
        try:
            for item in ebay_api_data:
                ebay_item_id = item.get('item_id')
                if not ebay_item_id:
                    continue
                
                # 既存商品を検索
                products = self.db.get_all_products()
                existing_product = None
                
                for product in products:
                    if product.get('ebay_item_id') == ebay_item_id:
                        existing_product = product
                        break
                
                if existing_product:
                    # 既存商品の情報を更新
                    update_data = {
                        'current_price': item.get('price'),
                        'current_stock': item.get('quantity'),
                        'note': f"eBay同期: {item.get('sync_date', '')}"
                    }
                    
                    self.db.update_product(existing_product['id'], update_data)
                    logging.info(f"eBay商品情報を更新: {ebay_item_id}")
                else:
                    # 新規商品として追加
                    product_data = {
                        'product_name': item.get('title', ''),
                        'sku': item.get('sku', ''),
                        'ebay_item_id': ebay_item_id,
                        'url': item.get('url', ''),
                        'site': 'eBay',
                        'current_price': item.get('price'),
                        'current_stock': item.get('quantity', ''),
                        'category': item.get('category', ''),
                        'note': f"eBay同期で追加: {item.get('sync_date', '')}"
                    }
                    
                    self.db.add_product(product_data)
                    logging.info(f"eBay商品を新規追加: {ebay_item_id}")
            
            return True
            
        except Exception as e:
            logging.error(f"eBay在庫同期エラー: {str(e)}")
            return False

# 使用例
if __name__ == "__main__":
    manager = EbayListingManager()
    
    # 出品完了後の商品データ例
    sample_listing = {
        'title': 'サンプル商品',
        'sku': 'SAMPLE001',
        'ebay_item_id': '123456789012',
        'ebay_url': 'https://www.ebay.com/itm/123456789012',
        'price': 1000.0,
        'quantity': '10',
        'category': 'Electronics',
        'listing_date': '2024-12-01'
    }
    
    # 在庫管理に自動追加
    success = manager.add_listed_product_to_inventory(sample_listing)
    
    if success:
        print("出品商品を在庫管理に追加しました")
    else:
        print("追加に失敗しました")
