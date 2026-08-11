#!/usr/bin/env python3
"""
メルカリのJSONデータから商品情報を抽出
"""

import requests
from bs4 import BeautifulSoup
import re
import json
from urllib.parse import quote_plus

def extract_mercari_from_json():
    """メルカリのJSONデータから商品情報を抽出"""
    keyword = "ポケモン"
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
    
    response = requests.get(search_url, headers=headers, timeout=15)
    soup = BeautifulSoup(response.content, 'html.parser')
    
    # スクリプトタグからJSONデータを抽出
    script_tags = soup.find_all('script')
    json_data = None
    
    for script in script_tags:
        script_text = script.get_text()
        if len(script_text) > 100000:  # 大きなスクリプトタグを探す
            try:
                # JSONデータを抽出
                json_match = re.search(r'\{.*\}', script_text, re.DOTALL)
                if json_match:
                    json_data = json.loads(json_match.group())
                    print(f"JSONデータ抽出成功: {len(json_data)} キー")
                    break
            except:
                continue
    
    if not json_data:
        print("JSONデータが見つかりませんでした")
        return []
    
    # 商品情報を抽出
    results = []
    
    def find_items_recursive(data, path=""):
        """再帰的に商品情報を探す"""
        if isinstance(data, dict):
            for key, value in data.items():
                current_path = f"{path}.{key}" if path else key
                
                # 商品関連のキーを探す
                if any(word in key.lower() for word in ['item', 'product', 'search', 'result', 'data', 'list']):
                    if isinstance(value, list) and len(value) > 0:
                        # リストの場合、各要素をチェック
                        for i, item in enumerate(value):
                            if isinstance(item, dict):
                                # 商品情報の可能性がある辞書をチェック
                                if any(field in item for field in ['name', 'title', 'price', 'url', 'image', 'id']):
                                    print(f"商品候補発見: {current_path}[{i}]")
                                    print(f"  キー: {list(item.keys())}")
                                    
                                    # 商品情報を抽出
                                    name = item.get('name') or item.get('title') or item.get('itemName') or ''
                                    price = item.get('price') or item.get('itemPrice') or item.get('amount') or '0'
                                    url = item.get('url') or item.get('itemUrl') or item.get('link') or ''
                                    image = item.get('image') or item.get('imageUrl') or item.get('photo') or ''
                                    
                                    if name and len(name) > 3:
                                        results.append({
                                            'name': name,
                                            'price': str(price),
                                            'url': url,
                                            'image': image,
                                            'site': 'mercari',
                                            'code': f"MERCARI_{len(results)+1}"
                                        })
                                        print(f"  商品追加: {name[:50]}... - {price}円")
                    
                    elif isinstance(value, dict):
                        # 辞書の場合、再帰的に探索
                        find_items_recursive(value, current_path)
                
                else:
                    # その他のキーも再帰的に探索
                    find_items_recursive(value, current_path)
        
        elif isinstance(data, list):
            for i, item in enumerate(data):
                find_items_recursive(item, f"{path}[{i}]")
    
    # JSONデータから商品情報を抽出
    find_items_recursive(json_data)
    
    print(f"メルカリ JSON抽出完了: {len(results)}件")
    return results

if __name__ == "__main__":
    results = extract_mercari_from_json()
    print(f"\n📊 抽出結果: {len(results)}件")
    for i, result in enumerate(results):
        print(f"  {i+1}. {result['name']} - {result['price']}円")
