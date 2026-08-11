#!/usr/bin/env python3
"""
メルカリ検索の元のアプローチ（以前動作していた方法）
"""

import requests
from bs4 import BeautifulSoup
import re
import json
from urllib.parse import quote_plus
from typing import Dict, List, Any

def search_mercari_original(keyword: str, max_results: int = 10) -> List[Dict[str, Any]]:
    """メルカリ検索 - 元のアプローチ"""
    try:
        print(f"メルカリ 元のアプローチ検索開始: {keyword}")
        
        # メルカリの検索URL（複数のパターンを試す）
        search_urls = [
            f"https://jp.mercari.com/search?keyword={quote_plus(keyword)}",
            f"https://www.mercari.com/jp/search?keyword={quote_plus(keyword)}",
            f"https://jp.mercari.com/search?keyword={quote_plus(keyword)}&sort=created_time&order=desc"
        ]
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'ja-JP,ja;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Sec-Fetch-User': '?1',
            'Cache-Control': 'no-cache',
            'Referer': 'https://jp.mercari.com/'
        }
        
        session = requests.Session()
        session.headers.update(headers)
        
        # 複数のURLを試す
        response = None
        for url in search_urls:
            try:
                print(f"メルカリ 試行URL: {url}")
                response = session.get(url, timeout=15)
                print(f"メルカリ レスポンスステータス: {response.status_code}")
                
                if response.status_code == 200:
                    break
                else:
                    print(f"メルカリ URL失敗: {url} - {response.status_code}")
            except Exception as e:
                print(f"メルカリ URL例外: {url} - {e}")
                continue
        
        if not response or response.status_code != 200:
            print(f"メルカリ 全URL失敗")
            return []
        
        soup = BeautifulSoup(response.content, 'html.parser')
        results = []
        
        print(f"メルカリ HTML長: {len(response.text)}")
        
        # 1. 商品リンクを直接探す（元のアプローチ）
        item_links = []
        link_patterns = [
            r'/items/[a-zA-Z0-9]+',
            r'/item/[a-zA-Z0-9]+',
            r'/products/[a-zA-Z0-9]+',
            r'/product/[a-zA-Z0-9]+'
        ]
        
        for pattern in link_patterns:
            links = soup.find_all('a', href=re.compile(pattern))
            if links:
                item_links.extend(links)
                print(f"メルカリ パターン '{pattern}' で {len(links)} 件のリンク発見")
        
        if item_links:
            print(f"メルカリ 商品リンク発見: {len(item_links)}件")
            
            # 各商品リンクから情報を抽出
            for i, link in enumerate(item_links[:max_results]):
                try:
                    href = link.get('href', '')
                    if not href:
                        continue
                    
                    # 相対URLを絶対URLに変換
                    if href.startswith('/'):
                        product_url = f"https://jp.mercari.com{href}"
                    else:
                        product_url = href
                    
                    # 商品名を取得
                    title = link.get_text(strip=True)
                    if not title:
                        # 親要素から商品名を取得
                        parent = link.parent
                        if parent:
                            title_elem = parent.find('h3') or parent.find('h2') or parent.find('span')
                            if title_elem:
                                title = title_elem.get_text(strip=True)
                    
                    # 価格を取得
                    price = "0"
                    parent = link.parent
                    if parent:
                        price_elem = parent.find(class_=re.compile(r'price', re.I))
                        if price_elem:
                            price_text = price_elem.get_text(strip=True)
                            price_match = re.search(r'[\d,]+', price_text.replace(',', ''))
                            if price_match:
                                price = price_match.group()
                    
                    # 画像URLを取得
                    image_url = ""
                    img_elem = link.find('img') or (parent and parent.find('img'))
                    if img_elem:
                        image_url = img_elem.get('src') or img_elem.get('data-src', '')
                        if image_url and not image_url.startswith('http'):
                            image_url = 'https:' + image_url
                    
                    if title and len(title) > 3:
                        results.append({
                            'name': title,
                            'price': price,
                            'url': product_url,
                            'image': image_url,
                            'site': 'mercari',
                            'code': f"MERCARI_{i+1}"
                        })
                        print(f"メルカリ 商品追加: {title[:50]}... - {price}円")
                
                except Exception as e:
                    print(f"メルカリ 商品{i+1}処理エラー: {e}")
                    continue
        
        # 2. 商品セレクターを試す（元のアプローチ）
        if not results:
            print("メルカリ セレクターベースの検索を試行")
            item_selectors = [
                'div[data-testid="item-cell"]',
                'div[class*="ItemCell"]',
                'div[class*="item-cell"]',
                'div[class*="ItemCard"]',
                'div[class*="item-card"]',
                'div[class*="Card"]',
                'div[class*="card"]',
                'article[class*="item"]',
                'li[class*="item"]',
                'div[class*="SearchResultItem"]',
                'div[class*="search-result-item"]',
                'div[class*="Product"]',
                'div[class*="product"]',
                'div[class*="Item"]',
                'div[class*="item"]'
            ]
            
            for selector in item_selectors:
                try:
                    items = soup.select(selector)
                    if items:
                        print(f"メルカリ セレクター '{selector}' で {len(items)} 個の要素を発見")
                        
                        for i, item in enumerate(items[:max_results]):
                            try:
                                # 商品名を取得
                                name = ""
                                name_elem = item.find('h3') or item.find('h2') or item.find('a')
                                if name_elem:
                                    name = name_elem.get_text(strip=True)
                                
                                # 価格を取得
                                price = "0"
                                price_elem = item.find(class_=re.compile(r'price', re.I))
                                if price_elem:
                                    price_text = price_elem.get_text(strip=True)
                                    price_match = re.search(r'[\d,]+', price_text.replace(',', ''))
                                    if price_match:
                                        price = price_match.group()
                                
                                # 商品URLを取得
                                url = ""
                                link_elem = item.find('a', href=True)
                                if link_elem:
                                    url = link_elem.get('href')
                                    if not url.startswith('http'):
                                        url = 'https://jp.mercari.com' + url
                                
                                # 画像URLを取得
                                image_url = ""
                                img_elem = item.find('img')
                                if img_elem:
                                    image_url = img_elem.get('src') or img_elem.get('data-src', '')
                                    if image_url and not image_url.startswith('http'):
                                        image_url = 'https:' + image_url
                                
                                if name and len(name) > 3:
                                    results.append({
                                        'name': name,
                                        'price': price,
                                        'url': url,
                                        'image': image_url,
                                        'site': 'mercari',
                                        'code': f"MERCARI_{i+1}"
                                    })
                                    print(f"メルカリ 商品追加: {name[:50]}... - {price}円")
                            
                            except Exception as e:
                                print(f"メルカリ 商品{i+1}処理エラー: {e}")
                                continue
                        
                        if results:
                            break
                
                except Exception as e:
                    print(f"メルカリ セレクター '{selector}' エラー: {e}")
                    continue
        
        # 3. JSONデータを探す（元のアプローチ）
        if not results:
            print("メルカリ JSONデータを検索")
            script_tags = soup.find_all('script')
            for script in script_tags:
                script_text = script.get_text()
                if 'items' in script_text.lower() or 'products' in script_text.lower():
                    try:
                        # JSONデータを抽出
                        json_match = re.search(r'\{.*\}', script_text)
                        if json_match:
                            json_data = json.loads(json_match.group())
                            print(f"メルカリ JSONデータ発見: {len(json_data)} キー")
                            # JSONデータから商品情報を抽出する処理をここに追加
                    except:
                        continue
        
        print(f"メルカリ 検索完了: {len(results)}件")
        return results
        
    except Exception as e:
        print(f"メルカリ 検索エラー: {e}")
        import traceback
        traceback.print_exc()
        return []

if __name__ == "__main__":
    # テスト実行
    results = search_mercari_original("ポケモン", 5)
    print(f"\n📊 テスト結果: {len(results)}件")
    for i, result in enumerate(results):
        print(f"  {i+1}. {result['name']} - {result['price']}円")
