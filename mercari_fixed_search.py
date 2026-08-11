#!/usr/bin/env python3
"""
メルカリ検索の修正版
"""

import requests
from bs4 import BeautifulSoup
import re
from urllib.parse import quote_plus
from typing import Dict, List, Any

def search_mercari_fixed(keyword: str, max_results: int = 10) -> List[Dict[str, Any]]:
    """メルカリ検索 - 修正版"""
    try:
        print(f"メルカリ 検索キーワード: {keyword}")
        
        # メルカリの検索URL
        search_url = f"https://jp.mercari.com/search?keyword={quote_plus(keyword)}"
        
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
        
        # メルカリの検索ページを取得
        print(f"メルカリ 検索URL: {search_url}")
        response = requests.get(search_url, headers=headers, timeout=15)
        print(f"メルカリ レスポンスステータス: {response.status_code}")
        
        if response.status_code != 200:
            print(f"メルカリ 検索失敗: {response.status_code}")
            return []
        
        soup = BeautifulSoup(response.content, 'html.parser')
        results = []
        
        print(f"メルカリ HTML長: {len(response.text)}")
        
        # 1. data-testid="item-cell"を使用して商品を取得
        item_cells = soup.find_all(attrs={'data-testid': 'item-cell'})
        print(f"メルカリ data-testid='item-cell' で {len(item_cells)} 個の商品発見")
        
        if item_cells:
            for i, item in enumerate(item_cells[:max_results]):
                try:
                    # 商品名を取得
                    name = ""
                    name_elem = item.find(attrs={'data-testid': 'item-name'})
                    if name_elem:
                        name = name_elem.get_text(strip=True)
                    else:
                        # 代替方法で商品名を取得
                        name_elem = item.find('h3') or item.find('h2') or item.find('a')
                        if name_elem:
                            name = name_elem.get_text(strip=True)
                    
                    # 価格を取得
                    price = "0"
                    price_elem = item.find(attrs={'data-testid': 'item-price'})
                    if price_elem:
                        price_text = price_elem.get_text(strip=True)
                        price_match = re.search(r'[\d,]+', price_text.replace(',', ''))
                        if price_match:
                            price = price_match.group()
                    else:
                        # 代替方法で価格を取得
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
                    
                    if name:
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
        
        # 2. 商品リンクを直接探す（フォールバック）
        if not results:
            print("メルカリ フォールバック: 商品リンクを直接検索")
            item_links = soup.find_all('a', href=re.compile(r'/items/[a-zA-Z0-9]+'))
            print(f"メルカリ 商品リンク発見: {len(item_links)}件")
            
            for i, link in enumerate(item_links[:max_results]):
                try:
                    # 商品名を取得
                    name = link.get_text(strip=True)
                    if not name:
                        # 親要素から商品名を取得
                        parent = link.parent
                        if parent:
                            name_elem = parent.find('h3') or parent.find('h2') or parent.find('span')
                            if name_elem:
                                name = name_elem.get_text(strip=True)
                    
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
                    
                    # 商品URLを取得
                    url = link.get('href')
                    if not url.startswith('http'):
                        url = 'https://jp.mercari.com' + url
                    
                    # 画像URLを取得
                    image_url = ""
                    img_elem = link.find('img') or (parent and parent.find('img'))
                    if img_elem:
                        image_url = img_elem.get('src') or img_elem.get('data-src', '')
                        if image_url and not image_url.startswith('http'):
                            image_url = 'https:' + image_url
                    
                    if name:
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
        print(f"メルカリ 検索エラー: {e}")
        import traceback
        traceback.print_exc()
        return []

if __name__ == "__main__":
    # テスト実行
    results = search_mercari_fixed("ポケモン", 5)
    print(f"\n📊 テスト結果: {len(results)}件")
    for i, result in enumerate(results):
        print(f"  {i+1}. {result['name']} - {result['price']}円")
