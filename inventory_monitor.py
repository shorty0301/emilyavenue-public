import logging
import time
import re
from datetime import datetime
from ebay_scraper import EbayScraper
from inventory_database import InventoryDatabase
from slack_notifier import SlackNotifier
from config import NOTIFICATION_THRESHOLD

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('inventory_monitor.log'),
        logging.StreamHandler()
    ]
)

class InventoryMonitor:
    def __init__(self):
        self.ebay_scraper = EbayScraper()
        self.db = InventoryDatabase()
        self.slack_notifier = SlackNotifier()
        
    def run_monitoring(self):
        """在庫監視を実行"""
        logging.info("在庫監視を開始します")
        
        # データベースから商品データを取得
        products = self.db.get_all_products()
        if not products:
            logging.warning("監視対象の商品が見つかりませんでした")
            return
        
        logging.info(f"{len(products)}件の商品を監視します")
        
        for product in products:
            try:
                self._process_product(product)
                time.sleep(2)  # リクエスト間隔を空ける
            except Exception as e:
                logging.error(f"商品処理エラー (ID {product['id']}): {str(e)}")
                continue
        
        logging.info("在庫監視が完了しました")
    
    def _process_product(self, product):
        """個別商品を処理"""
        product_id = product['id']
        product_name = product['product_name']
        url = product['url']
        
        logging.info(f"商品を処理中: {product_name} (ID {product_id})")
        
        # eBayから商品情報を取得
        product_info = self.ebay_scraper.get_product_info(url)
        
        if product_info['error']:
            logging.error(f"商品情報取得エラー: {product_info['error']}")
            return
        
        stock_info = product_info['stock']
        current_price = product_info['price']
        
        # 前回の価格を取得
        last_price = product.get('current_price')
        
        # 現在の在庫状況を取得
        current_stock = product.get('current_stock')
        
        # 通知が必要かチェック
        notification_sent = self._check_and_send_notifications(
            product_name, url, stock_info, current_stock, current_price, last_price
        )
        
        # データベースを更新
        update_data = {
            'current_price': current_price,
            'current_stock': stock_info
        }
        
        if self.db.update_product(product_id, update_data):
            logging.info(f"商品情報を更新しました: ID {product_id}")
        else:
            logging.error(f"商品情報の更新に失敗しました: ID {product_id}")
        
        # 通知を送信した場合はメモを更新
        if notification_sent:
            current_time = datetime.now().strftime('%Y-%m-%d %H:%M')
            note = f"Slack通知送信済み ({current_time})"
            self.db.update_product(product_id, {'note': note})
    
    def _check_and_send_notifications(self, product_name, url, stock_info, current_stock, current_price, last_price):
        """通知が必要かチェックして送信"""
        notification_sent = False
        
        # 在庫切れの通知
        if self._is_out_of_stock(stock_info):
            if current_stock != 'Out of Stock':
                self.slack_notifier.notify_out_of_stock(product_name, url)
                notification_sent = True
                logging.info(f"在庫切れ通知を送信: {product_name}")
        
        # 在庫不足の通知
        elif self._is_low_stock(stock_info):
            if not self._is_low_stock(current_stock):
                self.slack_notifier.notify_low_stock(product_name, url, stock_info)
                notification_sent = True
                logging.info(f"在庫不足通知を送信: {product_name}")
        
        # 価格変更の通知（オプション）
        if current_price and last_price and current_price != last_price:
            price_change_threshold = 0.05  # 5%以上の変動で通知
            price_diff_percent = abs(current_price - last_price) / last_price
            
            if price_change_threshold <= price_change_threshold:
                self.slack_notifier.notify_price_change(product_name, url, last_price, current_price)
                logging.info(f"価格変更通知を送信: {product_name}")
        
        return notification_sent
    
    def _is_out_of_stock(self, stock_info):
        """在庫切れかどうかを判定"""
        if not stock_info:
            return False
        
        stock_lower = stock_info.lower()
        out_of_stock_indicators = [
            'out of stock', 'sold out', 'no longer available', 
            'unavailable', 'discontinued', '0 left', '0 remaining'
        ]
        
        return any(indicator in stock_lower for indicator in out_of_stock_indicators)
    
    def _is_low_stock(self, stock_info):
        """在庫不足かどうかを判定"""
        if not stock_info:
            return False
        
        stock_lower = stock_info.lower()
        
        # "Last 1" や "1 left" などのパターンをチェック
        if 'last 1' in stock_lower or '1 left' in stock_lower:
            return True
        
        # 数字で在庫数を抽出
        quantity_match = re.search(r'(\d+)\s*(?:left|remaining|available)', stock_lower)
        if quantity_match:
            quantity = int(quantity_match.group(1))
            return quantity <= NOTIFICATION_THRESHOLD
        
        return False
    
    def run_scheduled_monitoring(self, interval_minutes=30):
        """定期的な監視を実行"""
        logging.info(f"定期的な監視を開始します (間隔: {interval_minutes}分)")
        
        while True:
            try:
                self.run_monitoring()
                logging.info(f"{interval_minutes}分後に次の監視を実行します")
                time.sleep(interval_minutes * 60)
            except KeyboardInterrupt:
                logging.info("監視を停止します")
                break
            except Exception as e:
                logging.error(f"監視エラー: {str(e)}")
                time.sleep(60)  # エラー時は1分待機

if __name__ == "__main__":
    monitor = InventoryMonitor()
    
    # 単発実行
    monitor.run_monitoring()
    
    # 定期実行（コメントアウトを外して使用）
    # monitor.run_scheduled_monitoring(interval_minutes=30)




