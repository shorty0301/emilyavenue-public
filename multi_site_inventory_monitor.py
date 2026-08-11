#!/usr/bin/env python3
"""
マルチサイト対応在庫監視システム
複数のECサイトから在庫状況と価格を自動取得・監視
"""

import os
import time
import logging
from datetime import datetime
from typing import List, Dict, Any

from multi_site_scraper import MultiSiteScraper
from inventory_database import InventoryDatabase
from slack_notifier import SlackNotifier
from config import COLUMNS, SUPPORTED_SITES, NOTIFICATION_THRESHOLD

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('multi_site_inventory.log'),
        logging.StreamHandler()
    ]
)

class MultiSiteInventoryMonitor:
    """マルチサイト対応在庫監視システム"""
    
    def __init__(self):
        self.scraper = MultiSiteScraper()
        self.db = InventoryDatabase()
        self.slack_notifier = SlackNotifier()
        
    def get_all_products(self) -> List[Dict[str, Any]]:
        """データベースから全商品を取得"""
        try:
            products = self.db.get_all_products()
            logging.info(f"商品数: {len(products)}")
            return products
        except Exception as e:
            logging.error(f"商品取得エラー: {e}")
            return []
    
    def check_product(self, product: Dict[str, Any]) -> Dict[str, Any]:
        """個別商品の在庫・価格チェック"""
        url = product.get('url', '')
        product_name = product.get('name', 'Unknown Product')
        
        if not url:
            logging.warning(f"URLが空です: {product_name}")
            return {
                'success': False,
                'error': 'URL is empty',
                'product_name': product_name
            }
        
        try:
            logging.info(f"商品チェック中: {product_name} ({url})")
            
            # 商品情報を取得
            result = self.scraper.get_product_info(url)
            
            if result['error']:
                logging.error(f"スクレイピングエラー: {result['error']}")
                return {
                    'success': False,
                    'error': result['error'],
                    'product_name': product_name,
                    'url': url
                }
            
            # 結果を整理
            current_price = result['price']
            current_stock = result['stock']
            site_type = result['site']
            last_price = product.get('last_price')
            
            # 価格変更の検出
            price_changed = False
            if current_price and last_price and current_price != last_price:
                price_changed = True
                logging.info(f"価格変更検出: {product_name} - {last_price} → {current_price}")
            
            # 在庫状況の判定
            stock_status = self._analyze_stock_status(current_stock)
            
            # 通知が必要かチェック
            notifications = []
            if stock_status == 'out_of_stock':
                notifications.append('out_of_stock')
            elif current_stock == 'Last 1 Item':
                notifications.append('last_item')
            
            if price_changed:
                notifications.append('price_change')
            
            return {
                'success': True,
                'product_name': product_name,
                'url': url,
                'site_type': site_type,
                'current_price': current_price,
                'current_stock': current_stock,
                'last_price': last_price,
                'price_changed': price_changed,
                'stock_status': stock_status,
                'notifications': notifications
            }
            
        except Exception as e:
            logging.error(f"商品チェックエラー: {product_name} - {e}")
            return {
                'success': False,
                'error': str(e),
                'product_name': product_name,
                'url': url
            }
    
    def _analyze_stock_status(self, stock_text: str) -> str:
        """在庫状況を分析"""
        if not stock_text:
            return 'unknown'
        
        stock_lower = stock_text.lower()
        
        # 在庫切れの判定
        out_of_stock_keywords = [
            'out of stock', 'sold out', 'unavailable', '在庫切れ',
            'sold', 'auction ended', '終了'
        ]
        
        for keyword in out_of_stock_keywords:
            if keyword in stock_lower:
                return 'out_of_stock'
        
        # 在庫不足の判定（ラスト1点のみ）
        if 'last 1 item' in stock_lower or '残り1点' in stock_lower:
            return 'low_stock'
        
        # 在庫ありの判定
        in_stock_keywords = [
            'in stock', 'available', 'ready to ship', '在庫あり',
            'bidding active', '入札中'
        ]
        
        for keyword in in_stock_keywords:
            if keyword in stock_lower:
                return 'in_stock'
        
        return 'unknown'
    
    def send_notifications(self, check_result: Dict[str, Any]):
        """通知を送信"""
        if not check_result['success']:
            return
        
        notifications = check_result.get('notifications', [])
        product_name = check_result['product_name']
        url = check_result['url']
        
        for notification_type in notifications:
            try:
                if notification_type == 'out_of_stock':
                    self.slack_notifier.notify_out_of_stock(product_name, url)
                    logging.info(f"在庫切れ通知送信: {product_name}")
                
                elif notification_type == 'low_stock':
                    stock_info = check_result['current_stock']
                    self.slack_notifier.notify_low_stock(product_name, url, stock_info)
                    logging.info(f"在庫不足通知送信: {product_name}")
                
                elif notification_type == 'last_item':
                    self.slack_notifier.notify_last_item(product_name, url)
                    logging.info(f"ラスト1点通知送信: {product_name}")
                
                elif notification_type == 'price_change':
                    old_price = check_result['last_price']
                    new_price = check_result['current_price']
                    self.slack_notifier.notify_price_change(product_name, url, old_price, new_price)
                    logging.info(f"価格変更通知送信: {product_name}")
                
            except Exception as e:
                logging.error(f"通知送信エラー: {notification_type} - {e}")
    
    def update_spreadsheet(self, check_result: Dict[str, Any]):
        """スプレッドシートを更新"""
        if not check_result['success']:
            return
        
        try:
            # 更新データを準備
            update_data = {
                'current_price': check_result['current_price'],
                'current_stock': check_result['current_stock'],
                'site_type': check_result['site_type'],
                'last_check': datetime.now().strftime('%Y-%m-%d %H:%M'),
            }
            
            # 価格変更があった場合、前回価格を更新
            if check_result['price_changed']:
                update_data['last_price'] = check_result['last_price']
            
            # 通知履歴を更新
            notifications = check_result.get('notifications', [])
            if notifications:
                note_parts = []
                for notification_type in notifications:
                    if notification_type == 'out_of_stock':
                        note_parts.append('在庫切れ通知')
                    elif notification_type == 'low_stock':
                        note_parts.append('在庫不足通知')
                    elif notification_type == 'last_item':
                        note_parts.append('ラスト1点通知')
                    elif notification_type == 'price_change':
                        note_parts.append('価格変更通知')
                
                update_data['note'] = f"{datetime.now().strftime('%Y-%m-%d %H:%M')}: {', '.join(note_parts)}"
            
            # スプレッドシートを更新
            self.sheets_manager.update_product(check_result['product_name'], update_data)
            logging.info(f"スプレッドシート更新完了: {check_result['product_name']}")
            
        except Exception as e:
            logging.error(f"スプレッドシート更新エラー: {check_result['product_name']} - {e}")
    
    def run_monitoring(self):
        """在庫監視を実行"""
        logging.info("マルチサイト在庫監視を開始")
        
        # 全商品を取得
        products = self.get_all_products()
        
        if not products:
            logging.warning("監視対象の商品が見つかりません")
            return
        
        success_count = 0
        error_count = 0
        
        for i, product in enumerate(products, 1):
            logging.info(f"進捗: {i}/{len(products)}")
            
            # 商品チェック
            check_result = self.check_product(product)
            
            if check_result['success']:
                success_count += 1
                
                # 通知送信
                self.send_notifications(check_result)
                
                # スプレッドシート更新
                self.update_spreadsheet(check_result)
                
            else:
                error_count += 1
                logging.error(f"チェック失敗: {check_result['product_name']} - {check_result['error']}")
            
            # リクエスト間隔を空ける
            time.sleep(2)
        
        logging.info(f"監視完了 - 成功: {success_count}, エラー: {error_count}")
    
    def run_single_product_test(self, url: str):
        """単一商品のテスト実行"""
        logging.info(f"単一商品テスト: {url}")
        
        # テスト用の商品データ
        test_product = {
            'name': 'Test Product',
            'url': url
        }
        
        # 商品チェック
        check_result = self.check_product(test_product)
        
        if check_result['success']:
            print(f"\n=== テスト結果 ===")
            print(f"商品名: {check_result['product_name']}")
            print(f"サイト: {check_result['site_type']}")
            print(f"現在価格: {check_result['current_price']}")
            print(f"在庫状況: {check_result['current_stock']}")
            print(f"在庫ステータス: {check_result['stock_status']}")
            
            if check_result['notifications']:
                print(f"通知: {', '.join(check_result['notifications'])}")
        else:
            print(f"テスト失敗: {check_result['error']}")

def main():
    """メイン実行"""
    monitor = MultiSiteInventoryMonitor()
    
    print("マルチサイト在庫監視システム")
    print("=" * 50)
    print("1. 全商品の監視実行")
    print("2. 単一商品のテスト")
    print("3. 終了")
    
    choice = input("\n選択してください (1-3): ").strip()
    
    if choice == '1':
        monitor.run_monitoring()
    elif choice == '2':
        url = input("テストするURLを入力してください: ").strip()
        if url:
            monitor.run_single_product_test(url)
        else:
            print("URLが入力されていません")
    elif choice == '3':
        print("終了します")
    else:
        print("無効な選択です")

if __name__ == "__main__":
    main()


