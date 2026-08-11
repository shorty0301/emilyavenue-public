#!/usr/bin/env python3
"""
メルカリのJSONデータを詳しく調べる
"""

import requests
from bs4 import BeautifulSoup
import re
import json
from urllib.parse import quote_plus

def debug_mercari_json():
    """メルカリのJSONデータを詳しく調べる"""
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
    print(f"ステータス: {response.status_code}")
    print(f"HTML長: {len(response.text)}")
    
    soup = BeautifulSoup(response.content, 'html.parser')
    
    # スクリプトタグを調べる
    script_tags = soup.find_all('script')
    print(f"スクリプトタグ数: {len(script_tags)}")
    
    for i, script in enumerate(script_tags):
        script_text = script.get_text()
        if 'items' in script_text.lower() or 'products' in script_text.lower() or 'mercari' in script_text.lower():
            print(f"\n=== スクリプト {i+1} ===")
            print(f"長さ: {len(script_text)}")
            print(f"内容（最初の500文字）: {script_text[:500]}...")
            
            # JSONデータを探す
            try:
                # より具体的なJSONパターンを探す
                json_patterns = [
                    r'window\.__NEXT_DATA__\s*=\s*(\{.*?\});',
                    r'window\.__INITIAL_STATE__\s*=\s*(\{.*?\});',
                    r'window\.__APOLLO_STATE__\s*=\s*(\{.*?\});',
                    r'window\.__DATA__\s*=\s*(\{.*?\});',
                    r'window\.__INITIAL_DATA__\s*=\s*(\{.*?\});',
                    r'window\.__MERCARI_DATA__\s*=\s*(\{.*?\});',
                    r'__NEXT_DATA__\s*=\s*(\{.*?\})',
                    r'__INITIAL_STATE__\s*=\s*(\{.*?\})',
                    r'__APOLLO_STATE__\s*=\s*(\{.*?\})',
                    r'__DATA__\s*=\s*(\{.*?\})',
                    r'__INITIAL_DATA__\s*=\s*(\{.*?\})',
                    r'__MERCARI_DATA__\s*=\s*(\{.*?\})'
                ]
                
                for pattern in json_patterns:
                    matches = re.findall(pattern, script_text, re.DOTALL)
                    if matches:
                        print(f"JSONパターン '{pattern}' で {len(matches)} 個のマッチ発見")
                        for j, match in enumerate(matches[:2]):  # 最初の2つだけ
                            try:
                                json_data = json.loads(match)
                                print(f"  JSON {j+1}: {len(json_data)} キー")
                                print(f"  キー: {list(json_data.keys())}")
                                
                                # 商品関連のキーを探す
                                for key in json_data.keys():
                                    if any(word in key.lower() for word in ['item', 'product', 'search', 'result', 'data']):
                                        print(f"    商品関連キー '{key}': {type(json_data[key])}")
                                        if isinstance(json_data[key], (list, dict)):
                                            print(f"      内容: {str(json_data[key])[:200]}...")
                                
                            except json.JSONDecodeError as e:
                                print(f"  JSON {j+1} 解析エラー: {e}")
                                print(f"  内容（最初の200文字）: {match[:200]}...")
                
            except Exception as e:
                print(f"スクリプト {i+1} 処理エラー: {e}")
    
    # 商品関連のテキストを探す
    print("\n=== 商品関連テキストの検索 ===")
    keywords = ['item', 'product', '商品', 'ポケモン', 'price', '価格', 'mercari']
    for keyword in keywords:
        count = response.text.lower().count(keyword.lower())
        print(f"'{keyword}' の出現回数: {count}")

if __name__ == "__main__":
    debug_mercari_json()
