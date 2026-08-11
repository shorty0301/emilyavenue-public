#!/usr/bin/env python3
"""
一括検索専用スクレイピングシステム
各サイトから商品検索結果を取得
"""

import requests
from bs4 import BeautifulSoup
import re
import json
import time
import urllib.parse
from typing import Dict, List, Optional, Any
from urllib.parse import quote_plus
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager
import brotli
import traceback

class BulkSearchScraper:
    """一括検索専用スクレイパー"""
    
    def __init__(self):
        self.session = requests.Session()
        # デプロイ環境検出を無効化（ローカル環境に統一）
        self._is_deployment = False
        
        # プロキシ設定（日本向け）
        self._setup_proxy()
        
        # 固定User-Agent（ローカル環境に統一）
        self.user_agent = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        self._update_headers()
        # PayPay商品名のキャッシュ
        self.paypay_name_cache = {}
    
    def _setup_proxy(self):
        """プロキシ設定（無効化 - ローカル環境に統一）"""
        # プロキシを無効化してローカル環境と同じ動作に
        self.driver = None
    
    def _update_headers(self):
        """ヘッダーを更新（ローカル環境に統一）"""
        # 固定User-Agentを使用
        headers = {
            'User-Agent': self.user_agent,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
            'Accept-Language': 'ja-JP,ja;q=0.9,en-US;q=0.8,en;q=0.7',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Cache-Control': 'max-age=0',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Sec-Fetch-User': '?1',
            'DNT': '1',
            # デプロイ環境対応の追加ヘッダー
            'Sec-Ch-Ua': '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
            'Sec-Ch-Ua-Mobile': '?0',
            'Sec-Ch-Ua-Platform': '"Windows"',
            'Sec-Ch-Ua-Platform-Version': '"15.0.0"',
            'Sec-Ch-Ua-Arch': '"x86"',
            'Sec-Ch-Ua-Model': '""',
            'Sec-Ch-Ua-Bitness': '"64"',
            'Sec-Ch-Ua-Full-Version': '"120.0.6099.109"',
            'Sec-Ch-Ua-Full-Version-List': '"Not_A Brand";v="8.0.0.0", "Chromium";v="120.0.6099.109", "Google Chrome";v="120.0.6099.109"',
            'Sec-Ch-Ua-WoW64': '?0',
            # デプロイ環境対応の追加ヘッダー（ランダムIP生成を無効化）
            # デプロイ環境対応の追加セキュリティヘッダー
            'Referer': 'https://www.google.com/',
            'Origin': 'https://www.google.com',
            'X-Requested-With': 'XMLHttpRequest',
            'Accept-Language': 'ja-JP,ja;q=0.9,en-US;q=0.8,en;q=0.7',
            'Accept-Encoding': 'gzip, deflate, br'
        }
        
        self.session.headers.update(headers)
    
    
    def _make_request_with_retry(self, url: str, max_retries: int = 3) -> Optional[requests.Response]:
        """リトライ機能付きHTTPリクエスト"""
        for attempt in range(max_retries):
            try:
                response = self.session.get(url, timeout=15, allow_redirects=True)
                
                if response.status_code == 200:
                    return response
                elif response.status_code in [429, 503, 502, 504]:  # 一時的なエラー
                    if attempt < max_retries - 1:
                        time.sleep(2 ** attempt)  # 指数バックオフ
                        continue
                else:
                    return response
                    
            except requests.exceptions.RequestException as e:
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                    continue
                else:
                    return None
        
        return None
    
    def _get_driver(self):
        """Seleniumドライバーを取得（必要時のみ初期化）"""
        if self.driver is None:
            try:
                chrome_options = Options()
                chrome_options.add_argument('--headless')  # ヘッドレスモード
                chrome_options.add_argument('--no-sandbox')
                chrome_options.add_argument('--disable-dev-shm-usage')
                chrome_options.add_argument('--disable-gpu')
                chrome_options.add_argument('--disable-web-security')
                chrome_options.add_argument('--disable-features=VizDisplayCompositor')
                chrome_options.add_argument('--window-size=1920,1080')
                chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
                # デプロイ環境用の追加設定
                chrome_options.add_argument('--disable-extensions')
                chrome_options.add_argument('--disable-plugins')
                chrome_options.add_argument('--disable-images')
                chrome_options.add_argument('--disable-javascript')
                # デプロイ環境用の追加設定
                chrome_options.add_argument('--disable-blink-features=AutomationControlled')
                chrome_options.add_argument('--disable-infobars')
                chrome_options.add_argument('--disable-logging')
                chrome_options.add_argument('--disable-notifications')
                chrome_options.add_argument('--disable-popup-blocking')
                chrome_options.add_argument('--disable-translate')
                chrome_options.add_argument('--disable-web-security')
                chrome_options.add_argument('--ignore-certificate-errors')
                chrome_options.add_argument('--ignore-ssl-errors')
                chrome_options.add_argument('--ignore-certificate-errors-spki-list')
                chrome_options.add_argument('--ignore-certificate-errors-spki-list')
                chrome_options.add_argument('--remote-debugging-port=9222')
                
                # デプロイ環境でのChromeパス設定
                import os
                chrome_bin = os.environ.get('CHROME_BIN') or os.environ.get('GOOGLE_CHROME_BIN')
                chromedriver_path = os.environ.get('CHROMEDRIVER_PATH')
                
                if chrome_bin:
                    chrome_options.binary_location = chrome_bin
                
                if chromedriver_path:
                    service = Service(chromedriver_path)
                else:
                    service = Service(ChromeDriverManager().install())
                
                self.driver = webdriver.Chrome(service=service, options=chrome_options)
                
            except Exception as e:
                raise e
        return self.driver
    
    def close_driver(self):
        """Seleniumドライバーを終了"""
        if self.driver:
            self.driver.quit()
            self.driver = None
    
    def search_amazon(self, keyword: str, max_results: int = 50) -> List[Dict[str, Any]]:
        """Amazon検索（最適化版）"""
        try:
            search_url = f"https://www.amazon.co.jp/s?k={quote_plus(keyword)}"
            
            # ログファイル書き込みを無効化（デプロイ先とローカルで同じ結果にするため）
            # with open('amazon_search_debug.log', 'a', encoding='utf-8') as f:
            #     f.write(log_message + '\n')
            
            
            # 基本的なヘッダー設定（デプロイ環境対応）
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'ja-JP,ja;q=0.9,en-US;q=0.8,en;q=0.7',
                'Accept-Encoding': 'gzip, deflate, br',
                'Connection': 'keep-alive',
                'Cache-Control': 'max-age=0',
                'Sec-Fetch-Dest': 'document',
                'Sec-Fetch-Mode': 'navigate',
                'Sec-Fetch-Site': 'none',
                'Sec-Fetch-User': '?1',
                'DNT': '1',
                'Upgrade-Insecure-Requests': '1'
            }
            
            
            # アマゾン専用の独立したセッションを使用
            amazon_session = requests.Session()
            amazon_session.headers.update(headers)
            
            # 固定の待機時間（デプロイ先とローカルで同じ結果にするため）
            time.sleep(1.0)
            
            # シンプルなリトライ機能
            response = None
            for attempt in range(2):
                try:
                    response = amazon_session.get(search_url, timeout=15)
                    
                    if response.status_code == 200:
                        
                        break
                    elif response.status_code in [429, 503, 502, 504]:
                        if attempt < 1:
                            time.sleep(2)
                            continue
                    else:
                        return []
                        
                except requests.exceptions.RequestException as e:
                    if attempt < 1:
                        time.sleep(1)
                        continue
                    else:
                        return []
            
            
            if response is None or response.status_code != 200:
                return []
            
            soup = BeautifulSoup(response.content, 'html.parser')
            results = []
            
            # 商品アイテムを取得（最適化されたセレクター）
            items = []
            # 主要なセレクターのみ使用
            item_selectors = [
                'div[data-component-type="s-search-result"]',
                'div[data-asin]',
                '.s-result-item'
            ]
            
            for selector in item_selectors:
                try:
                    found_items = soup.select(selector)
                    if found_items:
                        items = found_items
                        break
                except Exception:
                    continue
            
            # シンプルなフォールバック
            if not items:
                items = soup.find_all('div', {'data-asin': True})
            
            if not items:
                return []
            
            
            # 最大件数に制限をかける
            items = items[:max_results * 3]  # 余裕を持って3倍まで処理
            
            # 重複商品を除外するためのセット
            seen_products = set()
            
            # 全商品を処理して、有効な商品のみを収集
            all_results = []
            
            for i, item in enumerate(items):
                try:
                    
                    # 商品名 - より多くのセレクターを試す
                    title_elem = None
                    title_selectors = [
                        'h2 a span[data-cy="title-recipe-title"]',
                        'h2 a span',
                        'h2 span',
                        'h2',
                        '.s-size-mini',
                        '.a-size-medium',
                        'span[data-cy="title-recipe-title"]',
                        '[data-cy="title-recipe-title"]',
                        '.s-title-instructions-style',
                        '.a-size-base-plus',
                        '.a-color-base',
                        'a[data-cy="title-recipe-title"] span',
                        'h2[data-cy="title-recipe-title"]',
                        '.s-link-style',
                        '.a-link-normal span',
                        'a[href*="/dp/"] span',
                        'a[href*="/gp/product/"] span',
                        '.a-text-normal',
                        '.s-size-mini span',
                        '.a-size-base span',
                        '.a-size-small span',
                        'span.a-size-medium',
                        'span.a-size-base-plus',
                        'span.a-color-base',
                        'a span[class*="a-size"]',
                        'a span[class*="a-color"]'
                    ]
                    
                    
                    for selector in title_selectors:
                        title_elem = item.select_one(selector)
                        if title_elem and title_elem.get_text(strip=True):
                            break
                    
                    if title_elem:
                        title = title_elem.get_text(strip=True)
                    else:
                        title = '商品名なし'
                    
                    # 商品名の品質チェック
                    if len(title) < 2 or title == '商品名なし' or title in ['...', '']:
                        continue
                    
                    # Prime動画除外チェック（無効化）
                    # プライム動画の除外を無効化して、より多くの商品を取得
                    # prime_keywords = [
                    #     'prime video', 'プライムビデオ', 'prime tv', 'プライムtv',
                    #     'amazon prime video', 'アマゾンプライムビデオ', 'prime movie', 'プライムムービー',
                    #     'streaming', 'ストリーミング', 'episode', 'エピソード',
                    #     'season', 'シーズン', 'series', 'シリーズ', 'drama', 'ドラマ',
                    #     'movie', 'ムービー', 'film', 'フィルム', 'anime', 'アニメ',
                    #     'documentary', 'ドキュメンタリー', 'tv show', 'テレビ番組',
                    #     'watch', '視聴', 'viewing', '視聴する', 'stream', 'ストリーム',
                    #     '映画', 'ドラマ', 'アニメ', 'アニメーション',
                    #     'テレビ', 'tv', '番組', 'program', 'show', 'ショー',
                    #     '視聴', '見る', '観る', 'watch', 'view', 'see',
                    #     '配信', 'streaming', 'ストリーミング', '放送', 'broadcast',
                    #     '動画', 'video', '映像', '音楽', 'music', '楽曲', 'song', '歌',
                    #     '音声', 'audio', 'サウンド', 'sound', '音', 'voice',
                    #     'ゲーム', 'game', 'プレイ', 'play', '遊び',
                    #     'アプリ', 'app', 'アプリケーション', 'application',
                    #     'ソフトウェア', 'software', 'プログラム', 'program',
                    #     'データ', 'data', 'ファイル', 'file', 'コンテンツ', 'content',
                    #     'netflix', 'hulu', 'disney+', 'disney plus', 'hbo', 'hbo max'
                    # ]
                    
                    # title_lower = title.lower()
                    # # より厳密な条件：複数のキーワードが含まれている場合のみ除外
                    # prime_count = sum(1 for keyword in prime_keywords if keyword in title_lower)
                    # if prime_count >= 2:  # 2つ以上のキーワードが含まれている場合のみ除外
                    #     continue
                    
                    
                    # 商品URL取得
                    link_elem = None
                    link_selectors = [
                        'h2 a',
                        'h3 a',
                        '.s-size-mini a',
                        'a[data-cy="title-recipe-title"]',
                        'a[href*="/dp/"]',
                        'a[href*="/gp/product/"]',
                        'a[href*="/product/"]',
                        '.s-link-style a',
                        'a[class*="link"]'
                    ]
                    
                    for selector in link_selectors:
                        link_elem = item.select_one(selector)
                        if link_elem and link_elem.get('href'):
                            break
                    
                    product_url = ''
                    if link_elem:
                        href = link_elem.get('href', '')
                        if href.startswith('/'):
                            product_url = 'https://www.amazon.co.jp' + href
                        elif href.startswith('http'):
                            product_url = href
                        else:
                            product_url = 'https://www.amazon.co.jp/' + href
                    
                    # URLでPrime動画を除外
                    if product_url and any(keyword in product_url.lower() for keyword in ['/dp/B0', '/gp/video', '/prime-video', '/streaming']):
                        continue
                    
                    # アプリ・デジタル商品の除外チェック
                    # より厳密なアプリ・デジタル商品のキーワード（物理商品を除外しない）
                    app_keywords = [
                        'アプリストア', 'appstore', 'ダウンロード版', 'download版', 
                        'デジタル版', 'digital版', '電子書籍', 'ebook', 
                        'kindle版', 'audible版', 'ソフトウェア版', 'software版',
                        '動画配信', 'video配信', '映画配信', 'movie配信',
                        'ストリーミング', 'streaming', '配信版', 'digital配信'
                    ]
                    title_lower = title.lower()
                    # 複数のキーワードが含まれている場合のみ除外（単一キーワードでは除外しない）
                    app_count = sum(1 for keyword in app_keywords if keyword in title_lower)
                    if app_count >= 2:  # 2つ以上のキーワードが含まれている場合のみ除外
                        continue
                    
                    # 検索キーワードとの関連性チェック
                    keyword_lower = keyword.lower()
                    title_lower = title.lower()
                    
                    # より厳密な関連性チェック（日本語対応版）
                    keyword_found = False
                    
                    # キーワードを単語に分割してチェック
                    keyword_words = keyword_lower.split()
                    
                    # 日本語の検索キーワードの同義語マッピング
                    synonym_map = {
                        'iphone': ['iphone', 'アイフォン', 'apple'],
                        'air pods': ['airpods', 'air pods', 'エアポッズ', 'apple'],
                        'airpods': ['airpods', 'air pods', 'エアポッズ', 'apple'],
                        'ピカチュウ': ['ピカチュウ', 'pikachu', 'ポケモン', 'pokemon'],
                        'ぬいぐるみ': ['ぬいぐるみ', 'plush', 'フィギュア', 'figure', 'おもちゃ', 'toy']
                    }
                    
                    # 主要キーワードが含まれているかチェック
                    for word in keyword_words:
                        # 同義語も含めてチェック
                        search_terms = [word]
                        if word in synonym_map:
                            search_terms.extend(synonym_map[word])
                        
                        for term in search_terms:
                            if term in title_lower:
                                keyword_found = True
                                break
                        
                        if keyword_found:
                            break
                    
                    # 検索キーワードが含まれていない場合は除外
                    if not keyword_found:
                        continue
                        
                    
                    # ASINでPrime動画を除外（B0で始まるASINはPrime動画の可能性が高い）
                    code = 'N/A'
                    if product_url and '/dp/' in product_url:
                        asin_match = re.search(r'/dp/([A-Z0-9]{10})', product_url)
                        if asin_match:
                            code = asin_match.group(1)
                    
                    if code != 'N/A' and code.startswith('B0'):
                        # 物理商品のキーワードが含まれている場合は除外しない
                        physical_keywords = ['ケース', 'case', 'カバー', 'cover', 'フィルム', 'film', '保護', 'protect', 'アクセサリ', 'accessory', '充電', 'charge', 'ケーブル', 'cable', 'iPhone', 'iPad', 'Mac', 'Apple', 'Samsung', 'Google', 'Sony', 'Nintendo', 'Switch', 'PlayStation', 'Xbox', 'スマートフォン', 'スマホ', 'タブレット', 'PC', 'パソコン', 'モニター', 'ディスプレイ', 'キーボード', 'マウス', 'ヘッドフォン', 'イヤホン', 'スピーカー', 'カメラ', 'レンズ', 'バッテリー', '充電器', 'アダプター', 'ホルダー', 'スタンド']
                        title_lower = title.lower()
                        
                        # デジタル商品のキーワードをチェック（除外すべきもの）
                        digital_keywords = ['アプリ', 'app', 'ソフトウェア', 'software', 'ダウンロード', 'download', 'デジタル', 'digital', '電子書籍', 'ebook', 'kindle', 'audible', '動画', 'video', '映画', 'movie', '音楽', 'music', 'ゲーム', 'game', 'アプリストア', 'appstore']
                        
                        # デジタル商品のキーワードが含まれている場合は除外
                        if any(keyword in title_lower for keyword in digital_keywords):
                            continue
                        
                        # 物理商品のキーワードが含まれている場合は通過
                        if any(keyword in title_lower for keyword in physical_keywords):
                            pass
                        else:
                            # 物理商品キーワードがなくても、デジタル商品でなければ通過
                            pass
                    
                    # 価格 - より多くのセレクターを試す
                    price_elem = None
                    price_selectors = [
                        '.a-price-whole',
                        '.a-offscreen',
                        '.a-price .a-offscreen',
                        '.a-price-range .a-offscreen',
                        'span[data-a-color="price"]',
                        '.a-price-symbol',
                        '.a-price .a-price-whole',
                        '.a-price .a-price-symbol',
                        '.a-price-range .a-price-whole',
                        '.a-price-range .a-price-symbol',
                        'span[class*="price"]',
                        '.a-text-price',
                        '.a-color-price',
                        '.a-price .a-price-currency',
                        '.a-price .a-price-fraction',
                        'span[class*="a-price"]',
                        'span[class*="a-offscreen"]',
                        '.a-price-range',
                        '.a-price-range .a-price-currency',
                        '.a-price-range .a-price-fraction',
                        'span[data-a-color="base"]',
                        'span[data-a-color="secondary"]',
                        '.a-price-range .a-price-whole',
                        '.a-price-range .a-price-symbol',
                        '.a-price-range .a-price-currency',
                        '.a-price-range .a-price-fraction'
                    ]
                    
                    for selector in price_selectors:
                        price_elem = item.select_one(selector)
                        if price_elem and price_elem.get_text(strip=True):
                            break
                    
                    if price_elem:
                        price_text = price_elem.get_text(strip=True)
                    else:
                        price_text = '0'
                        
                        # フォールバック：商品アイテム全体から価格を探す
                        all_text = item.get_text()
                        price_matches = re.findall(r'[\d,]+円|[\d,]+¥|¥[\d,]+', all_text)
                        if price_matches:
                            price_text = price_matches[0]
                    
                    price = self._extract_price(price_text)
                    # 価格が0の場合は除外
                    if price == 0:
                        continue
                    
                    # 画像 - より多くのセレクターを試す
                    img_elem = None
                    img_selectors = [
                        'img.s-image',
                        'img[data-image-latency]',
                        'img[data-src]',
                        'img[src*="amazon"]',
                        'img'
                    ]
                    
                    for selector in img_selectors:
                        img_elem = item.select_one(selector)
                        if img_elem and img_elem.get('src'):
                            break
                    
                    image_url = img_elem.get('src', '') if img_elem else ''
                    
                    # 商品コード（ASIN）
                    code = 'N/A'
                    
                    # 1. data-asin属性から取得
                    code_elem = item.find('div', {'data-asin': True})
                    if code_elem:
                        code = code_elem.get('data-asin', 'N/A')
                    
                    # 2. 商品アイテム全体からdata-asin属性を探す
                    if code == 'N/A':
                        for elem in item.find_all(['div', 'span', 'article', 'section']):
                            if elem.get('data-asin'):
                                code = elem.get('data-asin')
                                break
                    
                    # 3. URLからASINを抽出（複数のパターンに対応）
                    if code == 'N/A':
                        url_patterns = [
                            r'/dp/([A-Z0-9]{10})',  # /dp/ASIN
                            r'/gp/product/([A-Z0-9]{10})',  # /gp/product/ASIN
                            r'/product/([A-Z0-9]{10})',  # /product/ASIN
                            r'/asin/([A-Z0-9]{10})',  # /asin/ASIN
                            r'asin=([A-Z0-9]{10})',  # asin=ASIN
                        ]
                        
                        for pattern in url_patterns:
                            asin_match = re.search(pattern, product_url)
                            if asin_match:
                                code = asin_match.group(1)
                                break
                    
                    # 4. 商品名やテキストからASINを探す（最後の手段）
                    if code == 'N/A':
                        all_text = item.get_text()
                        asin_match = re.search(r'\b([A-Z0-9]{10})\b', all_text)
                        if asin_match:
                            code = asin_match.group(1)
                    
                    
                    # 在庫状況 - より詳細な判定
                    stock = 'In Stock'
                    stock_indicators = [
                        'span[class*="stock"]',
                        'span[class*="availability"]',
                        'span[class*="sold"]',
                        'span[class*="unavailable"]'
                    ]
                    
                    for indicator in stock_indicators:
                        stock_elem = item.select_one(indicator)
                        if stock_elem:
                            stock_text = stock_elem.get_text(strip=True).lower()
                            if any(word in stock_text for word in ['売り切れ', 'sold out', '在庫なし', 'unavailable', 'out of stock']):
                                stock = 'Out of Stock'
                                break
                    
                    
                    all_results.append({
                        'site': 'amazon',
                        'name': title,
                        'title': title,
                        'price': price,
                        'stock': stock,
                        'url': product_url,
                        'image_url': image_url,
                        'code': code
                    })
                    
                    # 最大件数に達したら処理を終了
                    if len(all_results) >= max_results:
                        break
                    
                except Exception as e:
                    continue
            
            
            return all_results
            
        except Exception as e:
            return []
    
    def search_rakuten(self, keyword: str, max_results: int = 20) -> List[Dict[str, Any]]:
        """楽天市場検索（最適化版）"""
        try:
            search_url = f"https://search.rakuten.co.jp/search/mall/{quote_plus(keyword)}/"
            
            # 基本的なヘッダー設定
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'ja-JP,ja;q=0.9,en;q=0.8',
                'Accept-Encoding': 'gzip, deflate, br',
                'Connection': 'keep-alive'
            }
            
            # セッション設定
            session = requests.Session()
            session.headers.update(headers)
            
            # 固定の待機時間（デプロイ先とローカルで同じ結果にするため）
            time.sleep(1.0)
            
            # シンプルなリトライ機能
            response = None
            for attempt in range(2):
                try:
                    response = session.get(search_url, timeout=15, allow_redirects=True)
                    
                    if response.status_code == 200:
                        break
                    elif response.status_code in [429, 503, 502, 504]:
                        if attempt < 1:
                            time.sleep(2)
                            continue
                    else:
                        return []
                        
                except requests.exceptions.RequestException as e:
                    if attempt < 1:
                        time.sleep(1)
                        continue
                    else:
                        return []
            
            if response is None or response.status_code != 200:
                return []
            
            soup = BeautifulSoup(response.content, 'html.parser')
            results = []
            
            # 商品アイテムを取得（最適化されたセレクター）
            items = []
            # 主要なセレクターのみ使用
            item_selectors = [
                'div.searchresultitem',
                'div[class*="searchresultitem"]',
                'div[class*="item"]'
            ]
            
            for selector in item_selectors:
                try:
                    found_items = soup.select(selector)
                    if found_items:
                        items = found_items
                        break
                except Exception:
                    continue
            
            # シンプルなフォールバック
            if not items:
                items = soup.find_all('div', class_=lambda x: x and ('item' in x.lower() or 'product' in x.lower()))
            
            if not items:
                return []
            
            # 最大件数に制限をかける
            items = items[:max_results * 3]  # 余裕を持って3倍まで処理
            
            # 重複商品を除外するためのセット
            seen_products = set()
            
            for i, item in enumerate(items):
                # 既に最大件数に達している場合は処理を終了
                if len(results) >= max_results:
                    break
                    
                try:
                    # 商品名 - 楽天市場の現在の構造に合わせて改善
                    title_elem = None
                    title_selectors = [
                        # 楽天市場の主要タイトルセレクター
                        'h2.title a',
                        'h3.title a',
                        'h2.title',
                        'h3.title',
                        'a.title',
                        '.title a',
                        '.title',
                        'h2 a',
                        'h3 a',
                        'h2',
                        'h3',
                        'a[class*="title"]',
                        'a[class*="name"]',
                        '.item-name',
                        '.product-name',
                        # 楽天市場の新しいセレクター
                        'a[data-testid*="title"]',
                        'a[data-testid*="name"]',
                        'h2[data-testid*="title"]',
                        'h3[data-testid*="title"]',
                        'div[class*="title"]',
                        'div[class*="name"]',
                        'p[class*="title"]',
                        'p[class*="name"]',
                        'span[class*="title"]',
                        'span[class*="name"]',
                        # 汎用的なセレクター
                        'a',
                        'h1', 'h2', 'h3', 'h4', 'h5', 'h6'
                    ]
                    
                    for selector in title_selectors:
                        title_elem = item.select_one(selector)
                        if title_elem:
                            title_text = title_elem.get_text(strip=True)
                            # 商品名らしい文字列かチェック（長さと内容）
                            if title_text and len(title_text) > 5 and not title_text.isdigit():
                                break
                    
                    title = title_elem.get_text(strip=True) if title_elem else '商品名なし'
                    
                    # 商品名の品質チェック（より緩い条件）
                    if len(title) < 3 or title == '商品名なし' or title in ['...', '']:
                        continue
                    
                    # 価格 - 楽天市場の現在の構造に合わせて改善
                    price_elem = None
                    price_text = '0'
                    
                    # 楽天市場の現在の価格セレクター（優先順位順）
                    price_selectors = [
                        # 楽天市場の主要価格セレクター（最新の構造）- 高優先度
                        'span.price',
                        'span.yen',
                        'span.important',
                        '.price',
                        '.yen',
                        '.important',
                        'span[class*="price"]',
                        'span[class*="yen"]',
                        'span[class*="important"]',
                        'span[class*="cost"]',
                        'span[class*="amount"]',
                        'span[class*="value"]',
                        'span[class*="money"]',
                        'span[class*="currency"]',
                        # 楽天市場の新しい価格セレクター
                        'span[data-testid*="price"]',
                        'span[data-testid*="cost"]',
                        'span[data-testid*="yen"]',
                        'div[data-testid*="price"]',
                        'div[data-testid*="cost"]',
                        'div[data-testid*="yen"]',
                        # 中優先度
                        'div[class*="price"]',
                        'div[class*="cost"]',
                        'div[class*="yen"]',
                        'div[class*="money"]',
                        'p[class*="price"]',
                        'p[class*="cost"]',
                        'p[class*="yen"]',
                        'strong[class*="price"]',
                        'strong[class*="cost"]',
                        'strong[class*="yen"]',
                        'b[class*="price"]',
                        'b[class*="cost"]',
                        'b[class*="yen"]',
                        # 低優先度（最後の手段）
                        'span',
                        'div',
                        'p',
                        'strong',
                        'b'
                    ]
                    
                    # 価格要素を探す
                    for selector in price_selectors:
                        try:
                            elements = item.select(selector)
                            for elem in elements:
                                text = elem.get_text(strip=True)
                                if text and any(char in text for char in ['円', '¥', '0', '1', '2', '3', '4', '5', '6', '7', '8', '9']):
                                    # 価格らしい文字列かより厳密にチェック
                                    if re.search(r'[\d,]+円|[\d,]+¥|¥[\d,]+|[\d,]+', text):
                                        # 価格の妥当性をチェック（より厳密な条件）
                                        price_match = re.search(r'[\d,]+', text.replace(',', ''))
                                        if price_match:
                                            try:
                                                price_num = int(price_match.group(0))
                                                # より厳密な価格範囲チェック（500円以上、100万円未満）
                                                if 500 <= price_num < 1000000:
                                                    # 楽天らしい価格かチェック（送料やポイントなど除外）
                                                    if not any(word in text.lower() for word in ['送料', 'ポイント', '還元', '割引', '税込', '税抜', '配送', '手数料', 'fee', 'shipping', 'discount']):
                                                        price_elem = elem
                                                        price_text = text
                                                        break
                                            except ValueError:
                                                continue
                            if price_elem:
                                break
                        except Exception as e:
                            continue
                    
                    # フォールバック：全体のテキストから価格を探す
                    if not price_elem:
                        all_text = item.get_text()
                        price_matches = re.findall(r'[\d,]+円|[\d,]+¥|¥[\d,]+', all_text)
                        if price_matches:
                            # 価格を降順でソートして、最も高い価格を優先
                            valid_prices = []
                            for match in price_matches:
                                price_num = re.search(r'[\d,]+', match.replace(',', ''))
                                if price_num:
                                    try:
                                        price_val = int(price_num.group(0))
                                        if 500 <= price_val < 1000000:
                                            # 送料やポイントなど除外
                                            if not any(word in match.lower() for word in ['送料', 'ポイント', '還元', '割引', '税込', '税抜', '配送', '手数料', 'fee', 'shipping', 'discount']):
                                                valid_prices.append((price_val, match))
                                    except ValueError:
                                        continue
                            
                            # 最も高い価格を選択
                            if valid_prices:
                                valid_prices.sort(key=lambda x: x[0], reverse=True)
                                price_text = valid_prices[0][1]
                    
                    price_text = price_elem.get_text(strip=True) if price_elem else '0'
                    price = self._extract_price(price_text)
                    
                    # 画像 - より多くのセレクターを試す
                    img_elem = None
                    img_selectors = [
                        'img.image',
                        'img[class*="image"]',
                        'img[class*="photo"]',
                        'img[class*="thumb"]',
                        'img[src*="rakuten"]',
                        'img'
                    ]
                    
                    for selector in img_selectors:
                        img_elem = item.select_one(selector)
                        if img_elem and img_elem.get('src'):
                            break
                    
                    image_url = img_elem.get('src', '') if img_elem else ''
                    
                    # 商品URL - より多くのセレクターを試す
                    link_elem = None
                    link_selectors = [
                        'h2.title a',
                        'h3.title a',
                        'a.title',
                        '.title a',
                        'h2 a',
                        'h3 a',
                        'a[class*="title"]',
                        'a[class*="name"]',
                        'a[href*="/item/"]',
                        'a[href*="/product/"]',
                        'a'
                    ]
                    
                    for selector in link_selectors:
                        link_elem = item.select_one(selector)
                        if link_elem and link_elem.get('href'):
                            break
                    
                    product_url = link_elem.get('href', '') if link_elem else ''
                    
                    # URLの正規化
                    if product_url and not product_url.startswith('http'):
                        if product_url.startswith('/'):
                            product_url = 'https://item.rakuten.co.jp' + product_url
                        else:
                            product_url = 'https://item.rakuten.co.jp/' + product_url
                    
                    # 商品コード（楽天商品ID）- 改善版
                    code = 'N/A'
                    
                    # URLから商品コードを抽出（複数のパターンに対応）
                    url_patterns = [
                        r'/item/([^/?]+)',  # /item/商品ID
                        r'/product/([^/?]+)',  # /product/商品ID
                        r'/mall/([^/?]+)',  # /mall/商品ID
                        r'item_id=([^&]+)',  # item_id=商品ID
                        r'product_id=([^&]+)',  # product_id=商品ID
                        r'id=([^&]+)',  # id=商品ID
                    ]
                    
                    for pattern in url_patterns:
                        code_match = re.search(pattern, product_url)
                        if code_match:
                            code = code_match.group(1)
                            break
                    
                    # HTMLから直接商品コードを取得（data属性など）
                    if code == 'N/A':
                        code_selectors = [
                            '[data-item-id]',
                            '[data-product-id]',
                            '[data-id]',
                            '[data-code]',
                            '[data-sku]',
                            '.item-id',
                            '.product-id',
                            '.item-code',
                            '.product-code'
                        ]
                        
                        for selector in code_selectors:
                            code_elem = item.select_one(selector)
                            if code_elem:
                                code = code_elem.get('data-item-id') or code_elem.get('data-product-id') or code_elem.get('data-id') or code_elem.get('data-code') or code_elem.get('data-sku') or code_elem.get_text(strip=True)
                                if code:
                                    break
                    
                    # 在庫状況 - より詳細な判定
                    stock = 'In Stock'
                    stock_indicators = [
                        'span[class*="stock"]',
                        'span[class*="availability"]',
                        'span[class*="sold"]',
                        'span[class*="unavailable"]',
                        'span[class*="status"]',
                        '.stock-status',
                        '.availability'
                    ]
                    
                    for indicator in stock_indicators:
                        stock_elem = item.select_one(indicator)
                        if stock_elem:
                            stock_text = stock_elem.get_text(strip=True).lower()
                            if any(word in stock_text for word in ['売り切れ', 'sold out', '在庫なし', 'unavailable', 'out of stock', '完売', '品切れ']):
                                stock = 'Out of Stock'
                                break
                    
                    # 重複商品チェック（商品名と価格で判定）
                    product_key = f"{title}_{price}"
                    if product_key in seen_products:
                        continue  # 重複商品はスキップ
                    
                    seen_products.add(product_key)
                    
                    # 結果を追加
                    results.append({
                        'site': 'rakuten',
                        'name': title,
                        'title': title,
                        'price': price,
                            'stock': stock,
                            'url': product_url,
                            'image_url': image_url,
                            'code': code
                        })
                    
                    # 最大件数に達したら処理を終了
                    if len(results) >= max_results:
                        break
                    
                except Exception as e:
                    continue
            
            return results
            
        except Exception as e:
            return []
    
    def search_yahoo_shopping(self, keyword: str, max_results: int = 20) -> List[Dict[str, Any]]:
        """Yahoo!ショッピング検索（改善版）"""
        try:
            search_url = f"https://shopping.yahoo.co.jp/search?p={quote_plus(keyword)}"
            response = self.session.get(search_url, timeout=15)
            
            if response.status_code != 200:
                return []
            
            soup = BeautifulSoup(response.content, 'html.parser')
            results = []
            
            # 商品アイテムを取得（複数のセレクターを試す）
            items = []
            
            # 1. SearchResultItemクラスを探す
            items = soup.select('div[class*="SearchResultItem"]')
            
            # 2. フォールバック：SearchResultクラスを試す
            if not items:
                items = soup.select('div[class*="SearchResult"]')
            
            # 3. フォールバック：商品リンクを含む要素を探す
            if not items:
                items = soup.select('a[href*="store.shopping.yahoo.co.jp"]')
            
            # 4. 最後の手段：リンクと画像を含むdiv要素を探す
            if not items:
                items = [div for div in soup.find_all('div') if div.find('a') and div.find('img')]
            
            items = items[:max_results * 3]  # 余裕を持って3倍まで処理
            
            # 重複商品を除外するためのセット
            seen_products = set()
            
            for i, item in enumerate(items):
                # 既に最大件数に達している場合は処理を終了
                if len(results) >= max_results:
                    break
                try:
                    # 商品名取得（複数の方法を試す）
                    title = '商品名なし'
                    
                    # 1. ItemTitleクラスを探す
                    title_elem = item.select_one('span[class*="ItemTitle"]')
                    if title_elem:
                        title = title_elem.get_text(strip=True)
                    
                    # 2. detailLinkクラスを探す
                    if not title or title == '商品名なし':
                        title_elem = item.select_one('a[class*="detailLink"]')
                        if title_elem:
                            title = title_elem.get_text(strip=True)
                    
                    # 3. store.shopping.yahoo.co.jpのリンクを探す
                    if not title or title == '商品名なし':
                        title_elem = item.select_one('a[href*="store.shopping.yahoo.co.jp"]')
                        if title_elem:
                            title = title_elem.get_text(strip=True)
                    
                    # 4. 最後のフォールバック：他のリンクを探す
                    if not title or title == '商品名なし':
                        title_elem = item.find('a', href=True)
                        if title_elem:
                            title = title_elem.get_text(strip=True)
                    
                    # 5. 最後の手段：全体のテキストから商品名らしい部分を抽出
                    if not title or title == '商品名なし':
                        all_text = item.get_text(strip=True)
                        # 長いテキストの最初の部分を商品名として使用
                        if len(all_text) > 10:
                            title = all_text[:100]  # 最初の100文字を使用
                    
                    # 商品名の品質チェック（レビューを除外）
                    if len(title) < 3 or title == '商品名なし' or title in ['...', '']:
                        continue
                    
                    # 商品ではない項目を除外（Yahoo!ショッピング専用）
                    invalid_titles = [
                        '最安値を見る', '最安値', '価格比較', '価格を見る',
                        'レビュー', 'review', '評価', 'rating', '星', 'star',
                        'コメント', 'comment', '口コミ', '感想', '意見',
                        'ランキング', 'ranking', 'ベスト', 'best',
                        '比較', 'compare', '違い', 'difference',
                        '使い方', 'how to', '方法', 'method',
                        '説明', 'explanation', '詳細', 'detail',
                        '情報', 'information', 'ニュース', 'news',
                        '記事', 'article', 'ブログ', 'blog',
                        'まとめ', 'summary', '一覧', 'list',
                        'おすすめ', 'recommend', '人気', 'popular',
                        '新着', 'new', 'セール', 'sale',
                        '特集', 'feature', 'キャンペーン', 'campaign',
                        'ヘルプ', 'help', 'サポート', 'support',
                        'ログイン', 'login', '会員', 'member',
                        'カート', 'cart', '注文', 'order',
                        '配送', 'shipping', '送料', 'delivery',
                        'ポイント', 'point', '還元', 'cashback',
                        'クーポン', 'coupon', '割引', 'discount',
                        '無料', 'free', 'お得', 'bargain',
                        '期間限定', 'limited', '数量限定', 'limited quantity',
                        '在庫', 'stock', '品切れ', 'sold out',
                        '予約', 'reservation', '発売', 'release',
                        'お知らせ', 'notice', '重要', 'important',
                        '注意', 'caution', '警告', 'warning',
                        '利用規約', 'terms', 'プライバシー', 'privacy',
                        '会社概要', 'about', '採用', 'recruit',
                        'お問い合わせ', 'contact', 'FAQ', 'よくある質問'
                    ]
                    
                    title_lower = title.lower()
                    
                    # 完全一致で除外
                    if title in invalid_titles or title_lower in [t.lower() for t in invalid_titles]:
                        continue
                    
                    # 部分一致で除外（より厳密な条件）
                    invalid_count = sum(1 for keyword in invalid_titles if keyword in title_lower)
                    if invalid_count >= 1:  # 1つでも該当するキーワードがあれば除外
                        continue
                    
                    # 価格が0円の商品を除外（「最安値を見る」など）
                    if '¥0' in title or '0円' in title or '0 円' in title:
                        continue
                    
                    # 価格取得（Yahooショッピングの実際の構造に合わせて修正）
                    price_text = '0'
                    # まず全体のテキストから価格を探す
                    all_text = item.get_text()
                    price_matches = re.findall(r'[\d,]+円|[\d,]+¥|¥[\d,]+', all_text)
                    if price_matches:
                        price_text = price_matches[0]  # 最初の価格を使用
                    else:
                        # フォールバック：価格要素を探す
                        price_elem = item.select_one('span[class*="price"], div[class*="price"], .price, .yen')
                        if price_elem:
                            price_text = price_elem.get_text(strip=True)
                    
                    price = self._extract_price(price_text)
                    
                    # 画像取得（Yahooショッピングの実際の構造に合わせて改善）
                    image_url = ''
                    img_selectors = [
                        # Yahoo!ショッピングの主要画像セレクター（高優先度）
                        'img[class*="Image"]',
                        'img[class*="Thumbnail"]',
                        'img[class*="Product"]',
                        'img[class*="Item"]',
                        'img[class*="image"]',
                        'img[class*="photo"]',
                        'img[class*="pic"]',
                        'img[class*="thumb"]',
                        # 遅延読み込み画像（中優先度）
                        'img[data-src]',
                        'img[data-lazy]',
                        'img[data-original]',
                        'img[data-defer]',
                        # Yahoo!ショッピングのドメイン（中優先度）
                        'img[src*="shopping.yahoo.co.jp"]',
                        'img[src*="yahoo"]',
                        'img[src*="shop.yahoo"]',
                        # 一般的な画像セレクター（低優先度）
                        'img[src]',
                        'img'
                    ]
                    
                    for selector in img_selectors:
                        img_elem = item.select_one(selector)
                        if img_elem:
                            # 複数の属性を試す（遅延読み込み対応）
                            for attr in ['data-src', 'data-lazy', 'data-original', 'data-defer', 'src']:
                                image_url = img_elem.get(attr, '')
                                if image_url and not image_url.startswith('data:') and len(image_url) > 10:
                                    # 画像らしいURLかチェック
                                    if any(ext in image_url.lower() for ext in ['.jpg', '.jpeg', '.png', '.gif', '.webp']) or 'image' in image_url.lower():
                                        # プレースホルダー画像を除外
                                        if not any(pattern in image_url.lower() for pattern in ['優良', 'yuryo', 'placeholder', 'default', 'no-image', 'blank']):
                                            # alt属性もチェック
                                            img_alt = img_elem.get('alt', '').lower()
                                            if not any(pattern in img_alt for pattern in ['優良', 'yuryo', 'placeholder', 'default', 'no-image', 'blank']):
                                                break
                                else:
                                    image_url = ''
                            
                            if image_url:
                                break
                    
                    # 相対URLを絶対URLに変換
                    if image_url and not image_url.startswith('http'):
                        if image_url.startswith('/'):
                            image_url = 'https://shopping.yahoo.co.jp' + image_url
                        else:
                            image_url = 'https://shopping.yahoo.co.jp/' + image_url
                    
                    # 画像URLの品質チェック
                    if image_url:
                        # 無効な画像URLを除外（Yahoo!ショッピング専用）
                        invalid_patterns = [
                            'placeholder', 'default', 'no-image', 'blank', 'empty', 'loading', 'spacer',
                            '優良', 'yuryo', 'good', 'excellent', 'superior',  # プレースホルダーテキスト
                            'noimage', 'no_image', 'noimg', 'no_img',
                            'icon', 'logo', 'banner', 'ad', 'advertisement',
                            '1x1', 'pixel', 'transparent', 'clear'
                        ]
                        
                        # URLとalt属性の両方をチェック
                        img_alt = img_elem.get('alt', '').lower() if img_elem else ''
                        
                        if (any(pattern in image_url.lower() for pattern in invalid_patterns) or
                            any(pattern in img_alt for pattern in invalid_patterns)):
                            image_url = ''
                        
                        # 画像サイズが小さすぎる場合は除外（1x1ピクセルなど）
                        img_width = img_elem.get('width', '') if img_elem else ''
                        img_height = img_elem.get('height', '') if img_elem else ''
                        if (img_width == '1' or img_height == '1' or 
                            img_width == '0' or img_height == '0'):
                            image_url = ''
                    
                    # フォールバック：親要素から画像を探す
                    if not image_url:
                        # 親要素や兄弟要素から画像を探す
                        parent = item.parent
                        if parent:
                            for selector in ['img', 'img[src]', 'img[data-src]']:
                                img_elem = parent.select_one(selector)
                                if img_elem:
                                    image_url = img_elem.get('data-src') or img_elem.get('src', '')
                                    if image_url and not image_url.startswith('data:') and len(image_url) > 10:
                                        if image_url.startswith('/'):
                                            image_url = 'https://shopping.yahoo.co.jp' + image_url
                                        break
                    
                    # URL取得（複数の方法を試す）
                    product_url = ''
                    
                    # 1. store.shopping.yahoo.co.jpのリンクを探す
                    link_elem = item.select_one('a[href*="store.shopping.yahoo.co.jp"]')
                    if link_elem:
                        product_url = link_elem.get('href', '')
                    
                    # 2. フォールバック：他のリンクを探す
                    if not product_url:
                        link_elem = item.find('a', href=True)
                        if link_elem:
                            product_url = link_elem.get('href', '')
                    
                    # URLの正規化
                    if product_url and not product_url.startswith('http'):
                        if product_url.startswith('/'):
                            product_url = 'https://shopping.yahoo.co.jp' + product_url
                        else:
                            product_url = 'https://shopping.yahoo.co.jp/' + product_url
                    
                    # URLの品質チェック
                    if not product_url or product_url == '':
                        continue
                    
                    # 明らかにレビューや情報ページのURLのみを除外
                    if any(keyword in product_url.lower() for keyword in ['review', 'レビュー', 'blog', 'ブログ', 'article', '記事']):
                        continue
                    
                    # 商品コード
                    code = 'N/A'
                    
                    # 1. URLから商品コードを抽出（複数のパターンに対応）
                    url_patterns = [
                        r'/product/([^/?&]+)',  # /product/商品ID
                        r'/item/([^/?&]+)',  # /item/商品ID
                        r'/mall/([^/?&]+)',  # /mall/商品ID
                        r'item_id=([^&]+)',  # item_id=商品ID
                        r'product_id=([^&]+)',  # product_id=商品ID
                        r'id=([^&]+)',  # id=商品ID
                        r'code=([^&]+)',  # code=商品ID
                        r'sku=([^&]+)',  # sku=商品ID
                    ]
                    
                    for pattern in url_patterns:
                        code_match = re.search(pattern, product_url)
                        if code_match:
                            code = code_match.group(1)
                            # 商品コードの妥当性チェック
                            if len(code) >= 3 and not code.isdigit():  # 3文字以上で、数字のみではない
                                break
                            elif code.isdigit() and len(code) >= 6:  # 数字のみの場合は6桁以上
                                break
                            else:
                                code = 'N/A'
                    
                    # 2. HTMLから直接商品コードを取得（data属性など）
                    if code == 'N/A':
                        code_selectors = [
                            '[data-item-id]',
                            '[data-product-id]',
                            '[data-id]',
                            '[data-code]',
                            '[data-sku]',
                            '[data-item-code]',
                            '[data-product-code]',
                            '.item-id',
                            '.product-id',
                            '.item-code',
                            '.product-code',
                            '.sku'
                        ]
                        
                        for selector in code_selectors:
                            code_elem = item.select_one(selector)
                            if code_elem:
                                code = (code_elem.get('data-item-id') or 
                                       code_elem.get('data-product-id') or 
                                       code_elem.get('data-id') or 
                                       code_elem.get('data-code') or 
                                       code_elem.get('data-sku') or 
                                       code_elem.get('data-item-code') or 
                                       code_elem.get('data-product-code') or 
                                       code_elem.get_text(strip=True))
                                if code and len(code) >= 3:
                                    break
                    
                    # 3. 商品名やテキストから商品コードを探す（最後の手段）
                    if code == 'N/A':
                        all_text = item.get_text()
                        # 商品コードらしいパターンを探す（英数字の組み合わせ）
                        code_patterns = [
                            r'\b([A-Z0-9]{6,12})\b',  # 6-12文字の英数字
                            r'\b([a-zA-Z0-9]{8,15})\b',  # 8-15文字の英数字
                        ]
                        
                        for pattern in code_patterns:
                            code_match = re.search(pattern, all_text)
                            if code_match:
                                potential_code = code_match.group(1)
                                # 商品コードらしいかチェック
                                if (len(potential_code) >= 6 and 
                                    not potential_code.isdigit() and 
                                    not potential_code.isalpha() and
                                    not any(word in potential_code.lower() for word in ['price', 'yen', '円', 'tax', 'free'])):
                                    code = potential_code
                                    break
                    
                    # 在庫状況
                    stock = 'In Stock'
                    stock_elem = item.select_one('span[class*="stock"], span[class*="sold"], .stock-status')
                    if stock_elem:
                        stock_text = stock_elem.get_text(strip=True).lower()
                        if any(word in stock_text for word in ['売り切れ', 'sold out', '在庫なし', 'unavailable']):
                            stock = 'Out of Stock'
                    
                    # 重複商品チェック（商品名と価格で判定）
                    product_key = f"{title}_{price}"
                    if product_key in seen_products:
                        continue  # 重複商品はスキップ
                    
                    seen_products.add(product_key)
                    
                    result = {
                        'site': 'yahoo',
                        'name': title,
                        'title': title,
                        'price': price,
                        'stock': stock,
                        'url': product_url,
                        'image_url': image_url,
                        'code': code
                    }
                    results.append(result)
                    
                except Exception as e:
                    continue
            
            return results
            
        except Exception as e:
            return []
    
    def search_mercari(self, keyword: str, max_results: int = 10) -> List[Dict[str, Any]]:
        """メルカリ検索 - Seleniumを使用した実装"""
        try:
            
            # Seleniumの設定（importはファイル先頭で既に実行済み）
            
            chrome_options = Options()
            chrome_options.add_argument('--headless')  # ヘッドレスモード
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument('--disable-web-security')
            chrome_options.add_argument('--disable-features=VizDisplayCompositor')
            chrome_options.add_argument('--window-size=1920,1080')
            chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
            chrome_options.add_argument('--disable-blink-features=AutomationControlled')
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            driver = None
            try:
                driver = webdriver.Chrome(options=chrome_options)
                
                # メルカリの検索ページにアクセス
                search_url = f"https://jp.mercari.com/search?keyword={quote_plus(keyword)}"
                driver.get(search_url)
                
                # ページの読み込みを待つ
                wait = WebDriverWait(driver, 15)  # タイムアウトを延長
                
                # 商品が読み込まれるまで待つ
                try:
                    # 商品リンクが表示されるまで待つ
                    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, 'a[href*="/items/"]')))
                except TimeoutException:
                    # 追加の待機時間
                    time.sleep(5)
                    
                    # 別のセレクターでも試す
                    try:
                        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, 'div[class*="item"], div[class*="product"], main section')))
                        pass
                    except TimeoutException:
                        pass
                        pass
                
                # 商品リンクを取得（複数のセレクターを試す）
                item_links = []
                
                # 1. 商品リンクを直接探す
                item_links = driver.find_elements(By.CSS_SELECTOR, 'a[href*="/items/"]')
                
                # 2. 商品リンクが見つからない場合、より広範囲なセレクターを試す
                if not item_links:
                    alternative_selectors = [
                        'a[href*="/item/"]',
                        'div[class*="item"] a',
                        'div[class*="Item"] a',
                        'div[class*="product"] a',
                        'div[class*="Product"] a',
                        'div[class*="card"] a',
                        'div[class*="Card"] a',
                        'article a',
                        'section a',
                        'main a',
                        '[data-testid*="item"] a',
                        '[data-testid*="product"] a'
                    ]
                    
                    for selector in alternative_selectors:
                        try:
                            found_links = driver.find_elements(By.CSS_SELECTOR, selector)
                            if found_links:
                                item_links = found_links
                                break
                        except Exception as e:
                            continue
                
                # 3. それでも見つからない場合、全てのリンクから商品らしきものを探す
                if not item_links:
                    all_links = driver.find_elements(By.TAG_NAME, 'a')
                    for link in all_links:
                        href = link.get_attribute('href')
                        if href and ('/item' in href or 'item' in href.lower()):
                            item_links.append(link)
                
                results = []
                
                # 商品情報を抽出
                for i, link in enumerate(item_links[:max_results]):
                    try:
                        # 商品名を取得
                        title = '商品名なし'
                        try:
                            # 商品名のセレクターを複数試す
                            title_selectors = [
                                'h3', 'h2', 'h1',
                                '[data-testid*="item"]',
                                '[class*="title"]',
                                '[class*="name"]',
                                'span[class*="title"]',
                                'div[class*="title"]'
                            ]
                            
                            for selector in title_selectors:
                                try:
                                    title_elem = link.find_element(By.CSS_SELECTOR, selector)
                                    if title_elem and title_elem.text.strip():
                                        title = title_elem.text.strip()
                                        break
                                except NoSuchElementException:
                                    continue
                            
                            # リンクのテキストから商品名を抽出
                            if title == '商品名なし':
                                link_text = link.text.strip()
                                if link_text and len(link_text) > 5:
                                    # 価格パターンを除外
                                    clean_text = re.sub(r'\d{1,3}(,\d{3})*円', '', link_text)
                                    clean_text = re.sub(r'いいね！', '', clean_text)
                                    clean_text = clean_text.strip()
                                    if clean_text:
                                        title = clean_text
                            
                        except Exception as e:
                            pass
                        
                        # 価格を取得
                        price = "0"
                        try:
                            # まず、商品リンク全体のテキストから価格を抽出
                            link_text = link.text.strip()
                            # ¥マークと円マークの両方に対応
                            price_match = re.search(r'¥\s*([\d,]+)', link_text) or re.search(r'([\d,]+)円', link_text)
                            if price_match:
                                price = price_match.group(1).replace(',', '')
                            else:
                                # CSSセレクターで価格要素を探す
                                price_selectors = [
                                    '[class*="price"]',
                                    '[class*="Price"]',
                                    '.item-price',
                                    '.price',
                                    '[data-testid*="price"]',
                                    'span[class*="yen"]',
                                    'div[class*="yen"]'
                                ]
                                
                                for selector in price_selectors:
                                    try:
                                        price_elems = link.find_elements(By.CSS_SELECTOR, selector)
                                        for price_elem in price_elems:
                                            if price_elem:
                                                price_text = price_elem.text.strip()
                                                # ¥マークと円マークの両方に対応
                                                price_match = re.search(r'¥\s*([\d,]+)', price_text) or re.search(r'([\d,]+)円', price_text)
                                                if price_match:
                                                    price = price_match.group(1).replace(',', '')
                                                    break
                                        if price != "0":
                                            break
                                    except Exception as selector_error:
                                        continue
                                
                                # まだ価格が取得できていない場合は、商品リンク内のすべての要素をチェック
                                if price == "0":
                                    all_elements = link.find_elements(By.XPATH, './/*')
                                    for j, elem in enumerate(all_elements[:20]):  # 最初の20要素のみチェック
                                        try:
                                            elem_text = elem.text.strip()
                                            # ¥マークと円マークの両方をチェック
                                            if elem_text and (re.search(r'¥\s*\d+', elem_text) or re.search(r'\d+円', elem_text)):
                                                # ¥マークと円マークの両方に対応
                                                price_match = re.search(r'¥\s*([\d,]+)', elem_text) or re.search(r'([\d,]+)円', elem_text)
                                                if price_match:
                                                    price = price_match.group(1).replace(',', '')
                                                    break
                                        except:
                                            continue
                                    
                        except Exception as e:
                            continue
                        
                        # 商品URLを取得
                        url = link.get_attribute('href')
                        if url and not url.startswith('http'):
                            url = f"https://jp.mercari.com{url}"
                        
                        # 画像URLを取得
                        image_url = ""
                        try:
                            img_elem = link.find_element(By.CSS_SELECTOR, 'img')
                            image_url = img_elem.get_attribute('src') or img_elem.get_attribute('data-src')
                            if image_url and not image_url.startswith('http'):
                                if image_url.startswith('//'):
                                    image_url = 'https:' + image_url
                                elif image_url.startswith('/'):
                                    image_url = 'https://jp.mercari.com' + image_url
                        except NoSuchElementException:
                            pass
                        
                        if title and len(title) > 3:
                            results.append({
                                'site': 'mercari',
                                'name': title,
                                'title': title,
                                'price': price,
                                'stock': 'In Stock',
                                'url': url,
                                'image_url': image_url,
                                'images': [image_url] if image_url else [],
                                'code': f"MERCARI_{i+1}"
                            })
                    
                    except Exception as e:
                        continue
                
                return results
                
            finally:
                if driver:
                    driver.quit()
            
        except Exception as e:
            return []
    
    
    def get_paypay_item_name(self, item_url: str) -> str:
        """PayPayの個別商品ページから商品名を取得"""
        try:
            # キャッシュをチェック
            if item_url in self.paypay_name_cache:
                return self.paypay_name_cache[item_url]
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'ja-JP,ja;q=0.9,en;q=0.8',
                'Accept-Encoding': 'gzip, deflate, br',
                'DNT': '1',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1'
            }
            
            response = self.session.get(item_url, headers=headers, timeout=10)
            if response.status_code != 200:
                return '商品名なし'
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # 1. タイトルタグから取得
            title_tag = soup.find('title')
            if title_tag:
                title_text = title_tag.get_text(strip=True)
                # "商品名 | PayPayフリマ" の形式から商品名を抽出
                if ' | PayPayフリマ' in title_text:
                    product_name = title_text.split(' | PayPayフリマ')[0].strip()
                    if product_name and len(product_name) > 3:
                        self.paypay_name_cache[item_url] = product_name
                        return product_name
            
            # 2. h1タグから取得
            h1_tags = soup.find_all('h1')
            for h1 in h1_tags:
                h1_text = h1.get_text(strip=True)
                if h1_text and len(h1_text) > 3 and 'PayPay' not in h1_text:
                    self.paypay_name_cache[item_url] = h1_text
                    return h1_text
            
            # 3. メタタグから取得
            meta_tags = soup.find_all('meta')
            for meta in meta_tags:
                if meta.get('property') == 'og:title':
                    og_title = meta.get('content', '').strip()
                    if og_title and len(og_title) > 3:
                        self.paypay_name_cache[item_url] = og_title
                        return og_title
            
            # 4. 商品名らしきクラス名を探す
            possible_selectors = [
                '[class*="title"]', '[class*="name"]', '[class*="product"]',
                '[class*="item"]', '[data-testid*="title"]', '[data-testid*="name"]'
            ]
            
            for selector in possible_selectors:
                elements = soup.select(selector)
                for elem in elements:
                    text = elem.get_text(strip=True)
                    if text and len(text) > 5 and 'PayPay' not in text and '円' not in text:
                        self.paypay_name_cache[item_url] = text
                        return text
            
            result = '商品名なし'
            # キャッシュに保存
            self.paypay_name_cache[item_url] = result
            return result
            
        except Exception as e:
            result = '商品名なし'
            # エラーでもキャッシュに保存（再試行を避ける）
            self.paypay_name_cache[item_url] = result
            return result
    
    def get_paypay_item_images(self, item_url: str) -> List[str]:
        """PayPayの個別商品ページから商品画像を取得（重複排除済み）"""
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'ja-JP,ja;q=0.9,en;q=0.8',
                'Accept-Encoding': 'gzip, deflate, br',
                'DNT': '1',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1'
            }
            
            response = self.session.get(item_url, headers=headers, timeout=10)
            if response.status_code != 200:
                return []
            
            soup = BeautifulSoup(response.content, 'html.parser')
            found_images = []
            
            # 1. 一般的なセレクタで画像を取得
            img_selectors = [
                '[data-testid="item-image"] img',
                '.item-image img',
                '.item-images img',
                'img[data-testid="image"]',
                '.product-image img',
                '.main-image img',
                '.hero-image img',
                '.featured-image img'
            ]
            
            for selector in img_selectors:
                imgs = soup.select(selector)
                for img in imgs:
                    src = img.get('src') or img.get('data-src') or img.get('data-original')
                    if src and src.startswith('http'):
                        found_images.append(src)
            
            # 2. 正規表現で画像URLを検索
            paypay_patterns = [
                r'https?://auctions\.c\.yimg\.jp/images\.auctions\.yahoo\.co\.jp/image/[^"\s]+\.(?:jpg|jpeg|png|webp)',
                r'https?://item-shopping\.c\.yimg\.jp/[^"\s]+\.(?:jpg|jpeg|png|webp)'
            ]
            
            html_text = response.text
            for pattern in paypay_patterns:
                matches = list(re.finditer(pattern, html_text, re.IGNORECASE))
                for match in matches:
                    url_match = match.group(0)
                    if url_match not in found_images:
                        found_images.append(url_match)
            
            # 3. 重複排除とフィルタリング
            unique_images = []
            seen_urls = set()
            
            for img_url in found_images:
                # 明らかに商品画像でないものを除外
                exclude_patterns = [
                    'sprite', 'icon', 'logo', 'banner', 'ads', 'tracking',
                    'button', 'arrow', 'star', 'heart', 'check', 'close',
                    'menu', 'nav', 'header', 'footer', 'sidebar',
                    'thumb', 'small', 'mini', 'tiny', 'profile', 'avatar',
                    'background', 'pattern', 'texture', 'border', 'shadow'
                ]
                
                img_url_lower = img_url.lower()
                if any(pattern in img_url_lower for pattern in exclude_patterns):
                    continue
                
                # 重複チェック
                if img_url not in seen_urls:
                    unique_images.append(img_url)
                    seen_urls.add(img_url)
            
            return unique_images[:10]  # 最大10枚まで
            
        except Exception as e:
            return []
    
    def extract_product_name_from_text(self, text: str) -> str:
        """テキストから商品名を抽出（価格やUI要素を除外）"""
        if not text:
            return '商品名なし'
        
        
        # より柔軟な商品名抽出
        # PayPayの場合は、価格の前の部分を商品名として使用
        # 例: "ポケモンカード ピカチュウ 38,000円いいね！" → "ポケモンカード ピカチュウ"
        
        # 1. 価格パターンの前の部分を抽出
        price_pattern = r'([^0-9]+?)\s*\d{1,3}(,\d{3})*円'
        match = re.search(price_pattern, text)
        if match:
            product_name = match.group(1).strip()
            if len(product_name) > 3:
                return product_name[:100]
        
        # 2. いいね！の前の部分を抽出
        like_pattern = r'([^0-9]+?)\s*いいね！'
        match = re.search(like_pattern, text)
        if match:
            product_name = match.group(1).strip()
            if len(product_name) > 3:
                return product_name[:100]
        
        # 3. 改行で分割して各行をチェック
        lines = text.split('\n')
        for line in lines:
            line = line.strip()
            if len(line) > 5:
                # 価格パターンが含まれていない行を探す
                if not re.search(r'\d+円', line) and not re.search(r'いいね', line):
                    return line[:100]
        
        # 4. 価格パターンを除去してから抽出
        clean_text = text
        # より具体的な価格パターンを除去
        price_patterns = [
            r'\d{1,3}(,\d{3})*円いいね！',
            r'\d{1,3}(,\d{3})*円',
            r'いいね！最大\d+%対象',
            r'最大\d+%対象',
            r'いいね！',
            r'対象',
            r'送料',
            r'無料',
            r'即購入',
            r'お気に入り'
        ]
        
        for pattern in price_patterns:
            clean_text = re.sub(pattern, '', clean_text)
        
        # 余分な空白を除去
        clean_text = re.sub(r'\s+', ' ', clean_text.strip())
        
        # 短すぎる場合は元のテキストの最初の部分を使用
        if len(clean_text) < 5:
            # 元のテキストから最初の意味のある部分を抽出
            words = text.split()
            for word in words:
                if len(word) > 3 and not re.search(r'\d+円', word):
                    return word[:100]
        
        return clean_text[:100] if clean_text else '商品名なし'

    def search_paypay(self, keyword: str, max_results: int = 10) -> List[Dict[str, Any]]:
        """PayPayフリマ検索 - 元の動作していたバージョンに戻す"""
        try:
            
            # PayPayフリマの検索URL
            search_url = f"https://paypayfleamarket.yahoo.co.jp/search/{quote_plus(keyword)}"
            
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
                'Cache-Control': 'max-age=0'
            }
            
            response = self.session.get(search_url, headers=headers, timeout=15)
            
            if response.status_code != 200:
                return []
            
            soup = BeautifulSoup(response.content, 'html.parser')
            results = []
            
            
            # JavaScriptのpageDataから商品情報を取得
            page_data = None
            scripts = soup.find_all('script')
            for script in scripts:
                if script.string and 'var pageData =' in script.string:
                    try:
                        # pageDataの部分を抽出
                        script_content = script.string
                        start_idx = script_content.find('var pageData =')
                        if start_idx != -1:
                            # pageDataの終了位置を探す（セミコロンまで）
                            end_idx = script_content.find('};', start_idx)
                            if end_idx != -1:
                                page_data_str = script_content[start_idx:end_idx + 2]
                                # var pageData = を削除
                                page_data_str = page_data_str.replace('var pageData =', '').strip()
                                if page_data_str.endswith('};'):
                                    page_data_str = page_data_str[:-1]  # 最後のセミコロンを削除
                                
                                page_data = json.loads(page_data_str)
                                break
                    except Exception as e:
                        continue
            
            if not page_data or 'items' not in page_data:
                return []
            
            # HTMLから商品リンクを取得
            item_links = soup.find_all('a', href=re.compile(r'/item/[a-zA-Z0-9]+'))
            
            if not item_links:
                return []
            
            # 商品情報を抽出
            items = page_data['items']
            print(f"PayPayフリマ 全商品数: {len(items)}")
            
            # 商品IDをキーとした商品名マップを作成（全商品から）
            product_name_map = {}
            for item in items:
                product_id = item.get('productID', '')
                product_name = item.get('productName', '').strip()
                if product_id and product_name:
                    product_name_map[product_id] = product_name
            
            print(f"PayPayフリマ 商品名マップ作成完了: {len(product_name_map)}件")
            
            # 個別ページアクセスが必要な商品を特定
            items_needing_individual_access = []
            for i, link in enumerate(item_links[:max_results]):
                href = link.get('href', '')
                if href.startswith('/'):
                    url = f"https://paypayfleamarket.yahoo.co.jp{href}"
                else:
                    url = href
                
                product_id = ""
                if '/item/' in href:
                    product_id = href.split('/item/')[-1]
                
                if not (product_id and product_id in product_name_map):
                    items_needing_individual_access.append((i, link, url, product_id))
            
            print(f"PayPayフリマ 個別ページアクセスが必要な商品数: {len(items_needing_individual_access)}")
            
            # 個別ページから商品名を取得（最大10件までに増加）
            individual_names = {}
            for i, (original_index, link, url, product_id) in enumerate(items_needing_individual_access[:10]):
                print(f"PayPayフリマ 個別ページアクセス {i+1}/10: {url}")
                title = self.get_paypay_item_name(url)
                if title and title != '商品名なし':
                    individual_names[product_id] = title
                    print(f"PayPayフリマ 個別ページから商品名取得成功: {title[:50]}...")
                else:
                    print(f"PayPayフリマ 個別ページから商品名取得失敗")
                
                # リクエスト間隔を空ける
                time.sleep(0.5)
            
            # 商品IDと画像URLのマッピングを作成（改良版）
            product_image_map = {}
            
            # 各商品リンクに対応する画像を順番に取得
            for i, link in enumerate(item_links[:max_results]):
                try:
                    href = link.get('href', '')
                    product_id = ""
                    if '/item/' in href:
                        product_id = href.split('/item/')[-1]
                    
                    if not product_id:
                        continue
                    
                    # 商品リンクの親要素から画像を探す
                    parent = link.parent
                    image_url = ""
                    
                    if parent:
                        # 親要素内の画像を探す
                        img_elem = parent.find('img')
                        if img_elem:
                            image_url = img_elem.get('src') or img_elem.get('data-src', '') or img_elem.get('data-lazy', '') or img_elem.get('data-original', '')
                        
                        # 親要素で見つからない場合は祖父要素から探す
                        if not image_url:
                            grandparent = parent.parent
                            if grandparent:
                                img_elem = grandparent.find('img')
                                if img_elem:
                                    image_url = img_elem.get('src') or img_elem.get('data-src', '') or img_elem.get('data-lazy', '') or img_elem.get('data-original', '')
                    
                    # 画像URLを正規化
                    if image_url:
                        if not image_url.startswith('http'):
                            if image_url.startswith('//'):
                                image_url = 'https:' + image_url
                            elif image_url.startswith('/'):
                                image_url = 'https://paypayfleamarket.yahoo.co.jp' + image_url
                        
                        # 有効な画像URLかチェック
                        if image_url.startswith('http') and 'auc-pctr.c.yimg.jp' in image_url:
                            product_image_map[product_id] = image_url
                            print(f"PayPayフリマ 商品{i+1} 画像取得成功: {product_id} -> {image_url[:100]}...")
                        else:
                            print(f"PayPayフリマ 商品{i+1} 無効な画像URL: {image_url[:100]}...")
                    else:
                        print(f"PayPayフリマ 商品{i+1} 画像要素が見つかりません")
                
                except Exception as e:
                    print(f"PayPayフリマ 商品{i+1} 画像取得エラー: {e}")
                    continue
            
            print(f"PayPayフリマ 画像マッピング完了: {len(product_image_map)}件")
            
            # 商品情報を構築
            for i, link in enumerate(item_links[:max_results]):
                try:
                    # 商品URLを取得
                    href = link.get('href', '')
                    if href.startswith('/'):
                        url = f"https://paypayfleamarket.yahoo.co.jp{href}"
                    else:
                        url = href
                    
                    # 商品IDを抽出
                    product_id = ""
                    if '/item/' in href:
                        product_id = href.split('/item/')[-1]
                    
                    # 商品名を取得（優先順位: pageData > 個別ページ > フォールバック）
                    title = '商品名なし'
                    if product_id and product_id in product_name_map:
                        title = product_name_map[product_id]
                        print(f"PayPayフリマ 商品{i+1} pageDataから商品名取得成功: {title[:50]}...")
                    elif product_id and product_id in individual_names:
                        title = individual_names[product_id]
                        print(f"PayPayフリマ 商品{i+1} 個別ページから商品名取得成功: {title[:50]}...")
                    else:
                        # リンクテキストから商品名を抽出（フォールバック）
                        link_text = link.get_text(strip=True)
                        title = self.extract_product_name_from_text(link_text)
                        print(f"PayPayフリマ 商品{i+1} フォールバック: {title[:50]}...")
                    
                    # 価格を取得
                    price = "0"
                    link_text = link.get_text(strip=True)
                    price_match = re.search(r'([\d,]+)円', link_text)
                    if price_match:
                        price = price_match.group(1).replace(',', '')
                    
                    # 画像URLを取得（個別ページから実際の商品画像を取得）
                    image_urls = self.get_paypay_item_images(url)
                    if image_urls:
                        # 最初の画像を使用（重複排除済み）
                        image_url = image_urls[0]
                        print(f"PayPayフリマ 商品{i+1} 画像URL取得成功: {image_url[:100]}...")
                    else:
                        # フォールバック: マッピングから取得
                        image_url = product_image_map.get(product_id, "")
                        if image_url:
                            print(f"PayPayフリマ 商品{i+1} フォールバック画像URL取得成功: {image_url[:100]}...")
                        else:
                            print(f"PayPayフリマ 商品{i+1} 画像URL取得失敗")
                    
                    if title and len(title) > 3:
                        results.append({
                            'site': 'paypay',
                            'name': title,
                            'title': title,
                            'price': price,
                            'stock': 'In Stock',
                            'url': url,
                            'image_url': image_url,
                            'images': [image_url] if image_url else [],
                            'code': f"PAYPAY_{i+1}"
                        })
                        print(f"PayPayフリマ 商品追加: {title[:50]}... - {price}円")
                
                except Exception as e:
                    print(f"PayPayフリマ 商品{i+1}処理エラー: {e}")
                    continue
            
            print(f"PayPayフリマ 検索完了: {len(results)}件")
            return results
            
        except Exception as e:
            print(f"PayPayフリマ 検索エラー: {e}")
            traceback.print_exc()
            return []
    
    def search_suruga(self, keyword: str, max_results: int = 10) -> List[Dict[str, Any]]:
        """駿河屋検索 - Reactアプリと同じ実装"""
        try:
            print(f"駿河屋検索: {keyword}")
            
            # 駿河屋の検索URL（複数のパターンを試す）
            search_urls = [
                f"https://www.suruga-ya.jp/search?category=&search_word={quote_plus(keyword)}",
                f"https://www.suruga-ya.jp/search?search_word={quote_plus(keyword)}",
                f"https://www.suruga-ya.jp/search?q={quote_plus(keyword)}"
            ]
            
            search_url = search_urls[0]  # デフォルトは最初のURL
            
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
                'Cache-Control': 'max-age=0',
                'Referer': 'https://www.suruga-ya.jp/',
                'Origin': 'https://www.suruga-ya.jp'
            }
            
            response = self.session.get(search_url, headers=headers, timeout=15)
            if response.status_code != 200:
                print(f"駿河屋 エラー: {response.status_code}")
                return []
            
            # Brotli圧縮を無効にして通常のテキストとして処理
            html_content = response.text
            print("駿河屋 通常のテキストとして処理")
            
            # 文字エンコーディングを明示的に指定
            response.encoding = 'utf-8'
            soup = BeautifulSoup(html_content, 'html.parser')
            results = []
            
            # 商品アイテムを取得（より具体的なセレクターを使用）
            items = []
            
            # 直接div.item要素を探す
            item_divs = soup.find_all('div', class_='item')
            print(f"駿河屋 div.item要素発見: {len(item_divs)}件")
            
            if item_divs:
                # 店舗一覧ページ（/product/other/）を除外
                filtered_items = []
                for item in item_divs:
                    # 商品リンクをチェック
                    links = item.find_all('a', href=True)
                    is_valid_item = True
                    
                    for link in links:
                        href = link.get('href', '')
                        # 店舗一覧ページのみを除外（/product/other/は除外、/product/detail/は含める）
                        if '/product/other/' in href:
                            is_valid_item = False
                            break
                    
                    if is_valid_item:
                        filtered_items.append(item)
                
                items = filtered_items
                print(f"駿河屋 フィルタ後商品数: {len(items)}件")
            else:
                print("駿河屋 div.item要素が見つかりませんでした")
            
            # 商品リンクが見つからない場合は、他のセレクターを試す
            if not items:
                selectors = [
                    'div[class*="goods"]',
                    'div[class*="product"]',
                    'div[class*="item"]',
                    'tr[class*="item"]',
                    'td[class*="item"]'
                ]
                
                for selector in selectors:
                    items = soup.select(selector)
                    if items:
                        print(f"駿河屋 商品発見: {len(items)}件 (セレクター: {selector})")
                        break
            
            # セレクターで見つからない場合は、より広範囲に検索
            if not items:
                # 全てのdiv要素をチェック
                all_divs = soup.find_all('div')
                for div in all_divs:
                    # 商品らしき要素を探す（画像とテキストがあるdiv）
                    img = div.find('img')
                    text = div.get_text(strip=True)
                    if img and text and len(text) > 10:
                        items.append(div)
                        if len(items) >= max_results:
                            break
                
                if items:
                    print(f"駿河屋 商品発見（広範囲検索）: {len(items)}件")
            
            # 商品が見つからない場合は、リンクから商品を探す
            if not items:
                # 駿河屋の商品リンクパターン（/product/detail/）
                links = soup.find_all('a', href=re.compile(r'/product/detail/'))
                for link in links[:max_results]:
                    # リンクの親要素を商品として扱う
                    parent = link.parent
                    if parent:
                        items.append(parent)
                
                if items:
                    print(f"駿河屋 商品発見（リンク検索）: {len(items)}件")
            
            # まだ見つからない場合は、商品名を含む要素を探す
            if not items:
                # 商品名らしき要素を探す
                text_elements = soup.find_all(text=re.compile(keyword, re.IGNORECASE))
                for text_elem in text_elements:
                    parent = text_elem.parent
                    if parent and parent.name in ['div', 'td', 'li', 'article']:
                        # 商品らしき要素かチェック
                        text = parent.get_text(strip=True)
                        if len(text) > 10 and len(text) < 200:  # 適切な長さのテキスト
                            items.append(parent)
                            if len(items) >= max_results:
                                break
                
                if items:
                    print(f"駿河屋 商品発見（テキスト検索）: {len(items)}件")
            
            # まだ見つからない場合は、テーブル行を探す
            if not items:
                rows = soup.find_all('tr')
                for row in rows:
                    # 商品らしき行を探す（画像とテキストがある行）
                    img = row.find('img')
                    text = row.get_text(strip=True)
                    if img and text and len(text) > 10:
                        items.append(row)
                        if len(items) >= max_results:
                            break
                
                if items:
                    print(f"駿河屋 商品発見（テーブル検索）: {len(items)}件")
            
            if not items:
                print("駿河屋 商品が見つかりませんでした")
                return []
            
            # 各商品アイテムから情報を取得
            for item in items[:max_results]:
                try:
                    # 商品名を取得（div.itemのテキストから直接取得）
                    title = '商品名なし'
                    
                    # まずdiv.itemのテキスト全体を取得
                    item_text = item.get_text(strip=True)
                    
                    if item_text and len(item_text) > 10:
                        # テキストを行に分割して商品名を探す
                        lines = item_text.split('\n')
                        
                        for line in lines:
                            line = line.strip()
                            # 商品名らしき行を探す（価格や送料以外）
                            if (len(line) > 10 and 
                                not line.startswith('¥') and 
                                not line.startswith('税込') and
                                not line.startswith('送料') and
                                not line.startswith('発売日') and
                                not line.startswith('中古') and
                                not line.startswith('新品') and
                                not line.isdigit()):
                                # 商品名を短くする（発売日以降を削除）
                                title = line
                                # 発売日以降の情報を削除
                                if '発売日' in title:
                                    title = title.split('発売日')[0].strip()
                                # 税込以降の情報を削除
                                if '税込' in title:
                                    title = title.split('税込')[0].strip()
                                # 送料以降の情報を削除
                                if '送料' in title:
                                    title = title.split('送料')[0].strip()
                                # 条件により以降の情報を削除
                                if '条件により' in title:
                                    title = title.split('条件により')[0].strip()
                                # タイトルが長すぎる場合は100文字で切り詰め
                                if len(title) > 100:
                                    title = title[:100] + '...'
                                break
                    
                    # ナビゲーション要素を除外
                    if title in ['商品名なし', 'セーフサーチ 未設定', 'サインイン', 'サインアウト', 'カート', 'お気に入り']:
                        continue
                    
                    # 短すぎるタイトルも除外（条件を緩和）
                    if len(title) < 3:
                        continue
                    
                    # 価格を取得（テキストから直接検索）
                    price = '0'
                    
                    # 駿河屋の価格パターンを包括的に検索
                    price_patterns = [
                        # 新品価格
                        r'新品通常価格¥([0-9,]+)',
                        r'新品価格¥([0-9,]+)',
                        r'定価：¥([0-9,]+)',
                        r'定価：￥([0-9,]+)',
                        
                        # 税込価格
                        r'税込([0-9,]+)',
                        r'￥([0-9,]+)税込',
                        r'¥([0-9,]+)税込',
                        
                        # 中古価格
                        r'中古：¥([0-9,]+)',
                        r'中古：￥([0-9,]+)',
                        r'中古¥([0-9,]+)',
                        r'中古￥([0-9,]+)',
                        
                        # 値下げ価格
                        r'値下げ.*?¥([0-9,]+)',
                        r'値下げ.*?￥([0-9,]+)',
                        r'タイムセール.*?¥([0-9,]+)',
                        r'タイムセール.*?￥([0-9,]+)',
                        
                        # 一般的な価格表記
                        r'¥([0-9,]+)',
                        r'￥([0-9,]+)',
                        r'([0-9,]+)円'
                    ]
                    
                    # 価格候補を収集
                    price_candidates = []
                    for pattern in price_patterns:
                        matches = re.findall(pattern, item_text)
                        for match in matches:
                            if isinstance(match, tuple):
                                match = match[0]
                            clean_price = match.replace(',', '')
                            if clean_price.isdigit():
                                price_value = int(clean_price)
                                # 妥当な価格範囲（50円〜100万円）
                                if 50 <= price_value <= 1000000:
                                    price_candidates.append(price_value)
                    
                    # 最も低い価格を選択（通常は中古価格）
                    if price_candidates:
                        price = str(min(price_candidates))
                    
                    # 商品URLを取得
                    product_url = ''
                    link_elem = item.find('a')
                    if link_elem:
                        href = link_elem.get('href', '')
                        if href:
                            if href.startswith('/'):
                                product_url = f"https://www.suruga-ya.jp{href}"
                            else:
                                product_url = href
                    
                    # 商品コードを取得（駿河屋の商品IDパターン）
                    product_code = ''
                    if product_url:
                        # /product/detail/560555894 のパターン
                        code_match = re.search(r'/product/detail/([^/?]+)', product_url)
                        if code_match:
                            product_code = f"SURUGA_{code_match.group(1)}"
                        else:
                            # /item/ のパターンも試す
                            code_match = re.search(r'/item/([^/?]+)', product_url)
                            if code_match:
                                product_code = f"SURUGA_{code_match.group(1)}"
                    
                    # 画像を取得（複数の方法を試す）
                    image_url = ''
                    
                    # 方法1: 直接のimgタグ
                    img_elem = item.find('img')
                    if img_elem:
                        src = img_elem.get('src', '') or img_elem.get('data-src', '') or img_elem.get('data-lazy', '')
                        if src and not src.startswith('data:'):
                            if src.startswith('//'):
                                image_url = f"https:{src}"
                            elif src.startswith('/'):
                                image_url = f"https://www.suruga-ya.jp{src}"
                            else:
                                image_url = src
                    
                    # 方法2: 商品IDから画像URLを生成
                    if not image_url and product_url:
                        product_id_match = re.search(r'/product/detail/([^/?]+)', product_url)
                        if product_id_match:
                            product_id = product_id_match.group(1)
                            image_url = f"https://www.suruga-ya.jp/database/photo.php?shinaban={product_id}&size=m"
                    
                    # 方法2: 背景画像として設定されている場合
                    if not image_url:
                        style_elem = item.find(attrs={'style': re.compile(r'background-image')})
                        if style_elem:
                            style = style_elem.get('style', '')
                            bg_match = re.search(r'background-image:\s*url\(["\']?([^"\']+)["\']?\)', style)
                            if bg_match:
                                bg_url = bg_match.group(1)
                                if bg_url.startswith('//'):
                                    image_url = f"https:{bg_url}"
                                elif bg_url.startswith('/'):
                                    image_url = f"https://www.suruga-ya.jp{bg_url}"
                                else:
                                    image_url = bg_url
                    
                    # 方法3: data属性から取得
                    if not image_url:
                        for attr in ['data-src', 'data-lazy', 'data-original', 'data-image']:
                            data_elem = item.find(attrs={attr: True})
                            if data_elem:
                                data_src = data_elem.get(attr, '')
                                if data_src and not data_src.startswith('data:'):
                                    if data_src.startswith('//'):
                                        image_url = f"https:{data_src}"
                                    elif data_src.startswith('/'):
                                        image_url = f"https://www.suruga-ya.jp{data_src}"
                                    else:
                                        image_url = data_src
                                    break
                    
                    # 在庫状況を取得
                    stock = "In Stock"
                    item_text_lower = item_text.lower()
                    if ('品切れ' in item_text_lower or 
                        '売り切れ' in item_text_lower or 
                        '完売' in item_text_lower or
                        'sold out' in item_text_lower):
                        stock = "Sold Out"
                    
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
                    print(f"駿河屋 商品追加: {title[:50]}... - {price}円 - 画像: {image_url[:50] if image_url else 'なし'}")
                    
                except Exception as e:
                    print(f"駿河屋 商品解析エラー: {e}")
                    continue
            
            # 新入荷順にソート（新入荷を最優先、次に値下げ、最後に通常商品）
            def sort_key(item):
                title = item.get('title', '')
                title_lower = title.lower()
                
                # 新入荷商品を最優先
                if '新入荷' in title_lower:
                    return (0, title)  # 最優先、同じ優先度内ではタイトル順
                # 値下げ商品を2番目
                elif '値下げ' in title_lower:
                    return (1, title)
                # タイムセール商品を3番目
                elif 'タイムセール' in title_lower:
                    return (2, title)
                # その他の商品を最後
                else:
                    return (3, title)
            
            results.sort(key=sort_key)
            
            print(f"駿河屋 結果数: {len(results)}")
            return results
            
        except Exception as e:
            print(f"駿河屋 エラー: {e}")
            return []
    
    def search_offmall(self, keyword: str, max_results: int = 10) -> List[Dict[str, Any]]:
        """オフモール検索 - 修正版（偽のデータを排除）"""
        try:
            print(f"オフモール検索: {keyword}")
            
            # オフモールの検索URL
            search_url = f"https://netmall.hardoff.co.jp/search/?q={quote_plus(keyword)}"
            
            # セッションに既にヘッダーが設定済みのため、特別なヘッダーのみ追加
            headers = {
                'Referer': 'https://netmall.hardoff.co.jp/',
                'Origin': 'https://netmall.hardoff.co.jp'
            }
            
            response = self.session.get(search_url, headers=headers, timeout=15)
            if response.status_code != 200:
                print(f"オフモール エラー: {response.status_code}")
                return []
            
            soup = BeautifulSoup(response.content, 'html.parser')
            results = []
            
            # 実際の商品ページへのリンクを探す（/product/で始まるリンク）
            product_links = soup.find_all('a', href=re.compile(r'/product/\d+'))
            
            if not product_links:
                print("オフモール 商品リンクが見つかりませんでした")
                return []
            
            print(f"オフモール 商品リンク発見: {len(product_links)}件")
            
            # 各商品リンクから情報を取得
            for link in product_links[:max_results]:
                try:
                    href = link.get('href', '')
                    if not href:
                        continue
                    
                    # 商品URLを構築
                    if href.startswith('/'):
                        product_url = f"https://netmall.hardoff.co.jp{href}"
                    else:
                        product_url = href
                    
                    # 商品コードを取得
                    product_code = ''
                    code_match = re.search(r'/product/(\d+)', href)
                    if code_match:
                        product_code = f"OFFMALL_{code_match.group(1)}"
                    
                    # 商品名を取得（リンクのテキストまたは親要素から）
                    title = ''
                    
                    # リンクのテキストをチェック
                    link_text = link.get_text(strip=True)
                    if link_text and len(link_text) > 3:
                        title = link_text
                    else:
                        # 親要素から商品名を探す
                        parent = link.parent
                        if parent:
                            # 親要素内のテキストを探す
                            parent_text = parent.get_text(strip=True)
                            if parent_text and len(parent_text) > 3:
                                title = parent_text
                            else:
                                # 兄弟要素から探す
                                for sibling in parent.find_all(['h1', 'h2', 'h3', 'h4', 'span', 'div']):
                                    sibling_text = sibling.get_text(strip=True)
                                    if sibling_text and len(sibling_text) > 3:
                                        title = sibling_text
                                        break
                    
                    # カテゴリ名やナビゲーション要素を除外
                    if title:
                        # カテゴリ名を除外（より厳密に）
                        category_names = [
                            'カテゴリ', '検索結果', '商品一覧', '商品検索', '検索',
                            'トップページ', 'ホーム', 'メニュー', 'ナビゲーション'
                        ]
                        
                        # 短すぎるタイトルや明らかなカテゴリ名のみ除外
                        if (len(title) < 3 or 
                            any(cat in title for cat in category_names) or
                            title in ['カメラ', 'パソコン', 'テレビ・家電品', 'オーディオ', 'ゲーム', 
                                     'スマートフォン', 'タブレット', '家電', 'PC', 'AV機器',
                                     'スマホ・タブレット']):
                            continue
                    
                    if not title:
                        continue
                    
                    # 価格を取得（親要素から探す）
                    price = '0'
                    parent = link.parent
                    if parent:
                        # 価格らしき数字を探す
                        price_text = parent.get_text()
                        price_matches = re.findall(r'(\d{1,3}(?:,\d{3})*)円', price_text)
                        if price_matches:
                            # 最も高い価格を選択（通常は商品価格）
                            prices = [int(p.replace(',', '')) for p in price_matches]
                            if prices:
                                price = str(max(prices))
                    
                    # 画像を取得
                    image_url = ''
                    img_elem = link.find('img') or (link.parent and link.parent.find('img'))
                    if img_elem:
                        src = img_elem.get('src', '') or img_elem.get('data-src', '') or img_elem.get('data-lazy', '')
                        if src and not src.startswith('data:'):
                            if src.startswith('//'):
                                image_url = f"https:{src}"
                            elif src.startswith('/'):
                                image_url = f"https://netmall.hardoff.co.jp{src}"
                            else:
                                image_url = src
                    
                    # 在庫状況を判定（価格がある場合は在庫ありと仮定）
                    stock = "In Stock" if price != '0' else "Unknown"
                    
                    result = {
                        'site': 'offmall',
                        'name': title,
                        'title': title,
                        'price': price,
                        'url': product_url,
                        'image_url': image_url,
                        'code': product_code,
                        'stock': stock
                    }
                    
                    results.append(result)
                    print(f"オフモール 商品追加: {title[:50]}... - {price}円 - 画像: {image_url[:50] if image_url else 'なし'}")
                    
                except Exception as e:
                    print(f"オフモール 商品解析エラー: {e}")
                    continue
            
            print(f"オフモール 結果数: {len(results)}")
            return results
            
        except Exception as e:
            print(f"オフモール エラー: {e}")
            return []
    
    
    def search_trefac(self, keyword: str, max_results: int = 5) -> List[Dict[str, Any]]:
        """トレファク検索 - 改善版"""
        try:
            print(f"トレファク検索: {keyword}")
            search_url = f"https://ec.treasure-f.com/search?word={quote_plus(keyword)}"
            # セッションに既にヘッダーが設定済みのため、追加ヘッダーなしでリクエスト
            response = self.session.get(search_url, timeout=15)
            
            if response.status_code != 200:
                print(f"トレファク エラー: {response.status_code}")
                return []
            
            soup = BeautifulSoup(response.content, 'html.parser')
            results = []
            
            # トレファク特有のセレクターで商品を探す
            selectors = [
                'li.pj-search_item',
                'a[href*="/item/"]',
                'div[class*="item"]',
                'div[class*="product"]',
                'div[class*="card"]',
                'article',
                'li[class*="item"]'
            ]
            
            items = []
            for selector in selectors:
                items = soup.select(selector)
                if items:
                    print(f"トレファク 商品発見: {len(items)}件 (セレクター: {selector})")
                    break
            
            if not items:
                print("トレファク 商品が見つかりませんでした")
                return []
            
            for item in items[:max_results]:
                try:
                    # 商品名を取得
                    title = '商品名なし'
                    title_selectors = ['h3', 'h2', 'h1', '[class*="title"]', '[class*="name"]', 'a']
                    for title_sel in title_selectors:
                        title_elem = item.select_one(title_sel)
                        if title_elem and title_elem.get_text(strip=True):
                            title_text = title_elem.get_text(strip=True)
                            if len(title_text) > 3:
                                title = title_text
                                break
                    
                    if title == '商品名なし':
                        continue
                    
                    # 価格を取得
                    price = '0'
                    price_selectors = [
                        '[class*="price"]', '[class*="Price"]', '[class*="cost"]', '[class*="Cost"]',
                        'span:contains("円")', 'div:contains("円")', 'p:contains("円")'
                    ]
                    for price_sel in price_selectors:
                        price_elem = item.select_one(price_sel)
                        if price_elem:
                            price_text = price_elem.get_text(strip=True)
                            price_match = re.search(r'([0-9,]+)', price_text.replace(',', ''))
                            if price_match:
                                price = price_match.group(1)
                                break
                    
                    # 商品URLを取得
                    product_url = ''
                    link_elem = item.find('a')
                    if link_elem:
                        href = link_elem.get('href', '')
                        if href:
                            if href.startswith('/'):
                                product_url = f"https://ec.treasure-f.com{href}"
                            else:
                                product_url = href
                    
                    # 画像を取得
                    image_url = ''
                    img_elem = item.find('img')
                    if img_elem:
                        src = img_elem.get('src', '') or img_elem.get('data-src', '')
                        if src and not src.startswith('data:'):
                            if src.startswith('//'):
                                image_url = f"https:{src}"
                            elif src.startswith('/'):
                                image_url = f"https://ec.treasure-f.com{src}"
                            else:
                                image_url = src
                    
                    # 在庫状況
                    stock = "In Stock" if price != '0' else "Unknown"
                    
                    result = {
                        'site': 'trefac',
                        'name': title,
                        'title': title,
                        'price': price,
                        'url': product_url,
                        'image_url': image_url,
                        'code': f'TREFAC_{len(results)+1}',
                        'stock': stock
                    }
                    
                    results.append(result)
                    print(f"トレファク 商品追加: {title[:50]}... - {price}円")
                    
                except Exception as e:
                    print(f"トレファク 商品解析エラー: {e}")
                    continue
            
            print(f"トレファク 結果数: {len(results)}")
            return results
            
        except Exception as e:
            print(f"トレファク エラー: {e}")
            return []
    
    
    
    def search_rakuma(self, keyword: str, max_results: int = 10) -> List[Dict[str, Any]]:
        """ラクマ検索 - 実際のスクレイピング"""
        try:
            print(f"🔍 ラクマ検索開始: {keyword}")
            print(f"🔍 ラクマ検索関数が呼び出されました")
            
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
                'Cache-Control': 'max-age=0',
                'Referer': 'https://fril.jp/',
                'Origin': 'https://fril.jp'
            }
            
            # ラクマの検索URLを修正（複数のパターンを試す）
            search_urls = [
                f"https://fril.jp/s?query={quote_plus(keyword)}",
                f"https://fril.jp/search?query={quote_plus(keyword)}",
                f"https://fril.jp/?query={quote_plus(keyword)}"
            ]
            
            response = None
            for search_url in search_urls:
                try:
                    print(f"ラクマ 検索URL試行: {search_url}")
                    response = self.session.get(search_url, headers=headers, timeout=30)
                    if response.status_code == 200:
                        print(f"ラクマ レスポンス成功: {response.status_code}")
                        break
                    else:
                        print(f"ラクマ HTTPエラー: {response.status_code}")
                except Exception as e:
                    print(f"ラクマ URL試行エラー: {e}")
                    continue
            
            if not response or response.status_code != 200:
                print("ラクマ すべてのURLでエラーが発生しました")
                return []
            
            soup = BeautifulSoup(response.content, 'html.parser')
            results = []
            added_urls = set()  # 重複チェック用
            
            # 商品アイテムを取得（複数のセレクターを試す）
            items = []
            selectors = [
                'a[href*="/items/"]',  # 商品リンクを優先
                'div[class*="item"]',
                'div[class*="product"]',
                'div[class*="card"]',
                'article[class*="item"]',
                'li[class*="item"]'
            ]
            
            for selector in selectors:
                items = soup.select(selector)
                if items:
                    print(f"ラクマ 商品発見: {len(items)}件 (セレクター: {selector})")
                    break
            
            if not items:
                print("ラクマ 商品が見つかりませんでした")
                return []
            
            for item in items:
                # 最大10件に達したら検索を終了
                if len(results) >= 10:
                    print("ラクマ 最大件数(10件)に達したため検索を終了")
                    break
                    
                try:
                    # 商品名を取得
                    title = '商品名なし'
                    title_selectors = ['h3', 'h2', 'h1', '[class*="title"]', '[class*="name"]', 'a']
                    for title_sel in title_selectors:
                        title_elem = item.select_one(title_sel)
                        if title_elem and title_elem.get_text(strip=True):
                            title = title_elem.get_text(strip=True)
                            break
                    
                    if title == '商品名なし':
                        continue
                    
                    # おすすめ、カテゴリー、ソートなどの非商品アイテムを除外
                    exclude_keywords = [
                        'おすすめ', 'カテゴリー', 'ソート', '並び順', '順', '新着', '人気', '価格',
                        'recommended', 'category', 'sort', 'order', 'new', 'popular', 'price',
                        '商品一覧', '一覧', 'リスト', '検索結果', '結果', '約', '件中', '件',
                        'グリッド表示', 'リスト表示', '販売中のみ', 'すべて', '新品', '中古', '値下げ',
                        'ブランド', 'ブランド一覧', '注目ブランド', 'コンテンツ', 'ガイド', 'ラクマについて',
                        '楽天', 'グループサービス', 'サービス一覧', 'アプリ一覧', 'ページの上へ戻る',
                        'フリマアプリ', 'ログイン', '会員登録', 'カテゴリから探す', 'ブランドから探す',
                        '人気ブランド', '商品の価格で絞り込み', 'カラーで絞り込み', '出品してみませんか',
                        '買取よりも高値で売れる', '売れ筋価格をチェック', '注目ブランド一覧',
                        'すべてのブランドを見る', '会社概要', 'プライバシーポリシー', '利用規約',
                        '特定商取引法', '古物営業法', '外部送信について', 'サステナビリティ',
                        '安心・安全', '権利侵害', '商標権', 'ラクマ公式ショップ', 'お問い合わせ',
                        '楽天市場', 'サービス一覧', 'アプリ一覧', 'ページの上へ戻る'
                    ]
                    
                    title_lower = title.lower()
                    if any(keyword in title_lower for keyword in exclude_keywords):
                        print(f"ラクマ 非商品アイテムをスキップ: {title}")
                        continue
                    
                    # 価格を取得
                    price = '0'
                    try:
                        # まず商品アイテム全体のテキストから価格を抽出
                        item_text = item.get_text(strip=True)
                        print(f"ラクマ 商品{len(results)+1} アイテムテキスト: '{item_text[:100]}...'")
                        
                        # ¥マークと円マークの両方に対応（価格の妥当性チェック付き）
                        price_match = re.search(r'¥\s*([\d,]+)', item_text) or re.search(r'([\d,]+)円', item_text)
                        if price_match:
                            raw_price = price_match.group(1).replace(',', '')
                            # 価格の妥当性チェック（1円〜1000万円の範囲）
                            if raw_price.isdigit() and 1 <= int(raw_price) <= 10000000:
                                price = raw_price
                                print(f"ラクマ アイテムテキストから価格取得成功: {price}円")
                            else:
                                print(f"ラクマ 異常な価格値をスキップ: {raw_price}円")
                        else:
                            print(f"ラクマ アイテムテキストから価格が見つからない")
                            # CSSセレクターで価格要素を探す
                            price_selectors = [
                                '[class*="price"]', '[class*="Price"]', '[class*="cost"]', '[class*="Cost"]',
                                '.price', '.cost', '.yen', '[data-testid*="price"]'
                            ]
                            
                            print(f"ラクマ 商品{len(results)+1} CSSセレクターで価格要素を検索中...")
                            for price_sel in price_selectors:
                                try:
                                    price_elems = item.select(price_sel)
                                    print(f"ラクマ セレクター '{price_sel}' で {len(price_elems)}件の要素発見")
                                    for price_elem in price_elems:
                                        if price_elem:
                                            price_text = price_elem.get_text(strip=True)
                                            print(f"ラクマ 価格要素テキスト: '{price_text}'")
                                            # ¥マークと円マークの両方に対応（価格の妥当性チェック付き）
                                            price_match = re.search(r'¥\s*([\d,]+)', price_text) or re.search(r'([\d,]+)円', price_text)
                                            if price_match:
                                                raw_price = price_match.group(1).replace(',', '')
                                                # 価格の妥当性チェック（1円〜1000万円の範囲）
                                                if raw_price.isdigit() and 1 <= int(raw_price) <= 10000000:
                                                    price = raw_price
                                                    print(f"ラクマ CSSセレクターから価格取得成功: {price}円 (セレクター: {price_sel})")
                                                    break
                                                else:
                                                    print(f"ラクマ CSSセレクターで異常な価格値をスキップ: {raw_price}円")
                                    if price != '0':
                                        break
                                except Exception as selector_error:
                                    print(f"ラクマ セレクター '{price_sel}' エラー: {selector_error}")
                                    continue
                    except Exception as e:
                        print(f"ラクマ 価格取得エラー: {e}")
                    
                    # 商品URLを取得
                    product_url = ''
                    link_elem = item.find('a')
                    if link_elem:
                        href = link_elem.get('href', '')
                        if href:
                            # ブランドページ、カテゴリページ、その他の非商品ページを除外
                            exclude_url_patterns = [
                                '/brand/', '/category/', '/guide/', '/about/', '/contact/',
                                '/privacy/', '/terms/', '/help/', '/support/', '/login/',
                                '/register/', '/ranking/', '/featured/', '/campaign/',
                                '/plus/', '/shop/', '/app/', '/rakuten/'
                            ]
                            
                            href_lower = href.lower()
                            if any(pattern in href_lower for pattern in exclude_url_patterns):
                                print(f"ラクマ 非商品URLをスキップ: {href}")
                                continue
                            
                            if href.startswith('/'):
                                product_url = f"https://fril.jp{href}"
                            else:
                                product_url = href
                    
                    # 商品ページのURLパターンをチェック（ラクマの新しいURL形式に対応）
                    if product_url:
                        # 重複チェック
                        if product_url in added_urls:
                            print(f"ラクマ 重複商品をスキップ: {product_url}")
                            continue
                        
                        # ラクマの商品URLパターンをチェック
                        # 新しい形式: https://item.fril.jp/[hash]
                        # 古い形式: https://fril.jp/items/[id]
                        if not (re.search(r'/items/[^/]+/?$', product_url) or 
                                re.search(r'item\.fril\.jp/[a-f0-9]+', product_url)):
                            print(f"ラクマ 商品ページでないURLをスキップ: {product_url}")
                            continue
                    
                    # 商品コードを取得
                    product_code = ''
                    if product_url:
                        # 新しい形式: https://item.fril.jp/[hash]
                        code_match = re.search(r'item\.fril\.jp/([a-f0-9]+)', product_url)
                        if code_match:
                            product_code = f"RAKUMA_{code_match.group(1)}"
                        else:
                            # 古い形式: https://fril.jp/items/[id]
                            code_match = re.search(r'/items/([^/?]+)', product_url)
                            if code_match:
                                product_code = f"RAKUMA_{code_match.group(1)}"
                    
                    # 画像を取得（改善版）
                    image_url = ''
                    try:
                        # より多くの画像セレクターを試す
                        img_selectors = [
                            'img[src*="item"]',  # 商品画像を優先
                            'img[src*="photo"]',
                            'img[src*="image"]',
                            'img[class*="item"]',
                            'img[class*="product"]',
                            'img[class*="photo"]',
                            'img[class*="image"]',
                            'img[class*="picture"]',
                            'img[data-src*="item"]',
                            'img[data-original*="item"]',
                            'img',  # 最後に汎用imgタグ
                            '[class*="image"] img',
                            '[class*="photo"] img',
                            '[class*="picture"] img'
                        ]
                        
                        for img_sel in img_selectors:
                            img_elements = item.select(img_sel)
                            for img_elem in img_elements:
                                if img_elem:
                                    # 複数の属性をチェック（優先順位付き）
                                    for attr in ['src', 'data-src', 'data-original', 'data-lazy', 'data-lazy-src']:
                                        src = img_elem.get(attr, '')
                                        if src and not src.startswith('data:') and not src.startswith('javascript:'):
                                            # 除外する画像パターン
                                            exclude_patterns = [
                                                'dummy', 'placeholder', 'loading', 'spacer',
                                                'icon', 'logo', 'banner', 'ad', 'advertisement',
                                                'avatar', 'profile', 'user', 'member'
                                            ]
                                            
                                            src_lower = src.lower()
                                            if any(pattern in src_lower for pattern in exclude_patterns):
                                                continue
                                            
                                            # URLを正規化
                                            if src.startswith('//'):
                                                image_url = f"https:{src}"
                                            elif src.startswith('/'):
                                                image_url = f"https://fril.jp{src}"
                                            else:
                                                image_url = src
                                            
                                            # 画像URLの妥当性チェック
                                            if (image_url and 
                                                ('fril.jp' in image_url or 'rakuma' in image_url) and
                                                any(ext in image_url.lower() for ext in ['.jpg', '.jpeg', '.png', '.webp', '.gif'])):
                                                print(f"ラクマ 商品{len(results)+1} 画像URL取得成功: {image_url[:100]}...")
                                                break
                                            else:
                                                image_url = ''  # 無効なURLはリセット
                                    if image_url:
                                        break
                            if image_url:
                                break
                        
                        if not image_url:
                            print(f"ラクマ 商品{len(results)+1} 画像URL取得失敗")
                    except Exception as e:
                        print(f"ラクマ 画像取得エラー: {e}")
                    
                    # 在庫状況を取得
                    stock = "In Stock"
                    item_text = item.get_text().lower()
                    if 'sold' in item_text or '売り切れ' in item_text or '完売' in item_text:
                        stock = "Sold Out"
                    
                    result = {
                        'site': 'rakuma',
                        'name': title,
                        'title': title,
                        'price': price,
                        'url': product_url,
                        'image_url': image_url,
                        'images': [image_url] if image_url else [],
                        'code': product_code,
                        'stock': stock
                    }
                    
                    # 最大10件に制限
                    if len(results) < 10:
                        results.append(result)
                        added_urls.add(product_url)  # 重複チェック用セットに追加
                        print(f"ラクマ 商品追加: {title[:50]}... - {price}円")
                    else:
                        print(f"ラクマ 最大件数に達したためスキップ: {title[:50]}...")
                    
                except Exception as e:
                    print(f"ラクマ 商品解析エラー: {e}")
                    continue
            
            print(f"ラクマ 結果数: {len(results)}")
            return results
            
        except Exception as e:
            print(f"ラクマ エラー: {e}")
            return []
    
    
    def search_yahoo_auction(self, keyword: str, max_results: int = 10) -> List[Dict[str, Any]]:
        """Yahoo!オークション検索"""
        try:
            search_url = f"https://auctions.yahoo.co.jp/search/search?auccat=&tab_ex=commerce&ei=utf-8&aq=-1&oq=&sc_i=&exflg=1&p={quote_plus(keyword)}"
            response = self.session.get(search_url, timeout=10)
            
            if response.status_code != 200:
                return []
            
            soup = BeautifulSoup(response.content, 'html.parser')
            results = []
            
            # 商品アイテムを取得
            items = soup.find_all('li', class_='Product')[:max_results]
            
            for item in items:
                try:
                    # 商品名
                    title_elem = item.find('h3', class_='Product__title')
                    if not title_elem:
                        title_elem = item.find('h3')
                    if not title_elem:
                        title_elem = item.find('a')
                    title = title_elem.get_text(strip=True) if title_elem else '商品名なし'
                    
                    # 価格
                    price_elem = item.find('span', class_='Product__priceValue')
                    if not price_elem:
                        price_elem = item.find('span', class_='price')
                    if not price_elem:
                        price_elem = item.find('span', class_='yen')
                    price_text = price_elem.get_text(strip=True) if price_elem else '0'
                    price = self._extract_price(price_text)
                    
                    # 画像
                    img_elem = item.find('img')
                    image_url = img_elem.get('src', '') if img_elem else ''
                    
                    # 商品URL
                    link_elem = item.find('a')
                    product_url = link_elem.get('href', '') if link_elem else ''
                    
                    # data-auction-idからURLを構築（より確実）
                    if not product_url or product_url == '#dummy':
                        auction_id = link_elem.get('data-auction-id', '') if link_elem else ''
                        if auction_id:
                            product_url = f'https://auctions.yahoo.co.jp/jp/auction/{auction_id}'
                    
                    # 相対URLを絶対URLに変換
                    if product_url and product_url.startswith('/'):
                        product_url = 'https://auctions.yahoo.co.jp' + product_url
                    
                    # 商品コード（Yahooオークション商品ID）
                    code = 'N/A'
                    if '/auction/' in product_url:
                        code_match = re.search(r'/auction/([^/]+)', product_url)
                        if code_match:
                            code = code_match.group(1)
                    
                    # 在庫状況（オークションは基本的に在庫あり）
                    stock = 'In Stock'
                    stock_elem = item.find('span', string=re.compile(r'終了|終了済み|売り切れ|SOLD OUT', re.I))
                    if stock_elem:
                        stock_text = stock_elem.get_text(strip=True)
                        if '終了' in stock_text or '売り切れ' in stock_text or 'SOLD OUT' in stock_text:
                            stock = 'Sold Out'
                    
                    results.append({
                        'site': 'yahoo_auction',
                        'name': title,
                        'title': title,
                        'price': price,
                        'stock': stock,
                        'url': product_url,
                        'image_url': image_url,
                        'code': code
                    })
                    
                except Exception as e:
                    continue
            
            return results
            
        except Exception as e:
            return []
    
    
    
    
    
    
    
    def search_sofmap(self, keyword: str, max_results: int = 10) -> List[Dict[str, Any]]:
        """ソフマップ検索 - 修正版"""
        try:
            print(f"🔍 Sofmap検索開始: {keyword}")
            
            # 機械系商品検索URL（メインサイトのみ）
            search_urls = [
                # メインサイト - 機械系商品検索
                f"https://www.sofmap.com/product_list_parts.aspx?product_type=NEW&keyword={quote_plus(keyword)}",
                f"https://www.sofmap.com/product_list_parts.aspx?product_type=USED&keyword={quote_plus(keyword)}",
                f"https://www.sofmap.com/product_list_parts.aspx?keyword={quote_plus(keyword)}",
                f"https://www.sofmap.com/search_result.aspx?keyword={quote_plus(keyword)}",
            ]
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'ja-JP,ja;q=0.9,en;q=0.8',
                'Accept-Encoding': 'gzip, deflate, br',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
                'Cache-Control': 'no-cache',
                'Pragma': 'no-cache',
                'Referer': 'https://www.sofmap.com/',
                'Sec-Fetch-Dest': 'document',
                'Sec-Fetch-Mode': 'navigate',
                'Sec-Fetch-Site': 'same-origin',
                'Sec-Fetch-User': '?1',
                'DNT': '1'
            }
            
            # 各URLを試す
            for search_url in search_urls:
                try:
                    print(f"📍 Sofmap検索URL: {search_url}")
                    response = self.session.get(search_url, headers=headers, timeout=15)
                    print(f"📊 Sofmapレスポンス: {response.status_code}")
                    
                    if response.status_code != 200:
                        print(f"❌ Sofmap検索エラー: HTTP {response.status_code}")
                        continue
                    
                    # 文字エンコーディングを明示的に指定
                    response.encoding = 'utf-8'
                    soup = BeautifulSoup(response.content, 'html.parser')
                    
                    # "該当商品がありませんでした"をチェック
                    no_results = soup.find('span', class_='span_redpart')
                    if no_results and '該当商品がありませんでした' in no_results.text:
                        print("❌ 該当商品なし")
                        continue
                    
                    results = []
                    items = []
                    
                    # 商品リストを探す（機械系のみ）
                    item_selectors = [
                        # メインサイト（機械系）用のセレクター
                        'ul.product_list li',  # 最優先（メインサイトで動作確認済み）
                        'ul#change_style_list li',
                        'div.item',
                        'div.product-item',
                        'div.goods-item',
                        'li.item',
                        'div[class*="item"]',
                        'div[class*="product"]',
                        'div[class*="goods"]',
                        'section[class*="item"]',
                        'article[class*="item"]',
                        'tr[class*="item"]',
                        'td[class*="item"]',
                        'ul[class*="list"] li',
                        'div[class*="list"]',
                        'table tr',
                        'tbody tr',
                        # 商品リンクを直接探す
                        'a[href*="/product/"]',
                        'a[href*="/item/"]'
                    ]
                    
                    for selector in item_selectors:
                        items = soup.select(selector)
                        if items and len(items) > 0:
                            print(f"✅ Sofmap商品アイテム発見: {selector} - {len(items)}件")
                            break
                    
                    # 商品リストが見つからない場合は、商品リンクを探す
                    if not items:
                        print("🔍 商品リストが見つからない - 商品リンクを探索")
                        product_links = soup.find_all('a', href=True)
                        items = []
                        for link in product_links:
                            href = link.get('href', '')
                            if href and ('/product/' in href or '/item/' in href or 'product_detail' in href or 
                                       '/figure/' in href or '/anime/' in href or '/hobby/' in href):
                                items.append(link)
                        print(f"🔗 Sofmap商品リンク発見: {len(items)}件")
                    
                    # 商品が見つかった場合のみ処理を続行
                    if items:
                        print(f"📦 商品処理開始: {len(items)}件")
                        
                        # 最大件数まで処理
                        for i, item in enumerate(items[:max_results]):
                            try:
                                # 商品名を取得（機械系のみ）
                                title = '商品名なし'
                                
                                # まず商品リンクから商品名を取得
                                if item.name == 'a':
                                    title = item.get_text(strip=True) or item.get('title', '') or item.get('alt', '')
                                else:
                                    # 商品リンクを含む要素から商品名を取得
                                    link_elem = item.find('a', href=True)
                                    if link_elem:
                                        href = link_elem.get('href', '')
                                        if '/product/' in href or '/item/' in href:
                                            title = link_elem.get_text(strip=True) or link_elem.get('title', '') or link_elem.get('alt', '')
                                
                                # 商品名が取得できない場合は、一般的なセレクターを試す
                                if not title or title == '商品名なし' or len(title) < 3:
                                    title_selectors = [
                                        'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
                                        '.item_name', '.product_name', '.goods_name', '.name',
                                        'a[title]', 'img[alt]',
                                        'span[class*="name"]', 'div[class*="name"]',
                                        'p[class*="name"]', 'dt[class*="name"]',
                                        'a.product_name', 'span.product_name',
                                        # メインサイト特有のセレクター
                                        'a[href*="/product/"]', 'a[href*="/item/"]',
                                        'td a', 'tr a', 'table a'
                                    ]
                                    
                                    for selector in title_selectors:
                                        title_elem = item.select_one(selector)
                                        if title_elem:
                                            title = title_elem.get_text(strip=True) or title_elem.get('title', '') or title_elem.get('alt', '')
                                            if title and title != '商品名なし' and len(title) > 3:
                                                break
                                
                                # 商品名が取得できない場合は、要素全体のテキストから抽出
                                if not title or title == '商品名なし' or len(title) < 3:
                                    full_text = item.get_text(strip=True)
                                    if full_text and len(full_text) > 10:
                                        # 最初の50文字を商品名として使用
                                        title = full_text[:50]
                                
                                # 価格を取得（Sofmapの構造に最適化）
                                price = 0
                                price_selectors = [
                                    '.price', '.cost', '.yen', '.value',
                                    'span[class*="price"]', 'div[class*="price"]',
                                    'p[class*="price"]', 'dt[class*="price"]',
                                    'span:contains("円")', 'span:contains("¥")',
                                    'span:contains("税込")', 'span:contains("税抜")',
                                    'span:contains("価格")', 'div:contains("価格")'
                                ]
                                
                                for selector in price_selectors:
                                    price_elem = item.select_one(selector)
                                    if price_elem:
                                        price_text = price_elem.get_text(strip=True)
                                        price = self._extract_price(price_text)
                                        if price > 0:
                                            break
                                
                                # 価格が見つからない場合は、要素全体から価格を探す
                                if price == 0:
                                    full_text = item.get_text(strip=True)
                                    price = self._extract_price(full_text)
                                
                                # 画像URLを取得
                                image_url = ''
                                img_elem = item.find('img')
                                if img_elem:
                                    image_url = img_elem.get('src', '') or img_elem.get('data-src', '') or img_elem.get('data-original', '')
                                    if image_url and not image_url.startswith('http'):
                                        if image_url.startswith('/'):
                                            # アキバ☆ソフマップかメインサイトかを判定
                                            if 'a.sofmap.com' in search_url:
                                                image_url = 'https://a.sofmap.com' + image_url
                                            else:
                                                image_url = 'https://www.sofmap.com' + image_url
                                        else:
                                            # アキバ☆ソフマップかメインサイトかを判定
                                            if 'a.sofmap.com' in search_url:
                                                image_url = 'https://a.sofmap.com/' + image_url
                                            else:
                                                image_url = 'https://www.sofmap.com/' + image_url
                                
                                # 商品URLを取得
                                product_url = ''
                                if item.name == 'a':
                                    href = item.get('href', '')
                                else:
                                    link_elem = item.find('a')
                                    href = link_elem.get('href', '') if link_elem else ''
                                
                                if href:
                                    if href.startswith('/'):
                                        # アキバ☆ソフマップかメインサイトかを判定
                                        if 'a.sofmap.com' in search_url:
                                            product_url = 'https://a.sofmap.com' + href
                                        else:
                                            product_url = 'https://www.sofmap.com' + href
                                    elif href.startswith('http'):
                                        product_url = href
                                    else:
                                        # アキバ☆ソフマップかメインサイトかを判定
                                        if 'a.sofmap.com' in search_url:
                                            product_url = 'https://a.sofmap.com/' + href
                                        else:
                                            product_url = 'https://www.sofmap.com/' + href
                                
                                # 在庫状況
                                stock = 'In Stock' if price > 0 else 'Out of Stock'
                                
                                # 検索キーワードとの関連性をチェック（緩和版）
                                print(f"    🔍 関連性チェック: '{keyword}' vs '{title[:50]}...'")
                                is_relevant = self._check_keyword_relevance(keyword, title)
                                
                                # デバッグ: 関連性チェック結果を表示
                                if is_relevant:
                                    print(f"    ✅ 関連性あり - 商品を追加します")
                                else:
                                    print(f"    ❌ 関連性なし - 商品を除外します")
                                    # 関連性チェックで除外された商品の詳細を表示
                                    if title and title != '商品名なし':
                                        print(f"  ❌ 関連性なしで除外: {title[:50]}... (キーワード: '{keyword}')")
                                
                                # 有効な商品情報があり、検索キーワードと関連性がある場合のみ追加
                                if title and title != '商品名なし' and len(title) > 3 and is_relevant:
                                    results.append({
                                        'site': 'sofmap',
                                        'name': title,
                                        'title': title,
                                        'price': price,
                                        'stock': stock,
                                        'url': product_url,
                                        'image_url': image_url,
                                        'code': 'N/A'
                                    })
                                    print(f"  ✅ 商品追加: {title[:30]}... - {price}円")
                                elif title and title != '商品名なし' and len(title) > 3:
                                    print(f"  ❌ 関連性なしで除外: {title[:30]}... (キーワード: '{keyword}')")
                                
                            except Exception as e:
                                print(f"  ❌ 商品処理エラー: {e}")
                                continue
                        
                        # 商品が見つかった場合は結果を返す
                        if results:
                            print(f"🎉 Sofmap検索成功: {len(results)}件の商品を取得")
                            return results
                        else:
                            print("⚠️ 商品は見つかったが、有効な情報が抽出できませんでした")
                    else:
                        print("❌ 商品が見つかりませんでした")
                        
                except Exception as e:
                    print(f"❌ URL試行エラー: {e}")
                    continue
            
            print("❌ 全てのURLで商品が見つかりませんでした")
            return []
            
        except Exception as e:
            print(f"❌ Sofmap検索全体エラー: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def search_bigcamera(self, keyword: str, max_results: int = 10) -> List[Dict[str, Any]]:
        """ビックカメラ検索 - 完全版"""
        try:
            print(f"🔍 ビックカメラ検索開始: {keyword}")
            
            # ビックカメラの検索URL
            search_url = f"https://www.biccamera.com/bc/search?q={quote_plus(keyword)}"
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'ja-JP,ja;q=0.9,en;q=0.8',
                'Accept-Encoding': 'gzip, deflate, br',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
                'Cache-Control': 'no-cache',
                'Pragma': 'no-cache',
                'Referer': 'https://www.biccamera.com/',
            }
            
            response = self.session.get(search_url, headers=headers, timeout=15)
            print(f"📊 ビックカメラレスポンス: {response.status_code}")
            
            if response.status_code != 200:
                return []
            
            response.encoding = 'utf-8'
            soup = BeautifulSoup(response.content, 'html.parser')
            
            results = []
            
            # ビックカメラの商品アイテムを探す
            items = soup.select('div.prod_box')
            
            if not items:
                # 代替セレクターを試す
                item_selectors = [
                    'div[class*="prod_box"]',
                    'div[class*="item"]',
                    'div[class*="product"]',
                    'li[class*="item"]',
                    'li[class*="product"]',
                    'div[class*="card"]',
                    'ul li'
                ]
                
                for selector in item_selectors:
                    items = soup.select(selector)
                    if items and len(items) > 0:
                        print(f"✅ ビックカメラ商品アイテム発見: {selector} - {len(items)}件")
                        break
            
            if not items:
                print("❌ ビックカメラ: 商品アイテムが見つかりません")
                return []
            
            # 最大件数まで処理
            for i, item in enumerate(items[:max_results]):
                try:
                    # 商品名を取得（ビックカメラ専用）
                    title = '商品名なし'
                    
                    # ビックカメラの商品名セレクター
                    title_elem = item.select_one('.cssopa')
                    if title_elem:
                        title = title_elem.get_text(strip=True)
                    else:
                        # 代替セレクター
                        title_selectors = [
                            'a[class*="cssopa"]',
                            'span[class*="cssopa"]',
                            'div[class*="cssopa"]',
                            'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
                            'a[title]', 'img[alt]',
                            'span[class*="name"]', 'div[class*="name"]',
                            'a[class*="name"]', 'span[class*="title"]',
                            'div[class*="title"]'
                        ]
                        
                        for selector in title_selectors:
                            title_elem = item.select_one(selector)
                            if title_elem:
                                title = title_elem.get_text(strip=True) or title_elem.get('title', '') or title_elem.get('alt', '')
                                if title and title != '商品名なし' and len(title) > 3:
                                    break
                    
                    # 商品名が取得できない場合は、要素全体のテキストから抽出
                    if not title or title == '商品名なし' or len(title) < 3:
                        full_text = item.get_text(strip=True)
                        if full_text and len(full_text) > 10:
                            title = full_text[:50]
                    
                    # 価格を取得（ビックカメラ専用）
                    price = 0
                    
                    # ビックカメラの価格セレクター
                    price_elem = item.select_one('.bcs_price')
                    if price_elem:
                        price_text = price_elem.get_text(strip=True)
                        price = self._extract_price(price_text)
                    else:
                        # 代替セレクター
                        price_selectors = [
                            'span[class*="bcs_price"]',
                            'div[class*="bcs_price"]',
                            'span[class*="price"]', 'div[class*="price"]',
                            'span:contains("円")', 'span:contains("¥")',
                            'span:contains("税込")', 'span:contains("税抜")'
                        ]
                        
                        for selector in price_selectors:
                            price_elem = item.select_one(selector)
                            if price_elem:
                                price_text = price_elem.get_text(strip=True)
                                price = self._extract_price(price_text)
                                if price > 0:
                                    break
                    
                    # 価格が見つからない場合は、要素全体から価格を探す
                    if price == 0:
                        full_text = item.get_text(strip=True)
                        price = self._extract_price(full_text)
                    
                    # 画像URLを取得
                    image_url = ''
                    img_elem = item.find('img')
                    if img_elem:
                        image_url = img_elem.get('src', '') or img_elem.get('data-src', '') or img_elem.get('data-original', '')
                        if image_url and not image_url.startswith('http'):
                            if image_url.startswith('/'):
                                image_url = 'https://www.biccamera.com' + image_url
                            else:
                                image_url = 'https://www.biccamera.com/' + image_url
                    
                    # 商品URLを取得
                    product_url = ''
                    link_elem = item.find('a')
                    if link_elem:
                        href = link_elem.get('href', '')
                        if href:
                            if href.startswith('/'):
                                product_url = 'https://www.biccamera.com' + href
                            elif href.startswith('http'):
                                product_url = href
                            else:
                                product_url = 'https://www.biccamera.com/' + href
                    
                    # 在庫状況
                    stock = 'In Stock'
                    stock_selectors = [
                        'span[class*="stock"]', 'div[class*="stock"]',
                        'span:contains("在庫")', 'div:contains("在庫")',
                        'span:contains("売り切れ")', 'div:contains("売り切れ")'
                    ]
                    
                    for selector in stock_selectors:
                        stock_elem = item.select_one(selector)
                        if stock_elem:
                            stock_text = stock_elem.get_text(strip=True)
                            if '売り切れ' in stock_text or '在庫なし' in stock_text:
                                stock = 'Out of Stock'
                                break
                    
                    # 商品コードを取得
                    code = 'N/A'
                    code_selectors = [
                        'span[class*="code"]', 'div[class*="code"]',
                        'span[class*="model"]', 'div[class*="model"]',
                        'span[class*="sku"]', 'div[class*="sku"]'
                    ]
                    
                    for selector in code_selectors:
                        code_elem = item.select_one(selector)
                        if code_elem:
                            code = code_elem.get_text(strip=True)
                            if code and code != 'N/A':
                                break
                    
                    if title and title != '商品名なし' and len(title) > 3:
                        results.append({
                            'site': 'bigcamera',
                            'name': title,
                            'title': title,
                            'price': price,
                            'stock': stock,
                            'url': product_url,
                            'image_url': image_url,
                            'code': code
                        })
                        
                except Exception as e:
                    print(f"❌ ビックカメラ商品処理エラー: {e}")
                    continue
            
            print(f"✅ ビックカメラ検索完了: {len(results)}件")
            return results
            
        except Exception as e:
            print(f"❌ ビックカメラ検索エラー: {e}")
            return []
    
    def _search_generic_electronics_store(self, keyword: str, site_name: str, base_url: str, max_results: int = 5) -> List[Dict[str, Any]]:
        """電化製品店舗の統一検索関数"""
        try:
            search_url = f"{base_url}/search?q={quote_plus(keyword)}"
            response = self.session.get(search_url, timeout=10)
            
            if response.status_code != 200:
                return []
            
            soup = BeautifulSoup(response.content, 'html.parser')
            results = []
            
            # 商品アイテムを取得
            items = soup.find_all('div', class_='item')[:max_results]
            
            for item in items:
                try:
                    # 商品名
                    title_elem = item.find('h3', class_='item_name')
                    title = title_elem.get_text(strip=True) if title_elem else '商品名なし'
                    
                    # 価格
                    price_elem = item.find('span', class_='price')
                    price_text = price_elem.get_text(strip=True) if price_elem else '0'
                    price = self._extract_price(price_text)
                    
                    # 画像
                    img_elem = item.find('img')
                    image_url = img_elem.get('src', '') if img_elem else ''
                    
                    # 商品URL
                    link_elem = item.find('a')
                    product_url = base_url + link_elem.get('href', '') if link_elem else ''
                    
                    # 在庫状況
                    stock = 'In Stock'
                    
                    results.append({
                        'site': site_name,
                        'name': title,
                        'title': title,
                        'price': price,
                        'stock': stock,
                        'url': product_url,
                        'image_url': image_url,
                        'code': 'N/A'
                    })
                    
                except Exception as e:
                    continue
            
            return results
            
        except Exception as e:
            return []
    
    def search_yodobashi(self, keyword: str, max_results: int = 10) -> List[Dict[str, Any]]:
        """ヨドバシカメラ検索 - 改善版"""
        try:
            print(f"🔍 ヨドバシ検索開始: {keyword}")
            
            # ヨドバシの検索URL
            search_url = f"https://www.yodobashi.com/search/?word={quote_plus(keyword)}"
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'ja-JP,ja;q=0.9,en;q=0.8',
                'Accept-Encoding': 'gzip, deflate, br',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
                'Cache-Control': 'no-cache',
                'Pragma': 'no-cache',
                'Referer': 'https://www.yodobashi.com/',
            }
            
            response = self.session.get(search_url, headers=headers, timeout=15)
            print(f"📊 ヨドバシレスポンス: {response.status_code}")
            
            if response.status_code != 200:
                return []
            
            response.encoding = 'utf-8'
            soup = BeautifulSoup(response.content, 'html.parser')
            
            results = []
            
            # 商品アイテムを探す（複数のセレクターを試す）
            item_selectors = [
                'div[class*="item"]',
                'div[class*="product"]',
                'div[class*="goods"]',
                'li[class*="item"]',
                'li[class*="product"]',
                'article[class*="item"]',
                'section[class*="item"]',
                'div[class*="card"]',
                'div[class*="list"]',
                'ul li',
                'div[class*="result"]',
                'div[class*="search"]',
                'div[class*="productList"]'
            ]
            
            items = []
            for selector in item_selectors:
                items = soup.select(selector)
                if items and len(items) > 0:
                    print(f"✅ ヨドバシ商品アイテム発見: {selector} - {len(items)}件")
                    break
            
            if not items:
                print("❌ ヨドバシ: 商品アイテムが見つかりません")
                return []
            
            # 最大件数まで処理
            for i, item in enumerate(items[:max_results]):
                try:
                    # 商品名を取得
                    title = '商品名なし'
                    title_selectors = [
                        'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
                        'a[title]', 'img[alt]',
                        'span[class*="name"]', 'div[class*="name"]',
                        'p[class*="name"]', 'dt[class*="name"]',
                        'a[class*="name"]', 'span[class*="title"]',
                        'div[class*="title"]', 'p[class*="title"]',
                        'h3[class*="item"]', 'h4[class*="item"]'
                    ]
                    
                    for selector in title_selectors:
                        title_elem = item.select_one(selector)
                        if title_elem:
                            title = title_elem.get_text(strip=True) or title_elem.get('title', '') or title_elem.get('alt', '')
                            if title and title != '商品名なし' and len(title) > 3:
                                break
                    
                    # 商品名が取得できない場合は、要素全体のテキストから抽出
                    if not title or title == '商品名なし' or len(title) < 3:
                        full_text = item.get_text(strip=True)
                        if full_text and len(full_text) > 10:
                            title = full_text[:50]
                    
                    # 価格を取得
                    price = 0
                    price_selectors = [
                        'span[class*="price"]', 'div[class*="price"]',
                        'p[class*="price"]', 'dt[class*="price"]',
                        'span:contains("円")', 'span:contains("¥")',
                        'span:contains("税込")', 'span:contains("税抜")',
                        'span:contains("価格")', 'div:contains("価格")'
                    ]
                    
                    for selector in price_selectors:
                        price_elem = item.select_one(selector)
                        if price_elem:
                            price_text = price_elem.get_text(strip=True)
                            price = self._extract_price(price_text)
                            if price > 0:
                                break
                    
                    # 価格が見つからない場合は、要素全体から価格を探す
                    if price == 0:
                        full_text = item.get_text(strip=True)
                        price = self._extract_price(full_text)
                    
                    # 画像URLを取得
                    image_url = ''
                    img_elem = item.find('img')
                    if img_elem:
                        image_url = img_elem.get('src', '') or img_elem.get('data-src', '') or img_elem.get('data-original', '')
                        if image_url and not image_url.startswith('http'):
                            if image_url.startswith('/'):
                                image_url = 'https://www.yodobashi.com' + image_url
                            else:
                                image_url = 'https://www.yodobashi.com/' + image_url
                    
                    # 商品URLを取得
                    product_url = ''
                    link_elem = item.find('a')
                    if link_elem:
                        href = link_elem.get('href', '')
                        if href:
                            if href.startswith('/'):
                                product_url = 'https://www.yodobashi.com' + href
                            elif href.startswith('http'):
                                product_url = href
                            else:
                                product_url = 'https://www.yodobashi.com/' + href
                    
                    # 在庫状況
                    stock = 'In Stock'
                    stock_selectors = [
                        'span[class*="stock"]', 'div[class*="stock"]',
                        'span:contains("在庫")', 'div:contains("在庫")',
                        'span:contains("売り切れ")', 'div:contains("売り切れ")'
                    ]
                    
                    for selector in stock_selectors:
                        stock_elem = item.select_one(selector)
                        if stock_elem:
                            stock_text = stock_elem.get_text(strip=True)
                            if '売り切れ' in stock_text or '在庫なし' in stock_text:
                                stock = 'Out of Stock'
                                break
                    
                    # 商品コードを取得
                    code = 'N/A'
                    code_selectors = [
                        'span[class*="code"]', 'div[class*="code"]',
                        'span[class*="model"]', 'div[class*="model"]',
                        'span[class*="sku"]', 'div[class*="sku"]'
                    ]
                    
                    for selector in code_selectors:
                        code_elem = item.select_one(selector)
                        if code_elem:
                            code = code_elem.get_text(strip=True)
                            if code and code != 'N/A':
                                break
                    
                    if title and title != '商品名なし' and len(title) > 3:
                        results.append({
                            'site': 'yodobashi',
                            'name': title,
                            'title': title,
                            'price': price,
                            'stock': stock,
                            'url': product_url,
                            'image_url': image_url,
                            'code': code
                        })
                        
                except Exception as e:
                    print(f"❌ ヨドバシ商品処理エラー: {e}")
                    continue
            
            print(f"✅ ヨドバシ検索完了: {len(results)}件")
            return results
            
        except Exception as e:
            print(f"❌ ヨドバシ検索エラー: {e}")
            return []
    
    def search_sony(self, keyword: str, max_results: int = 5) -> List[Dict[str, Any]]:
        """ソニーストア検索"""
        return self._search_generic_electronics_store(keyword, 'sony', 'https://www.sony.jp', max_results)
    
    def search_nojima(self, keyword: str, max_results: int = 10) -> List[Dict[str, Any]]:
        """ノジマ検索 - 改善版"""
        try:
            print(f"🔍 ノジマ検索開始: {keyword}")
            
            # ノジマの検索URL
            search_url = f"https://online.nojima.co.jp/search?keyword={quote_plus(keyword)}"
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'ja-JP,ja;q=0.9,en;q=0.8',
                'Accept-Encoding': 'gzip, deflate, br',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
                'Cache-Control': 'no-cache',
                'Pragma': 'no-cache',
                'Referer': 'https://online.nojima.co.jp/',
            }
            
            response = self.session.get(search_url, headers=headers, timeout=15)
            print(f"📊 ノジマレスポンス: {response.status_code}")
            
            if response.status_code != 200:
                return []
            
            response.encoding = 'utf-8'
            soup = BeautifulSoup(response.content, 'html.parser')
            
            results = []
            
            # 商品アイテムを探す（複数のセレクターを試す）
            item_selectors = [
                'div[class*="item"]',
                'div[class*="product"]',
                'div[class*="goods"]',
                'li[class*="item"]',
                'li[class*="product"]',
                'article[class*="item"]',
                'section[class*="item"]',
                'div[class*="card"]',
                'div[class*="list"]',
                'ul li',
                'div[class*="result"]'
            ]
            
            items = []
            for selector in item_selectors:
                items = soup.select(selector)
                if items and len(items) > 0:
                    print(f"✅ ノジマ商品アイテム発見: {selector} - {len(items)}件")
                    break
            
            if not items:
                print("❌ ノジマ: 商品アイテムが見つかりません")
                return []
            
            # 最大件数まで処理
            for i, item in enumerate(items[:max_results]):
                try:
                    # 商品名を取得
                    title = '商品名なし'
                    title_selectors = [
                        'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
                        'a[title]', 'img[alt]',
                        'span[class*="name"]', 'div[class*="name"]',
                        'p[class*="name"]', 'dt[class*="name"]',
                        'a[class*="name"]', 'span[class*="title"]',
                        'div[class*="title"]', 'p[class*="title"]'
                    ]
                    
                    for selector in title_selectors:
                        title_elem = item.select_one(selector)
                        if title_elem:
                            title = title_elem.get_text(strip=True) or title_elem.get('title', '') or title_elem.get('alt', '')
                            if title and title != '商品名なし' and len(title) > 3:
                                break
                    
                    # 商品名が取得できない場合は、要素全体のテキストから抽出
                    if not title or title == '商品名なし' or len(title) < 3:
                        full_text = item.get_text(strip=True)
                        if full_text and len(full_text) > 10:
                            title = full_text[:50]
                    
                    # 価格を取得
                    price = 0
                    price_selectors = [
                        'span[class*="price"]', 'div[class*="price"]',
                        'p[class*="price"]', 'dt[class*="price"]',
                        'span:contains("円")', 'span:contains("¥")',
                        'span:contains("税込")', 'span:contains("税抜")',
                        'span:contains("価格")', 'div:contains("価格")'
                    ]
                    
                    for selector in price_selectors:
                        price_elem = item.select_one(selector)
                        if price_elem:
                            price_text = price_elem.get_text(strip=True)
                            price = self._extract_price(price_text)
                            if price > 0:
                                break
                    
                    # 価格が見つからない場合は、要素全体から価格を探す
                    if price == 0:
                        full_text = item.get_text(strip=True)
                        price = self._extract_price(full_text)
                    
                    # 画像URLを取得
                    image_url = ''
                    img_elem = item.find('img')
                    if img_elem:
                        image_url = img_elem.get('src', '') or img_elem.get('data-src', '') or img_elem.get('data-original', '')
                        if image_url and not image_url.startswith('http'):
                            if image_url.startswith('/'):
                                image_url = 'https://online.nojima.co.jp' + image_url
                            else:
                                image_url = 'https://online.nojima.co.jp/' + image_url
                    
                    # 商品URLを取得
                    product_url = ''
                    link_elem = item.find('a')
                    if link_elem:
                        href = link_elem.get('href', '')
                        if href:
                            if href.startswith('/'):
                                product_url = 'https://online.nojima.co.jp' + href
                            elif href.startswith('http'):
                                product_url = href
                            else:
                                product_url = 'https://online.nojima.co.jp/' + href
                    
                    # 在庫状況
                    stock = 'In Stock'
                    stock_selectors = [
                        'span[class*="stock"]', 'div[class*="stock"]',
                        'span:contains("在庫")', 'div:contains("在庫")',
                        'span:contains("売り切れ")', 'div:contains("売り切れ")'
                    ]
                    
                    for selector in stock_selectors:
                        stock_elem = item.select_one(selector)
                        if stock_elem:
                            stock_text = stock_elem.get_text(strip=True)
                            if '売り切れ' in stock_text or '在庫なし' in stock_text:
                                stock = 'Out of Stock'
                                break
                    
                    # 商品コードを取得
                    code = 'N/A'
                    code_selectors = [
                        'span[class*="code"]', 'div[class*="code"]',
                        'span[class*="model"]', 'div[class*="model"]',
                        'span[class*="sku"]', 'div[class*="sku"]'
                    ]
                    
                    for selector in code_selectors:
                        code_elem = item.select_one(selector)
                        if code_elem:
                            code = code_elem.get_text(strip=True)
                            if code and code != 'N/A':
                                break
                    
                    if title and title != '商品名なし' and len(title) > 3:
                        results.append({
                            'site': 'nojima',
                            'name': title,
                            'title': title,
                            'price': price,
                            'stock': stock,
                            'url': product_url,
                            'image_url': image_url,
                            'code': code
                        })
                        
                except Exception as e:
                    print(f"❌ ノジマ商品処理エラー: {e}")
                    continue
            
            print(f"✅ ノジマ検索完了: {len(results)}件")
            return results
            
        except Exception as e:
            print(f"❌ ノジマ検索エラー: {e}")
            return []
    
    def search_kitamura(self, keyword: str, max_results: int = 5) -> List[Dict[str, Any]]:
        """キタムラ検索"""
        return self._search_generic_electronics_store(keyword, 'kitamura', 'https://www.kitamura.co.jp', max_results)
    
    def _extract_price(self, price_text: str) -> float:
        """価格テキストから数値を抽出"""
        if not price_text:
            return 0.0
        
        # 数字とカンマ、ドットのみを抽出
        price_match = re.search(r'[\$¥€£]?([\d,]+\.?\d*)', price_text.replace(',', ''))
        if price_match:
            try:
                return float(price_match.group(1))
            except ValueError:
                return 0.0
        return 0.0
    
    def search_digimart(self, keyword: str, max_results: int = 20) -> List[Dict[str, Any]]:
        """デジマート検索"""
        try:
            print(f"🔍 デジマート検索開始: {keyword}")
            
            # デジマートの検索URL
            search_url = f"https://www.digimart.net/search?keyword={quote_plus(keyword)}"
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'ja-JP,ja;q=0.9,en;q=0.8',
                'Accept-Encoding': 'gzip, deflate, br',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
                'Cache-Control': 'no-cache',
                'Pragma': 'no-cache',
                'Referer': 'https://www.digimart.net/',
            }
            
            response = self.session.get(search_url, headers=headers, timeout=15)
            print(f"📊 デジマートレスポンス: {response.status_code}")
            
            if response.status_code != 200:
                return []
            
            response.encoding = 'utf-8'
            soup = BeautifulSoup(response.content, 'html.parser')
            
            results = []
            items = []
            
            # 商品リストを探す
            item_selectors = [
                'div[class*="item"]',
                'div[class*="product"]',
                'div[class*="goods"]',
                'li[class*="item"]',
                'div[class*="list"]',
                'ul[class*="list"] li',
                'table tr',
                'tbody tr'
            ]
            
            for selector in item_selectors:
                items = soup.select(selector)
                if items and len(items) > 0:
                    print(f"✅ デジマート商品アイテム発見: {selector} - {len(items)}件")
                    break
            
            if items:
                print(f"📦 商品処理開始: {len(items)}件")
                
                for i, item in enumerate(items[:max_results]):
                    try:
                        # 商品名を取得
                        title = '商品名なし'
                        title_selectors = [
                            'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
                            '.item_name', '.product_name', '.goods_name', '.name',
                            'a[title]', 'img[alt]',
                            'span[class*="name"]', 'div[class*="name"]',
                            'p[class*="name"]', 'dt[class*="name"]',
                            'a.product_name', 'span.product_name',
                            'td a', 'tr a', 'table a'
                        ]
                        
                        for selector in title_selectors:
                            title_elem = item.select_one(selector)
                            if title_elem:
                                title = title_elem.get_text(strip=True) or title_elem.get('title', '') or title_elem.get('alt', '')
                                if title and title != '商品名なし' and len(title) > 3:
                                    break
                        
                        if not title or title == '商品名なし' or len(title) < 3:
                            full_text = item.get_text(strip=True)
                            if full_text and len(full_text) > 10:
                                title = full_text[:50]
                        
                        # 価格を取得
                        price = 0
                        price_selectors = [
                            '.price', '.cost', '.yen', '.value',
                            'span[class*="price"]', 'div[class*="price"]',
                            'p[class*="price"]', 'dt[class*="price"]',
                            'span:contains("円")', 'span:contains("¥")',
                            'span:contains("税込")', 'span:contains("税抜")',
                            'span:contains("価格")', 'div:contains("価格")'
                        ]
                        
                        for selector in price_selectors:
                            price_elem = item.select_one(selector)
                            if price_elem:
                                price_text = price_elem.get_text(strip=True)
                                price = self._extract_price(price_text)
                                if price > 0:
                                    break
                        
                        if price == 0:
                            full_text = item.get_text(strip=True)
                            price = self._extract_price(full_text)
                        
                        # 画像URLを取得
                        image_url = ''
                        img_elem = item.find('img')
                        if img_elem:
                            image_url = img_elem.get('src', '') or img_elem.get('data-src', '') or img_elem.get('data-original', '')
                            if image_url and not image_url.startswith('http'):
                                if image_url.startswith('/'):
                                    image_url = 'https://www.digimart.net' + image_url
                                else:
                                    image_url = 'https://www.digimart.net/' + image_url
                        
                        # 商品URLを取得
                        product_url = ''
                        if item.name == 'a':
                            href = item.get('href', '')
                        else:
                            link_elem = item.find('a')
                            href = link_elem.get('href', '') if link_elem else ''
                        
                        if href:
                            if href.startswith('/'):
                                product_url = 'https://www.digimart.net' + href
                            elif href.startswith('http'):
                                product_url = href
                            else:
                                product_url = 'https://www.digimart.net/' + href
                        
                        # 在庫状況
                        stock = 'In Stock' if price > 0 else 'Out of Stock'
                        
                        # 検索キーワードとの関連性をチェック
                        is_relevant = self._check_keyword_relevance(keyword, title)
                        
                        if title and title != '商品名なし' and len(title) > 3 and is_relevant:
                            results.append({
                                'site': 'digimart',
                                'name': title,
                                'title': title,
                                'price': price,
                                'stock': stock,
                                'url': product_url,
                                'image_url': image_url,
                                'code': 'N/A'
                            })
                            print(f"✅ デジマート商品追加: {title[:50]}... - {price}円")
                        
                    except Exception as e:
                        print(f"❌ デジマート商品処理エラー: {e}")
                        continue
            
            print(f"🎉 デジマート検索成功: {len(results)}件の商品を取得")
            return results
            
        except Exception as e:
            print(f"❌ デジマート検索全体エラー: {e}")
            return []
    
    def search_geo(self, keyword: str, max_results: int = 20) -> List[Dict[str, Any]]:
        """GEO検索"""
        try:
            print(f"🔍 GEO検索開始: {keyword}")
            
            # GEOの検索URL
            search_url = f"https://www.geo-online.co.jp/search?keyword={quote_plus(keyword)}"
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'ja-JP,ja;q=0.9,en;q=0.8',
                'Accept-Encoding': 'gzip, deflate, br',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
                'Cache-Control': 'no-cache',
                'Pragma': 'no-cache',
                'Referer': 'https://www.geo-online.co.jp/',
            }
            
            response = self.session.get(search_url, headers=headers, timeout=15)
            print(f"📊 GEOレスポンス: {response.status_code}")
            
            if response.status_code != 200:
                return []
            
            response.encoding = 'utf-8'
            soup = BeautifulSoup(response.content, 'html.parser')
            
            results = []
            items = []
            
            # 商品リストを探す
            item_selectors = [
                'div[class*="item"]',
                'div[class*="product"]',
                'div[class*="goods"]',
                'li[class*="item"]',
                'div[class*="list"]',
                'ul[class*="list"] li',
                'table tr',
                'tbody tr'
            ]
            
            for selector in item_selectors:
                items = soup.select(selector)
                if items and len(items) > 0:
                    print(f"✅ GEO商品アイテム発見: {selector} - {len(items)}件")
                    break
            
            if items:
                print(f"📦 商品処理開始: {len(items)}件")
                
                for i, item in enumerate(items[:max_results]):
                    try:
                        # 商品名を取得
                        title = '商品名なし'
                        title_selectors = [
                            'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
                            '.item_name', '.product_name', '.goods_name', '.name',
                            'a[title]', 'img[alt]',
                            'span[class*="name"]', 'div[class*="name"]',
                            'p[class*="name"]', 'dt[class*="name"]',
                            'a.product_name', 'span.product_name',
                            'td a', 'tr a', 'table a'
                        ]
                        
                        for selector in title_selectors:
                            title_elem = item.select_one(selector)
                            if title_elem:
                                title = title_elem.get_text(strip=True) or title_elem.get('title', '') or title_elem.get('alt', '')
                                if title and title != '商品名なし' and len(title) > 3:
                                    break
                        
                        if not title or title == '商品名なし' or len(title) < 3:
                            full_text = item.get_text(strip=True)
                            if full_text and len(full_text) > 10:
                                title = full_text[:50]
                        
                        # 価格を取得
                        price = 0
                        price_selectors = [
                            '.price', '.cost', '.yen', '.value',
                            'span[class*="price"]', 'div[class*="price"]',
                            'p[class*="price"]', 'dt[class*="price"]',
                            'span:contains("円")', 'span:contains("¥")',
                            'span:contains("税込")', 'span:contains("税抜")',
                            'span:contains("価格")', 'div:contains("価格")'
                        ]
                        
                        for selector in price_selectors:
                            price_elem = item.select_one(selector)
                            if price_elem:
                                price_text = price_elem.get_text(strip=True)
                                price = self._extract_price(price_text)
                                if price > 0:
                                    break
                        
                        if price == 0:
                            full_text = item.get_text(strip=True)
                            price = self._extract_price(full_text)
                        
                        # 画像URLを取得
                        image_url = ''
                        img_elem = item.find('img')
                        if img_elem:
                            image_url = img_elem.get('src', '') or img_elem.get('data-src', '') or img_elem.get('data-original', '')
                            if image_url and not image_url.startswith('http'):
                                if image_url.startswith('/'):
                                    image_url = 'https://www.geo-online.co.jp' + image_url
                                else:
                                    image_url = 'https://www.geo-online.co.jp/' + image_url
                        
                        # 商品URLを取得
                        product_url = ''
                        if item.name == 'a':
                            href = item.get('href', '')
                        else:
                            link_elem = item.find('a')
                            href = link_elem.get('href', '') if link_elem else ''
                        
                        if href:
                            if href.startswith('/'):
                                product_url = 'https://www.geo-online.co.jp' + href
                            elif href.startswith('http'):
                                product_url = href
                            else:
                                product_url = 'https://www.geo-online.co.jp/' + href
                        
                        # 在庫状況
                        stock = 'In Stock' if price > 0 else 'Out of Stock'
                        
                        # 検索キーワードとの関連性をチェック
                        is_relevant = self._check_keyword_relevance(keyword, title)
                        
                        if title and title != '商品名なし' and len(title) > 3 and is_relevant:
                            results.append({
                                'site': 'geo',
                                'name': title,
                                'title': title,
                                'price': price,
                                'stock': stock,
                                'url': product_url,
                                'image_url': image_url,
                                'code': 'N/A'
                            })
                            print(f"✅ GEO商品追加: {title[:50]}... - {price}円")
                        
                    except Exception as e:
                        print(f"❌ GEO商品処理エラー: {e}")
                        continue
            
            print(f"🎉 GEO検索成功: {len(results)}件の商品を取得")
            return results
            
        except Exception as e:
            print(f"❌ GEO検索全体エラー: {e}")
            return []
    
    def _check_keyword_relevance(self, keyword: str, title: str) -> bool:
        """検索キーワードと商品名の関連性を厳密にチェック"""
        if not keyword or not title:
            print(f"      ❌ キーワードまたは商品名が空")
            return False
        
        keyword_lower = keyword.lower().strip()
        title_lower = title.lower().strip()
        
        # 1. 完全一致（最も確実）
        if keyword_lower in title_lower:
            print(f"      ✅ 完全一致: '{keyword_lower}' in '{title_lower}'")
            return True
        
        # 2. キーワードバリエーションでの一致
        keyword_variations = self._get_keyword_variations(keyword)
        for variation in keyword_variations:
            if variation.lower() in title_lower:
                print(f"      ✅ バリエーション一致: '{variation.lower()}' in '{title_lower}'")
                return True
        
        # 3. 日本語の場合の文字レベル一致（より厳密に）
        if any('\u3040' <= char <= '\u309f' or '\u30a0' <= char <= '\u30ff' or '\u4e00' <= char <= '\u9faf' for char in keyword):
            # ひらがな、カタカナ、漢字が含まれている場合
            # 2文字以上の部分文字列で一致をチェック
            for i in range(len(keyword) - 1):
                substring = keyword[i:i+2]  # 2文字の部分文字列
                if len(substring) >= 2 and substring in title:
                    print(f"      ✅ 日本語部分一致: '{substring}' in '{title}'")
                    return True
        
        # 4. 英語の場合の単語レベル一致
        if keyword_lower.replace(' ', '').isalpha():
            keyword_words = keyword_lower.split()
            title_words = title_lower.split()
            
            # キーワードの単語が商品名に含まれているかチェック
            for kw_word in keyword_words:
                if len(kw_word) >= 3:  # 3文字以上の単語のみ
                    for title_word in title_words:
                        if kw_word in title_word or title_word in kw_word:
                            print(f"      ✅ 英語単語一致: '{kw_word}' in '{title_word}'")
                            return True
        
        # 5. 厳密なチェック - 液晶テレビのような明らかに無関係な商品を除外
        irrelevant_keywords = ['液晶テレビ', 'テレビ', 'tv', 'tv', 'レグザ', 'regza', 'リファービッシュ', 'refurbished']
        for irrelevant in irrelevant_keywords:
            if irrelevant.lower() in title_lower and keyword_lower not in title_lower:
                print(f"      ❌ 無関係商品を検出: '{irrelevant}' in '{title_lower}'")
                return False
        
        print(f"      ❌ 関連性なし: '{keyword}' vs '{title[:50]}...'")
        return False
    
    
    def bulk_search(self, keyword: str, sites: List[str], max_results_per_site: int) -> List[Dict[str, Any]]:
        """一括検索実行"""
        print(f"🔍 一括検索開始: キーワード='{keyword}', サイト={sites}, 最大件数={max_results_per_site}")
        all_results = []
        
        # サイト別検索関数のマッピング
        search_functions = {
            'amazon': self.search_amazon,
            'rakuten': self.search_rakuten,
            'yahoo': self.search_yahoo_shopping,
            'mercari': self.search_mercari,
            'rakuma': self.search_rakuma,
            'paypay': self.search_paypay,
            'yahoo_auction': self.search_yahoo_auction,
            'suruga': self.search_suruga,
            'offmall': self.search_offmall,
            'trefac': self.search_trefac,
            'sofmap': self.search_sofmap,
            'bigcamera': self.search_bigcamera,
            'yodobashi': self.search_yodobashi,
            'sony': self.search_sony,
            'nojima': self.search_nojima,
            'kitamura': self.search_kitamura,
            'digimart': self.search_digimart,
            'geo': self.search_geo,
        }
        
        for site in sites:
            try:
                print(f"🔍 {site} 検索開始...")
                if site in search_functions:
                    results = search_functions[site](keyword, max_results_per_site)
                    print(f"✅ {site} 検索完了: {len(results)}件")
                    all_results.extend(results)
                    
                    # リクエスト間隔を空ける
                    time.sleep(1)
                else:
                    print(f"❌ {site} は未対応のサイトです")
                    
            except Exception as e:
                print(f"❌ {site} 検索エラー: {e}")
                continue
        
        print(f"🔍 一括検索完了: 合計 {len(all_results)}件")
        return all_results
