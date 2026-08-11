#!/usr/bin/env python3
# -*- coding: utf-8 -*-

print("=== シンプルテスト ===")

try:
    from bulk_search_scraper import BulkSearchScraper
    print("✅ BulkSearchScraperのインポート成功")
    
    scraper = BulkSearchScraper()
    print("✅ BulkSearchScraperのインスタンス作成成功")
    
    # 最小限のテスト
    results = scraper.search_paypay("テスト", max_results=1)
    print(f"✅ PayPay検索実行成功: {len(results)}件")
    
except Exception as e:
    print(f"❌ エラー: {e}")
    import traceback
    traceback.print_exc()