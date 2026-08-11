#!/usr/bin/env python3
"""
駿河屋の新しいSelenium版検索関数
"""

from typing import Dict, List, Any
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from urllib.parse import quote_plus
import re

def search_suruga_selenium_new(self, keyword: str, max_results: int = 10) -> List[Dict[str, Any]]:
    """駿河屋検索 - Seleniumを使用して動的コンテンツを取得"""
    try:
        print(f"駿河屋検索: {keyword}")
        
        driver = self._get_driver()
        
        # 駿河屋の検索URL
        search_url = f"https://www.suruga-ya.jp/search?category=&search_word={quote_plus(keyword)}"
        
        # ページを開く
        driver.get(search_url)
        
        # ページが読み込まれるまで待機
        wait = WebDriverWait(driver, 15)
        
        # 商品要素が読み込まれるまで待機（複数のセレクターを試す）
        items = []
        selectors = [
            'div[class*="item"]',
            'div[class*="product"]',
            'div[class*="goods"]',
            'a[href*="/product/detail/"]',
            'tr[class*="item"]',
            'td[class*="item"]',
            'div[class*="list"]',
            'div[class*="result"]'
        ]
        
        for selector in selectors:
            try:
                elements = wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, selector)))
                if elements:
                    items = elements
                    print(f"駿河屋 商品発見: {len(items)}件 (セレクター: {selector})")
                    break
            except:
                continue
        
        # セレクターで見つからない場合は、商品リンクを探す
        if not items:
            try:
                links = wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, 'a[href*="/product/detail/"]')))
                items = links
                print(f"駿河屋 商品発見（リンク検索）: {len(items)}件")
            except:
                pass
        
        # まだ見つからない場合は、価格を含む要素を探す
        if not items:
            try:
                price_elements = wait.until(EC.presence_of_all_elements_located((By.XPATH, "//*[contains(text(), '円')]")))
                items = price_elements
                print(f"駿河屋 商品発見（価格検索）: {len(items)}件")
            except:
                pass
        
        if not items:
            print("駿河屋 商品が見つかりませんでした")
            return []
        
        results = []
        
        # 各商品アイテムから情報を取得
        for item in items[:max_results]:
            try:
                # 商品名を取得
                title = '商品名なし'
                title_selectors = ['h3', 'h2', 'h1', '[class*="title"]', '[class*="name"]', 'a']
                for title_sel in title_selectors:
                    try:
                        title_elem = item.find_element(By.CSS_SELECTOR, title_sel)
                        if title_elem and title_elem.text.strip():
                            title = title_elem.text.strip()
                            break
                    except:
                        continue
                
                if title == '商品名なし':
                    continue
                
                # 価格を取得
                price = '0'
                price_selectors = [
                    '[class*="price"]', '[class*="Price"]', '[class*="cost"]', '[class*="Cost"]'
                ]
                for price_sel in price_selectors:
                    try:
                        price_elem = item.find_element(By.CSS_SELECTOR, price_sel)
                        if price_elem:
                            price_text = price_elem.text.strip()
                            price_match = re.search(r'([0-9,]+)', price_text.replace(',', ''))
                            if price_match:
                                price = price_match.group(1)
                                break
                    except:
                        continue
                
                # 商品URLを取得
                product_url = ''
                try:
                    if item.tag_name == 'a':
                        href = item.get_attribute('href')
                    else:
                        link_elem = item.find_element(By.TAG_NAME, 'a')
                        href = link_elem.get_attribute('href')
                    
                    if href:
                        product_url = href
                except:
                    pass
                
                # 商品コードを取得
                product_code = ''
                if product_url:
                    code_match = re.search(r'/product/detail/([^/?]+)', product_url)
                    if code_match:
                        product_code = f"SURUGA_{code_match.group(1)}"
                
                # 画像を取得
                image_url = ''
                try:
                    img_elem = item.find_element(By.TAG_NAME, 'img')
                    src = img_elem.get_attribute('src')
                    if src and not src.startswith('data:'):
                        if src.startswith('//'):
                            image_url = f"https:{src}"
                        elif src.startswith('/'):
                            image_url = f"https://www.suruga-ya.jp{src}"
                        else:
                            image_url = src
                except:
                    pass
                
                # 在庫状況
                stock = 'In Stock'
                
                result = {
                    'site': 'suruga',
                    'name': title,
                    'title': title,
                    'price': price,
                    'url': product_url,
                    'image_url': image_url,
                    'code': product_code,
                    'stock': stock
                }
                
                results.append(result)
                print(f"駿河屋 商品追加: {title} - {price}円")
                
            except Exception as e:
                print(f"駿河屋 商品処理エラー: {e}")
                continue
        
        print(f"駿河屋 最終結果数: {len(results)}")
        return results
        
    except Exception as e:
        print(f"駿河屋 エラー: {e}")
        return []
