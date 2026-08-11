#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import requests
from bs4 import BeautifulSoup
import json
import re
from urllib.parse import quote_plus

def test_paypay_simple():
    """PayPayフリマ検索の簡単なテスト"""
    try:
        keyword = "iPhone"
        search_url = f"https://paypayfleamarket.yahoo.co.jp/search/{quote_plus(keyword)}"
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
        
        print(f"検索URL: {search_url}")
        response = requests.get(search_url, headers=headers, timeout=15)
        print(f"ステータス: {response.status_code}")
        
        if response.status_code != 200:
            print("エラー")
            return
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # pageDataを探す
        scripts = soup.find_all('script')
        page_data_found = False
        
        for script in scripts:
            if script.string and 'var pageData =' in script.string:
                page_data_found = True
                print("pageData発見")
                break
        
        if not page_data_found:
            print("pageDataが見つかりません")
        
        # 商品リンクを探す
        item_links = soup.find_all('a', href=re.compile(r'/item/[a-zA-Z0-9]+'))
        print(f"商品リンク数: {len(item_links)}")
        
        # 画像を探す
        images = soup.find_all('img')
        print(f"画像数: {len(images)}")
        
        # 最初の商品リンクの詳細
        if item_links:
            first_link = item_links[0]
            print(f"最初のリンク: {first_link.get('href')}")
            print(f"リンクテキスト: {first_link.get_text(strip=True)}")
            
            # 親要素から画像を探す
            parent = first_link.parent
            if parent:
                img = parent.find('img')
                if img:
                    print(f"画像URL: {img.get('src') or img.get('data-src')}")
                else:
                    print("画像が見つかりません")
        
    except Exception as e:
        print(f"エラー: {e}")

if __name__ == "__main__":
    test_paypay_simple()
