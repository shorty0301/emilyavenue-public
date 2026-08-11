#!/usr/bin/env python3
"""
メルカリのJSONデータの構造を詳しく調べる
"""

import requests
from bs4 import BeautifulSoup
import re
import json
from urllib.parse import quote_plus

def analyze_mercari_json_structure():
    """メルカリのJSONデータの構造を詳しく調べる"""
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
        return
    
    # JSONデータの構造を詳しく調べる
    def analyze_structure(data, path="", depth=0, max_depth=3):
        """JSONデータの構造を再帰的に分析"""
        if depth > max_depth:
            return
        
        indent = "  " * depth
        
        if isinstance(data, dict):
            for key, value in data.items():
                current_path = f"{path}.{key}" if path else key
                
                if isinstance(value, dict):
                    print(f"{indent}{key}: dict ({len(value)} keys)")
                    if depth < max_depth:
                        analyze_structure(value, current_path, depth + 1, max_depth)
                elif isinstance(value, list):
                    print(f"{indent}{key}: list ({len(value)} items)")
                    if depth < max_depth and len(value) > 0:
                        print(f"{indent}  最初の要素: {type(value[0])}")
                        if isinstance(value[0], dict):
                            print(f"{indent}  キー: {list(value[0].keys())}")
                else:
                    value_str = str(value)[:100] + "..." if len(str(value)) > 100 else str(value)
                    print(f"{indent}{key}: {type(value).__name__} = {value_str}")
        
        elif isinstance(data, list):
            print(f"{indent}list ({len(data)} items)")
            if len(data) > 0:
                print(f"{indent}  最初の要素: {type(data[0])}")
                if isinstance(data[0], dict):
                    print(f"{indent}  キー: {list(data[0].keys())}")
    
    print("=== JSONデータの構造 ===")
    analyze_structure(json_data)
    
    # 商品関連のキーを探す
    print("\n=== 商品関連キーの検索 ===")
    def find_product_keys(data, path=""):
        """商品関連のキーを探す"""
        if isinstance(data, dict):
            for key, value in data.items():
                current_path = f"{path}.{key}" if path else key
                
                # 商品関連のキーワードを含むキーを探す
                if any(word in key.lower() for word in ['item', 'product', 'search', 'result', 'data', 'list', 'card', 'cell']):
                    print(f"商品関連キー発見: {current_path}")
                    print(f"  タイプ: {type(value)}")
                    if isinstance(value, list):
                        print(f"  リスト長: {len(value)}")
                        if len(value) > 0 and isinstance(value[0], dict):
                            print(f"  最初の要素のキー: {list(value[0].keys())}")
                    elif isinstance(value, dict):
                        print(f"  辞書のキー: {list(value.keys())}")
                
                # 再帰的に探索
                if isinstance(value, (dict, list)):
                    find_product_keys(value, current_path)
        
        elif isinstance(data, list):
            for i, item in enumerate(data[:3]):  # 最初の3つだけ
                find_product_keys(item, f"{path}[{i}]")
    
    find_product_keys(json_data)

if __name__ == "__main__":
    analyze_mercari_json_structure()
