#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AWS RDS PostgreSQL対応 在庫管理自動巡回システム
4時間置きに在庫データを自動巡回・更新
"""

import os
import sys
import time
import schedule
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any
import json
from dotenv import load_dotenv

# プロジェクトルートをパスに追加
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# 環境変数を読み込み
load_dotenv()

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('inventory_monitor_aws.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

try:
    from database_manager import DatabaseManager
    from simple_scraper import FastScraper
    logger.info("✅ 必要なモジュールのインポートに成功")
except ImportError as e:
    logger.error(f"❌ モジュールのインポートに失敗: {e}")
    sys.exit(1)

class InventoryMonitorAWS:
    """AWS RDS PostgreSQL対応 在庫管理自動巡回システム"""
    
    def __init__(self):
        """初期化"""
        self.db_manager = DatabaseManager()
        self.scraper = FastScraper()
        self.last_check_time = None
        
        # 監視対象サイトの設定
        self.monitor_sites = {
            'mercari': {
                'enabled': True,
                'search_terms': ['iPhone', 'iPad', 'MacBook', 'AirPods', 'Apple Watch'],
                'max_pages': 3
            },
            'rakuma': {
                'enabled': True,
                'search_terms': ['iPhone', 'iPad', 'MacBook', 'AirPods', 'Apple Watch'],
                'max_pages': 3
            },
            'yahoo_auction': {
                'enabled': True,
                'search_terms': ['iPhone', 'iPad', 'MacBook', 'AirPods', 'Apple Watch'],
                'max_pages': 2
            },
            'paypay': {
                'enabled': True,
                'search_terms': ['iPhone', 'iPad', 'MacBook', 'AirPods', 'Apple Watch'],
                'max_pages': 2
            }
        }
        
        logger.info("🚀 InventoryMonitorAWS 初期化完了")
    
    def test_database_connection(self) -> bool:
        """データベース接続をテスト"""
        try:
            if self.db_manager.test_connection():
                logger.info("✅ データベース接続テスト成功")
                return True
            else:
                logger.error("❌ データベース接続テスト失敗")
                return False
        except Exception as e:
            logger.error(f"❌ データベース接続エラー: {e}")
            return False
    
    def get_existing_inventory(self) -> Dict[str, Any]:
        """既存の在庫データを取得"""
        try:
            inventory_data = self.db_manager.get_inventory_data()
            logger.info(f"📊 既存在庫データ: {len(inventory_data)}件")
            return {item['product_name']: item for item in inventory_data}
        except Exception as e:
            logger.error(f"❌ 既存在庫データ取得エラー: {e}")
            return {}
    
    def scrape_site_inventory(self, site_name: str, search_terms: List[str], max_pages: int = 3) -> List[Dict[str, Any]]:
        """指定サイトから在庫データをスクレイピング"""
        logger.info(f"🔍 {site_name} の在庫データをスクレイピング開始...")
        
        all_products = []
        
        for term in search_terms:
            try:
                logger.info(f"  📝 検索キーワード: {term}")
                
                # サイト別のスクレイピング実行
                if site_name == 'mercari':
                    products = self.scraper.scrape_mercari(term, max_pages)
                elif site_name == 'rakuma':
                    products = self.scraper.scrape_rakuma(term, max_pages)
                elif site_name == 'yahoo_auction':
                    products = self.scraper.scrape_yahoo_auction(term, max_pages)
                elif site_name == 'paypay':
                    products = self.scraper.scrape_paypay(term, max_pages)
                else:
                    logger.warning(f"⚠️ 未対応のサイト: {site_name}")
                    continue
                
                # サイト名を追加
                for product in products:
                    product['source_site'] = site_name
                    product['search_term'] = term
                    product['scraped_at'] = datetime.now().isoformat()
                
                all_products.extend(products)
                logger.info(f"  ✅ {term}: {len(products)}件の商品を取得")
                
                # リクエスト間隔を空ける
                time.sleep(2)
                
            except Exception as e:
                logger.error(f"  ❌ {term} のスクレイピングエラー: {e}")
                continue
        
        logger.info(f"🎯 {site_name} 合計: {len(all_products)}件の商品を取得")
        return all_products
    
    def update_inventory_database(self, new_products: List[Dict[str, Any]]) -> int:
        """新しい在庫データをデータベースに更新"""
        if not new_products:
            logger.info("📭 更新する新しい商品データがありません")
            return 0
        
        updated_count = 0
        
        try:
            for product in new_products:
                # 商品データをデータベースに保存
                product_data = {
                    'product_name': product.get('title', 'Unknown Product'),
                    'price': product.get('price', 0),
                    'condition': product.get('condition', 'Unknown'),
                    'image_url': product.get('image_url', ''),
                    'product_url': product.get('url', ''),
                    'source_site': product.get('source_site', ''),
                    'search_term': product.get('search_term', ''),
                    'scraped_at': product.get('scraped_at', datetime.now().isoformat()),
                    'status': 'available'
                }
                
                # データベースに保存
                result = self.db_manager.add_inventory_item(product_data)
                if result:
                    updated_count += 1
                
        except Exception as e:
            logger.error(f"❌ 在庫データベース更新エラー: {e}")
        
        logger.info(f"💾 在庫データベース更新完了: {updated_count}件")
        return updated_count
    
    def run_inventory_check(self):
        """在庫巡回メイン処理"""
        start_time = datetime.now()
        logger.info("=" * 60)
        logger.info(f"🚀 在庫巡回開始: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("=" * 60)
        
        # データベース接続テスト
        if not self.test_database_connection():
            logger.error("❌ データベース接続失敗のため、在庫巡回を中止します")
            return
        
        # 既存在庫データを取得
        existing_inventory = self.get_existing_inventory()
        
        total_new_products = 0
        total_updated = 0
        
        # 各サイトの在庫データを巡回
        for site_name, site_config in self.monitor_sites.items():
            if not site_config['enabled']:
                logger.info(f"⏭️ {site_name} は無効化されています")
                continue
            
            try:
                # サイトから在庫データをスクレイピング
                new_products = self.scrape_site_inventory(
                    site_name,
                    site_config['search_terms'],
                    site_config['max_pages']
                )
                
                total_new_products += len(new_products)
                
                # データベースを更新
                updated_count = self.update_inventory_database(new_products)
                total_updated += updated_count
                
                logger.info(f"✅ {site_name} 巡回完了: {len(new_products)}件取得, {updated_count}件更新")
                
                # サイト間の間隔を空ける
                time.sleep(5)
                
            except Exception as e:
                logger.error(f"❌ {site_name} 巡回エラー: {e}")
                continue
        
        # 巡回結果を記録
        end_time = datetime.now()
        duration = end_time - start_time
        
        logger.info("=" * 60)
        logger.info(f"🏁 在庫巡回完了: {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info(f"⏱️ 実行時間: {duration}")
        logger.info(f"📊 総取得商品数: {total_new_products}件")
        logger.info(f"💾 総更新件数: {total_updated}件")
        logger.info("=" * 60)
        
        # 次回巡回時刻を記録
        self.last_check_time = end_time
    
    def start_monitoring(self):
        """監視システムを開始"""
        logger.info("🚀 AWS在庫管理自動巡回システムを開始します")
        
        # 初回実行
        logger.info("🔄 初回在庫巡回を実行します...")
        self.run_inventory_check()
        
        # 4時間置きのスケジュール設定
        schedule.every(4).hours.do(self.run_inventory_check)
        
        logger.info("⏰ 4時間置きの自動巡回スケジュールを設定しました")
        logger.info("📅 次回巡回予定:")
        
        # 次回実行時刻を表示
        next_run = schedule.next_run()
        if next_run:
            logger.info(f"  🕐 {next_run.strftime('%Y-%m-%d %H:%M:%S')}")
        
        # メインループ
        try:
            while True:
                schedule.run_pending()
                time.sleep(60)  # 1分間隔でチェック
                
        except KeyboardInterrupt:
            logger.info("⏹️ 監視システムを停止しました")
        except Exception as e:
            logger.error(f"❌ 監視システムエラー: {e}")

def main():
    """メイン関数"""
    print("🚀 AWS在庫管理自動巡回システム")
    print("=" * 50)
    
    try:
        monitor = InventoryMonitorAWS()
        monitor.start_monitoring()
    except Exception as e:
        logger.error(f"❌ システム起動エラー: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
