#!/usr/bin/env python3
"""
メルカリ検索用のSelenium実装
"""

import time
import re
from typing import Dict, List, Any
from urllib.parse import quote_plus
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

def search_mercari_selenium(keyword: str, max_results: int = 10) -> List[Dict[str, Any]]:
    """メルカリ検索 - Seleniumを使用した動的コンテンツの取得"""
    driver = None
    try:
        print(f"メルカリ Selenium検索開始: {keyword}")
        
        # Chromeオプションを設定
        chrome_options = Options()
        chrome_options.add_argument('--headless')  # ヘッドレスモード
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        
        # WebDriverを初期化
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=chrome_options)
        
        # メルカリの検索URL
        search_url = f"https://jp.mercari.com/search?keyword={quote_plus(keyword)}"
        print(f"メルカリ 検索URL: {search_url}")
        
        # ページを開く
        driver.get(search_url)
        
        # ページの読み込みを待つ
        wait = WebDriverWait(driver, 10)
        
        # 商品要素が読み込まれるまで待つ
        try:
            wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, '[data-testid="item-cell"]')))
            print("メルカリ 商品要素が読み込まれました")
        except:
            print("メルカリ 商品要素の読み込みタイムアウト")
            # 代替セレクターを試す
            try:
                wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, 'a[href*="/item/"]')))
                print("メルカリ 商品リンクが読み込まれました")
            except:
                print("メルカリ 商品リンクの読み込みもタイムアウト")
        
        # 追加の待機時間
        time.sleep(3)
        
        # 商品要素を取得
        items = []
        
        # 複数のセレクターを試す
        selectors = [
            '[data-testid="item-cell"]',
            'a[href*="/item/"]',
            '[class*="item"]',
            '[class*="product"]',
            '[class*="card"]'
        ]
        
        for selector in selectors:
            try:
                elements = driver.find_elements(By.CSS_SELECTOR, selector)
                if elements:
                    print(f"メルカリ セレクター '{selector}' で {len(elements)} 個の要素を発見")
                    items = elements
                    break
            except Exception as e:
                print(f"メルカリ セレクター '{selector}' エラー: {e}")
                continue
        
        if not items:
            print("メルカリ 商品要素が見つかりませんでした")
            return []
        
        # 商品情報を抽出
        results = []
        for i, item in enumerate(items[:max_results]):
            try:
                # 商品名を取得
                name = ""
                name_selectors = [
                    '[data-testid="item-name"]',
                    'h3',
                    'h2',
                    '.item-name',
                    '.product-name',
                    'a[href*="/item/"]'
                ]
                
                for name_selector in name_selectors:
                    try:
                        name_elem = item.find_element(By.CSS_SELECTOR, name_selector)
                        name = name_elem.text.strip()
                        if name:
                            break
                    except:
                        continue
                
                if not name:
                    # リンクテキストから取得
                    try:
                        link_elem = item.find_element(By.CSS_SELECTOR, 'a[href*="/item/"]')
                        name = link_elem.text.strip()
                    except:
                        name = f"商品 {i+1}"
                
                # 価格を取得
                price = "0"
                price_selectors = [
                    '[data-testid="item-price"]',
                    '.price',
                    '.item-price',
                    '.product-price',
                    '[class*="price"]'
                ]
                
                for price_selector in price_selectors:
                    try:
                        price_elem = item.find_element(By.CSS_SELECTOR, price_selector)
                        price_text = price_elem.text.strip()
                        # 価格の数値を抽出
                        price_match = re.search(r'[\d,]+', price_text.replace(',', ''))
                        if price_match:
                            price = price_match.group()
                            break
                    except:
                        continue
                
                # 商品URLを取得
                url = ""
                try:
                    link_elem = item.find_element(By.CSS_SELECTOR, 'a[href*="/item/"]')
                    url = link_elem.get_attribute('href')
                except:
                    pass
                
                # 画像URLを取得
                image_url = ""
                try:
                    img_elem = item.find_element(By.CSS_SELECTOR, 'img')
                    image_url = img_elem.get_attribute('src')
                    if not image_url:
                        image_url = img_elem.get_attribute('data-src')
                except:
                    pass
                
                # 結果を追加
                if name and name != f"商品 {i+1}":
                    results.append({
                        'name': name,
                        'price': price,
                        'url': url,
                        'image': image_url,
                        'site': 'mercari',
                        'code': f"MERCARI_{i+1}"
                    })
                    print(f"メルカリ 商品追加: {name} - {price}円")
                
            except Exception as e:
                print(f"メルカリ 商品{i+1}処理エラー: {e}")
                continue
        
        print(f"メルカリ 検索完了: {len(results)}件")
        return results
        
    except Exception as e:
        print(f"メルカリ Selenium検索エラー: {e}")
        return []
    
    finally:
        if driver:
            driver.quit()

if __name__ == "__main__":
    # テスト実行
    results = search_mercari_selenium("ポケモン", 5)
    print(f"\n📊 テスト結果: {len(results)}件")
    for i, result in enumerate(results):
        print(f"  {i+1}. {result['name']} - {result['price']}円")
