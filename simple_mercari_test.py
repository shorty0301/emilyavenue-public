#!/usr/bin/env python3
"""
シンプルなメルカリテストスクリプト
"""

import requests
from bs4 import BeautifulSoup
from urllib.parse import quote_plus

def simple_mercari_test():
    """シンプルなメルカリテスト"""
    keyword = "iPhone"
    search_url = f"https://www.mercari.com/jp/search/?keyword={quote_plus(keyword)}"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    try:
        print(f"🔍 メルカリ検索URL: {search_url}")
        response = requests.get(search_url, headers=headers, timeout=10)
        print(f"ステータスコード: {response.status_code}")
        
        if response.status_code == 200:
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # 基本的な要素を探す
            print("基本的な要素を探しています...")
            
            # タイトル要素
            titles = soup.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6'])
            print(f"見つかったタイトル要素: {len(titles)}件")
            
            # 価格要素
            prices = soup.find_all(['span', 'div'], string=lambda text: text and ('¥' in text or '円' in text))
            print(f"見つかった価格要素: {len(prices)}件")
            
            # リンク要素
            links = soup.find_all('a', href=True)
            print(f"見つかったリンク要素: {len(links)}件")
            
            # 画像要素
            images = soup.find_all('img', src=True)
            print(f"見つかった画像要素: {len(images)}件")
            
            # 最初の数件を表示
            if titles:
                print("\n最初の3件のタイトル:")
                for i, title in enumerate(titles[:3]):
                    print(f"  {i+1}: {title.get_text(strip=True)}")
            
            if prices:
                print("\n最初の3件の価格:")
                for i, price in enumerate(prices[:3]):
                    print(f"  {i+1}: {price.get_text(strip=True)}")
            
        else:
            print(f"エラー: ステータスコード {response.status_code}")
            
    except Exception as e:
        print(f"エラー: {e}")

if __name__ == "__main__":
    simple_mercari_test()
