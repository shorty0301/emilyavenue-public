#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import requests
from bs4 import BeautifulSoup

def simple_akiba_test():
    """アキバ☆ソフマップの簡単なテスト"""
    print("🔍 アキバ☆ソフマップ簡単テスト")
    
    url = "https://a.sofmap.com/product_list.aspx?gid=002140"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'ja-JP,ja;q=0.9,en;q=0.8',
        'Referer': 'https://a.sofmap.com/',
    }
    
    try:
        print(f"📍 URL: {url}")
        response = requests.get(url, headers=headers, timeout=10)
        print(f"📊 ステータス: {response.status_code}")
        
        if response.status_code == 200:
            response.encoding = 'utf-8'
            soup = BeautifulSoup(response.content, 'html.parser')
            
            print(f"📄 タイトル: {soup.title.string if soup.title else 'なし'}")
            
            # 基本的な商品リストを探す
            items = soup.select('ul.product_list li')
            print(f"📦 ul.product_list li: {len(items)}件")
            
            if items:
                first_item = items[0]
                print(f"最初の商品: {first_item.get_text(strip=True)[:100]}...")
            
            # 他のセレクターも試す
            items2 = soup.select('div.item')
            print(f"📦 div.item: {len(items2)}件")
            
            items3 = soup.select('tr')
            print(f"📦 tr: {len(items3)}件")
            
            # 商品リンクを探す
            links = soup.find_all('a', href=True)
            product_links = [link for link in links if '/product/' in link.get('href', '')]
            print(f"🔗 商品リンク: {len(product_links)}件")
            
            if product_links:
                print(f"最初の商品リンク: {product_links[0].get('href')}")
        
        else:
            print(f"❌ HTTPエラー: {response.status_code}")
            
    except Exception as e:
        print(f"❌ エラー: {e}")

if __name__ == "__main__":
    simple_akiba_test()
