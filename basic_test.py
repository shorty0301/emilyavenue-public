#!/usr/bin/env python3
"""
基本的なテストスクリプト
"""

print("=== 基本テスト開始 ===")

try:
    print("1. インポートテスト")
    import requests
    print("   requests: OK")
    
    from bs4 import BeautifulSoup
    print("   BeautifulSoup: OK")
    
    from urllib.parse import quote_plus
    print("   urllib.parse: OK")
    
    print("2. 基本機能テスト")
    test_url = "https://www.google.com"
    response = requests.get(test_url, timeout=5)
    print(f"   HTTP接続テスト: {response.status_code}")
    
    print("3. メルカリAPIテスト")
    api_url = f"http://localhost:5000/api/scrape?keyword={quote_plus('iPhone')}&only=mercari"
    print(f"   API URL: {api_url}")
    
    response = requests.get(api_url, timeout=10)
    print(f"   API接続テスト: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"   APIレスポンス: {len(data)}件のデータ")
        if data:
            print(f"   最初の商品: {data[0].get('title', 'N/A')}")
    else:
        print(f"   APIエラー: {response.text[:200]}...")
    
except Exception as e:
    print(f"エラー: {e}")
    import traceback
    traceback.print_exc()

print("=== 基本テスト終了 ===")
