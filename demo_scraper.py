#!/usr/bin/env python3
"""
eBayスクレイピングデモ - 実際のURLでテスト
"""

import os
import sys

# テスト用の環境変数を設定
os.environ['EBAY_USER_AGENT'] = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'

def demo_ebay_scraping():
    """eBayスクレイピングのデモ"""
    print("eBayスクレイピングデモ")
    print("=" * 40)
    
    try:
        from ebay_scraper import EbayScraper
        
        scraper = EbayScraper()
        print("✓ EbayScraper インスタンス作成成功")
        
        # 実際のeBay URLを入力
        print("\n実際のeBay商品URLを入力してください:")
        print("例: https://www.ebay.com/itm/123456789")
        print("または Enter を押してサンプルURLを使用")
        
        url = input("URL: ").strip()
        
        if not url:
            # サンプルURL（実際のeBay商品に置き換えてください）
            url = "https://www.ebay.com/itm/example"
            print(f"サンプルURLを使用: {url}")
            print("⚠ 実際の商品情報を取得するには、有効なeBay URLを入力してください")
        
        print(f"\n商品情報を取得中: {url}")
        print("..." * 20)
        
        # 商品情報を取得
        product_info = scraper.get_product_info(url)
        
        print("\n=== 取得結果 ===")
        print(f"在庫状況: {product_info['stock']}")
        print(f"価格: {product_info['price']}")
        
        if product_info['error']:
            print(f"エラー: {product_info['error']}")
            print("\n考えられる原因:")
            print("- URLが無効または存在しない")
            print("- eBayのページ構造が変更された")
            print("- ネットワーク接続の問題")
            print("- アクセス制限")
        else:
            print("✓ 商品情報の取得に成功しました！")
        
        return True
        
    except KeyboardInterrupt:
        print("\n\nデモを中断しました")
        return False
    except Exception as e:
        print(f"✗ デモ実行エラー: {e}")
        return False

def demo_html_parsing():
    """HTML解析のデモ"""
    print("\n" + "=" * 40)
    print("HTML解析デモ")
    print("=" * 40)
    
    try:
        from ebay_scraper import EbayScraper
        
        scraper = EbayScraper()
        
        # サンプルHTML
        sample_htmls = [
            {
                "name": "在庫あり商品",
                "html": """
                <html>
                <body>
                    <div class="x-price-current">
                        <span>$29.99</span>
                    </div>
                    <div class="stock-info">
                        In stock - 15 available
                    </div>
                </body>
                </html>
                """
            },
            {
                "name": "在庫不足商品",
                "html": """
                <html>
                <body>
                    <div class="x-price-current">
                        <span>$45.50</span>
                    </div>
                    <div class="stock-info">
                        Only 1 left in stock
                    </div>
                </body>
                </html>
                """
            },
            {
                "name": "在庫切れ商品",
                "html": """
                <html>
                <body>
                    <div class="x-price-current">
                        <span>$19.99</span>
                    </div>
                    <div class="stock-info">
                        Out of stock
                    </div>
                </body>
                </html>
                """
            }
        ]
        
        for sample in sample_htmls:
            print(f"\n--- {sample['name']} ---")
            result = scraper._parse_with_requests(sample['html'])
            print(f"価格: {result['price']}")
            print(f"在庫: {result['stock']}")
        
        return True
        
    except Exception as e:
        print(f"✗ HTML解析デモエラー: {e}")
        return False

def main():
    """メインデモ実行"""
    print("eBayスクレイピングデモ")
    print("実際のeBay商品URLでテストできます")
    
    try:
        # HTML解析デモ
        demo_html_parsing()
        
        # 実際のURLでのデモ
        demo_ebay_scraping()
        
        print("\n" + "=" * 40)
        print("デモ完了")
        print("=" * 40)
        
    except KeyboardInterrupt:
        print("\n\nデモを中断しました")
    except Exception as e:
        print(f"デモ実行エラー: {e}")

if __name__ == "__main__":
    main()




