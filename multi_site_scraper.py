#!/usr/bin/env python3
"""
マルチサイト対応スクレイパー（超高速版）
在庫の有無と値段のみ取得
"""

import requests
from bs4 import BeautifulSoup
import re
import json
import time
from typing import Dict, Optional, Any, List

# ImageExtractorをインポート
try:
    from app.image_extractor import ImageExtractor
    image_extractor = ImageExtractor()
except ImportError:
    image_extractor = None

# メルカリ用Selenium機能
try:
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.common.by import By
    from selenium.common.exceptions import NoSuchElementException
    import time
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False


class FastScraper:
    """超高速スクレイパー"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'ja,en-US;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Cache-Control': 'max-age=0'
        })
        
        # メルカリ用Selenium初期化
        if SELENIUM_AVAILABLE:
            self.chrome_options = Options()
            self.chrome_options.add_argument('--headless')
            self.chrome_options.add_argument('--no-sandbox')
            self.chrome_options.add_argument('--disable-dev-shm-usage')
            self.chrome_options.add_argument('--disable-gpu')
            self.chrome_options.add_argument('--disable-web-security')
            self.chrome_options.add_argument('--disable-features=VizDisplayCompositor')
            self.chrome_options.add_argument('--window-size=1920,1080')
            self.chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
            # デプロイ環境用の追加設定
            self.chrome_options.add_argument('--disable-extensions')
            self.chrome_options.add_argument('--disable-plugins')
            self.chrome_options.add_argument('--disable-images')
            self.chrome_options.add_argument('--disable-javascript')
        else:
            self.chrome_options = None
    
    def _make_request_with_retry(self, url: str, max_retries: int = 3) -> Optional[requests.Response]:
        """リトライ機能付きHTTPリクエスト"""
        for attempt in range(max_retries):
            try:
                print(f"リクエスト試行 {attempt + 1}/{max_retries}: {url}")
                response = self.session.get(url, timeout=15, allow_redirects=True)
                
                if response.status_code == 200:
                    print(f"✅ リクエスト成功: {response.status_code}")
                    return response
                elif response.status_code in [429, 503, 502, 504]:  # 一時的なエラー
                    print(f"⚠️ 一時的エラー {response.status_code}, リトライ中...")
                    if attempt < max_retries - 1:
                        time.sleep(2 ** attempt)  # 指数バックオフ
                        continue
                else:
                    print(f"❌ HTTPエラー: {response.status_code}")
                    return response
                    
            except requests.exceptions.RequestException as e:
                print(f"❌ リクエストエラー (試行 {attempt + 1}): {e}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                    continue
                else:
                    return None
        
        return None
    
    def clean_price(self, price_text: str) -> Optional[float]:
        """価格テキストをクリーンアップ"""
        if not price_text:
            return None
        
        price_match = re.search(r'[\$¥€£]?([\d,]+)', price_text.replace(',', ''))
        if price_match:
            try:
                return float(price_match.group(1))
            except ValueError:
                return None
        return None
    
    def get_site_from_url(self, url: str) -> str:
        """URLからサイトを判定"""
        if 'fril.jp' in url.lower():
            return 'rakuma'
        elif 'auctions.yahoo.co.jp' in url.lower():
            return 'yahoo_auction'
        elif 'store.shopping.yahoo.co.jp' in url.lower():
            return 'yahoo_shopping'
        elif 'paypayfleamarket.yahoo.co.jp' in url.lower():
            return 'paypay'
        elif 'suruga-ya.jp' in url.lower():
            return 'suruga'
        elif 'treasure-f.com' in url.lower():
            return 'trefac'
        elif 'netmall.hardoff.co.jp' in url.lower():
            return 'offmall'
        elif 'rakuten.co.jp' in url.lower():
            return 'rakuten'
        elif 'amazon.co.jp' in url.lower():
            return 'amazon'
        elif 'jp.mercari.com' in url.lower():
            return 'mercari'
        else:
            return 'unknown'
    
    def get_product_info(self, url: str) -> Dict[str, Any]:
        """商品情報を取得（超高速版）"""
        try:
            site = self.get_site_from_url(url)
            
            # メルカリの場合はSeleniumを使用
            if site == 'mercari' and SELENIUM_AVAILABLE and self.chrome_options:
                return self._get_mercari_info_selenium(url)
            
            # Amazonの場合は詳細な情報を取得
            if site == 'amazon':
                return self._get_amazon_info_detailed(url)
            
            # 楽天の場合は詳細な情報を取得
            if site == 'rakuten':
                return self._get_rakuten_info_detailed(url)
            
            # ヤフーショッピングの場合は詳細な情報を取得
            if site == 'yahoo_shopping':
                return self._get_yahoo_shopping_info_detailed(url)
            
            # メルカリの場合は詳細な情報を取得（Selenium使用）
            if site == 'mercari':
                return self._get_mercari_info_detailed(url)
            
            # Yahoo!オークションの場合は詳細な情報を取得（通常版を優先、失敗時のみSelenium）
            if site == 'yahoo_auction':
                # まず通常版を試行（高速）
                result = self._get_yahoo_auction_info_detailed(url)
                if result.get('description') or result.get('title'):
                    return result
                # 通常版で失敗した場合のみSeleniumを使用
                print("⚠️ 通常版で商品情報が取得できませんでした。Selenium版を試行します。")
                return self._get_yahoo_auction_info_selenium(url)
            
            # PayPayフリマの場合は詳細な情報を取得
            if site == 'paypay':
                return self._get_paypay_info_detailed(url)
            
            # ラクマの場合は詳細な情報を取得
            if site == 'rakuma':
                return self._get_rakuma_info_detailed(url)
            
            # オフモールの場合は詳細な情報を取得
            if site == 'offmall':
                return self._get_offmall_info_detailed(url)
            
            # 他のサイトは通常の処理（価格と在庫のみ）
            response = self.session.get(url, timeout=3)
            if response.status_code != 200:
                return {'price': None, 'stock': 'Unknown', 'error': f'HTTP {response.status_code}'}
            
            soup = BeautifulSoup(response.content, 'html.parser')
            page_text = soup.get_text()
            
            # 価格を抽出
            price = self._extract_price_generic(soup, page_text, site)
            
            # 在庫状況を判定
            stock = self._check_stock_generic(soup, page_text, site)
            
            return {
                'price': price,
                'stock': stock,
                'site': site,
                'error': None
            }
            
        except Exception as e:
            return {'price': None, 'stock': 'Unknown', 'error': str(e)}
    
    def _get_amazon_info_detailed(self, url: str) -> Dict[str, Any]:
        """Amazonの詳細な商品情報を取得"""
        try:
            print(f"Amazon情報取得開始: {url}")
            response = self._make_request_with_retry(url)
            
            if response is None:
                return {'error': 'リクエスト失敗 - リトライ上限に達しました'}
            
            if response.status_code != 200:
                print(f"Amazon HTTP エラー: {response.status_code}")
                return {'error': f'HTTP {response.status_code}'}
            
            soup = BeautifulSoup(response.content, 'html.parser')
            page_text = soup.get_text()
            
            # 商品名を抽出
            title = self._extract_amazon_title(soup)
            
            # 価格を抽出
            price = self._extract_amazon_price(soup, page_text)
            
            # 在庫状況を判定
            stock = self._check_amazon_stock(soup, page_text)
            
            # 商品説明を抽出
            description = self._extract_amazon_description(soup)
            
            # 商品説明に改行を追加
            description = self._add_line_breaks_to_description(description)
            
            # 商品仕様を抽出
            specifications = self._extract_amazon_specifications(soup)
            
            # 画像URLを抽出
            images = self._extract_amazon_images(soup)
            
            # サイト名を取得
            site = self.get_site_from_url(url)
            
            # 魅力的な商品説明文を生成
            attractive_description = self.generate_attractive_description(
                title, description, specifications, price, site
            )
            
            # デバッグ情報を追加
            print(f"Amazon抽出結果:")
            print(f"  タイトル: {title}")
            print(f"  価格: {price}")
            print(f"  在庫: {stock}")
            print(f"  説明長さ: {len(description) if description else 0}")
            print(f"  仕様数: {len(specifications) if specifications else 0}")
            print(f"  画像数: {len(images) if images else 0}")
            
            return {
                'title': title,
                'price': price,
                'stock': stock,
                'description': description,
                'specifications': specifications,
                'images': images,
                'attractive_description': attractive_description,
                'site': 'amazon',
                'error': None
            }
            
        except Exception as e:
            return {'error': str(e)}
    
    def _get_paypay_info_detailed(self, url: str) -> Dict[str, Any]:
        """PayPayフリマの詳細な商品情報を取得"""
        try:
            response = self.session.get(url, timeout=10)
            if response.status_code != 200:
                return {'error': f'HTTP {response.status_code}'}
            
            soup = BeautifulSoup(response.content, 'html.parser')
            page_text = soup.get_text()
            
            # 商品名を抽出
            title = self._extract_paypay_title(soup)
            
            # 価格を抽出
            price = self._extract_paypay_price(soup, page_text)
            
            # 在庫状況を判定
            stock = self._check_paypay_stock(soup, page_text)
            
            # 商品説明を抽出
            description = self._extract_paypay_description(soup)
            
            # 商品仕様を抽出
            specifications = self._extract_paypay_specifications(soup)
            
            # 画像URLを抽出
            images = self._extract_paypay_images(soup)
            
            return {
                'title': title,
                'price': price,
                'stock': stock,
                'description': description,
                'specifications': specifications,
                'images': images,
                'site': 'paypay',
                'error': None
            }
            
        except Exception as e:
            return {'error': str(e)}
    
    def _extract_paypay_title(self, soup) -> str:
        """PayPayフリマの商品名を抽出"""
        try:
            # PayPayフリマの商品名セレクタ
            title_selectors = [
                'h1[data-testid="item-title"]',
                'h1.item-title',
                'h1.title',
                '[data-testid="title"]',
                '.item-title',
                '.title'
            ]
            
            title_candidates = []
            
            for selector in title_selectors:
                title_elem = soup.select_one(selector)
                if title_elem:
                    title_text = title_elem.get_text().strip()
                    if title_text:
                        title_candidates.append(title_text)
            
            # フォールバック: og:title
            og_title = soup.find('meta', property='og:title')
            if og_title and og_title.get('content'):
                title_candidates.append(og_title['content'].strip())
            
            # フォールバック: page title
            if soup.title:
                title_text = soup.title.get_text().strip()
                if title_text:
                    title_candidates.append(title_text)
            
            # 最も長いタイトルを選択し、不要な文字列を削除
            if title_candidates:
                longest_title = max(title_candidates, key=len)
                
                # PayPayフリマ関連の不要な文字列を削除
                unwanted_patterns = [
                    '｜Yahooフリマ旧PayPayフリマ',
                    ' - Yahooフリマ旧PayPayフリマ',
                    ' | Yahooフリマ旧PayPayフリマ',
                    ' - PayPayフリマ',
                    ' | PayPayフリマ',
                    'Yahooフリマ旧PayPayフリマ',
                    'PayPayフリマ',
                    'Yahooフリマ',
                    ' - Yahoo!フリマ',
                    ' | Yahoo!フリマ',
                    'Yahoo!フリマ'
                ]
                
                cleaned_title = longest_title
                for pattern in unwanted_patterns:
                    cleaned_title = cleaned_title.replace(pattern, '')
                
                # 連続する空白や区切り文字を整理
                cleaned_title = re.sub(r'\s+', ' ', cleaned_title)
                cleaned_title = re.sub(r'[-\|]\s*$', '', cleaned_title)
                cleaned_title = re.sub(r'^\s*[-\|]\s*', '', cleaned_title)
                cleaned_title = cleaned_title.strip()
                
                return cleaned_title
            
            return ''
            
        except Exception as e:
            print(f"PayPayタイトル抽出エラー: {e}")
            return ''
    
    def _extract_paypay_price(self, soup, page_text: str) -> Optional[float]:
        """PayPayフリマの価格を抽出"""
        try:
            # PayPayフリマの価格セレクタ
            price_selectors = [
                '[data-testid="price"]',
                '.price',
                '.item-price',
                '.Price__value',
                '[data-testid="item-price"]'
            ]
            
            for selector in price_selectors:
                price_elem = soup.select_one(selector)
                if price_elem:
                    price_text = price_elem.get_text().strip()
                    price = self.clean_price(price_text)
                    if price:
                        return price
            
            # フォールバック: テキスト内から価格を検索
            price_match = re.search(r'¥?([\d,]+)', page_text)
            if price_match:
                try:
                    return float(price_match.group(1).replace(',', ''))
                except ValueError:
                    pass
            
            return None
            
        except Exception as e:
            print(f"PayPay価格抽出エラー: {e}")
            return None
    
    def _check_paypay_stock(self, soup, page_text: str) -> str:
        """PayPayフリマの在庫状況を判定"""
        try:
            page_text_lower = page_text.lower()
            
            # 売り切れの判定
            if any(keyword in page_text_lower for keyword in ['売り切れ', 'sold', '売却済み', '終了']):
                return 'Sold'
            
            # 入札中の判定
            if any(keyword in page_text_lower for keyword in ['入札中', 'bidding', 'オークション']):
                return 'Bidding Active'
            
            return 'Available'
            
        except Exception as e:
            print(f"PayPay在庫判定エラー: {e}")
            return 'Unknown'
    
    def _extract_paypay_description(self, soup) -> str:
        """PayPayフリマの商品説明を抽出"""
        try:
            # PayPayフリマの商品説明セレクタ
            desc_selectors = [
                '[data-testid="item-description"]',
                '.item-description',
                '.description',
                '[data-testid="description"]'
            ]
            
            for selector in desc_selectors:
                desc_elem = soup.select_one(selector)
                if desc_elem:
                    desc_text = desc_elem.get_text().strip()
                    if desc_text:
                        return desc_text
            
            return ''
            
        except Exception as e:
            print(f"PayPay商品説明抽出エラー: {e}")
            return ''
    
    def _extract_paypay_specifications(self, soup) -> List[Dict[str, str]]:
        """PayPayフリマの商品仕様を抽出"""
        try:
            specs = []
            
            # PayPayフリマの商品仕様セレクタ
            spec_selectors = [
                '[data-testid="item-specifications"]',
                '.item-specifications',
                '.specifications',
                '.specs'
            ]
            
            for selector in spec_selectors:
                spec_elem = soup.select_one(selector)
                if spec_elem:
                    # 仕様項目を抽出
                    spec_items = spec_elem.find_all(['dt', 'dd', 'li'])
                    for i in range(0, len(spec_items) - 1, 2):
                        if i + 1 < len(spec_items):
                            name = spec_items[i].get_text().strip()
                            value = spec_items[i + 1].get_text().strip()
                            if name and value:
                                specs.append({'name': name, 'value': value})
            
            return specs
            
        except Exception as e:
            print(f"PayPay商品仕様抽出エラー: {e}")
            return []
    
    def _extract_paypay_images(self, soup) -> List[str]:
        """PayPayフリマの画像URLを抽出（改善版）"""
        try:
            images = []
            print("🔍 PayPayフリマ画像抽出開始")
            
            # PayPayフリマの画像セレクタ（拡張版）
            img_selectors = [
                # 商品画像のメインセレクター
                '[data-testid="item-image"] img',
                '.item-image img',
                '.item-images img',
                'img[data-testid="image"]',
                # 追加のセレクター
                '.product-image img',
                '.product-images img',
                '.gallery img',
                '.photo img',
                '.picture img',
                'div[class*="image"] img',
                'div[class*="photo"] img',
                'div[class*="picture"] img',
                'div[class*="gallery"] img'
            ]
            
            for selector in img_selectors:
                try:
                    img_elems = soup.select(selector)
                    for img in img_elems:
                        # 複数の属性から画像URLを取得
                        src = (img.get('src') or 
                               img.get('data-src') or 
                               img.get('data-lazy-src') or
                               img.get('data-original') or
                               img.get('data-lazy') or
                               img.get('data-defer-src'))
                        
                        if src and self._is_valid_paypay_image(src):
                            # URLを正規化
                            if src.startswith('//'):
                                src = 'https:' + src
                            elif src.startswith('/'):
                                src = 'https://paypayfleamarket.yahoo.co.jp' + src
                            
                            if src not in images:
                                images.append(src)
                                print(f"✅ PayPayフリマ画像発見: {src}")
                except Exception as e:
                    continue
            
            # 広範囲検索（商品画像が見つからない場合）
            if not images:
                print("⚠️ 商品画像が見つからないため、広範囲検索を実行")
                all_images = soup.find_all('img')
                print(f"📊 全画像要素数: {len(all_images)}")
                
                for img in all_images:
                    try:
                        src = (img.get('src') or 
                               img.get('data-src') or 
                               img.get('data-lazy-src') or
                               img.get('data-original') or
                               img.get('data-lazy') or
                               img.get('data-defer-src'))
                        
                        if src and self._is_valid_paypay_image(src):
                            # URLを正規化
                            if src.startswith('//'):
                                src = 'https:' + src
                            elif src.startswith('/'):
                                src = 'https://paypayfleamarket.yahoo.co.jp' + src
                            
                            if src not in images:
                                images.append(src)
                                print(f"✅ PayPayフリマ画像発見: {src}")
                    except Exception as e:
                        continue
            
            print(f"🎯 PayPayフリマ画像抽出完了: {len(images)}枚")
            return images[:10]  # 最大10枚まで
            
        except Exception as e:
            print(f"PayPay画像抽出エラー: {e}")
            return []
    
    def _is_valid_paypay_image(self, src: str) -> bool:
        """PayPayフリマの有効な画像URLかチェック"""
        if not src or len(src) < 10:
            return False
        
        # 画像拡張子チェック
        if not any(ext in src.lower() for ext in ['.jpg', '.jpeg', '.png', '.gif', '.webp']):
            return False
        
        # PayPayフリマの画像ドメインチェック
        valid_domains = [
            'paypayfleamarket.yahoo.co.jp',
            'yahoo.co.jp',
            'paypaymarket.com',
            'amazonaws.com',
            'cloudfront.net',
            'googleusercontent.com'
        ]
        
        if not any(domain in src.lower() for domain in valid_domains):
            return False
        
        # 無効な画像パターンを除外
        invalid_patterns = [
            'logo', 'icon', 'banner', 'ad', 'advertisement',
            'avatar', 'profile', 'user', 'member',
            'sprite', 'button', 'arrow', 'star', 'heart',
            'menu', 'nav', 'header', 'footer', 'sidebar',
            'loading', 'spinner', 'placeholder', 'dummy',
            '1x1', 'pixel', 'transparent', 'clear',
            'social', 'share', 'facebook', 'twitter',
            'instagram', 'youtube', 'tiktok'
        ]
        
        if any(pattern in src.lower() for pattern in invalid_patterns):
            return False
        
        return True
    
    def _extract_amazon_title(self, soup) -> str:
        """Amazonの商品名を抽出（改善版）"""
        # 1. 商品タイトル（優先）- 最新のセレクター
        title_selectors = [
            'span[id="productTitle"]',
            'h1[id="title"]',
            'h1[data-automation-id="product-title"]',
            'h1[class*="title"]',
            'span[class*="product-title"]',
            'h1[class*="product-title"]',
            'h1[class*="productTitle"]',
            'span[class*="productTitle"]',
            'div[id="titleSection"] h1',
            'div[class*="titleSection"] h1',
            'div[class*="product-title"] h1',
            'div[class*="productTitle"] h1'
        ]
        
        for selector in title_selectors:
            title_elem = soup.select_one(selector)
            if title_elem:
                title_text = title_elem.get_text().strip()
                if title_text and len(title_text) > 5:
                    # 不要な文字を除去
                    title_text = self._clean_title_text(title_text)
                    if title_text:
                        return title_text
        
        # 2. メタタグから抽出
        meta_selectors = [
            'meta[name="title"]',
            'meta[property="og:title"]',
            'meta[name="description"]',
            'meta[property="twitter:title"]'
        ]
        
        for selector in meta_selectors:
            meta_elem = soup.select_one(selector)
            if meta_elem and meta_elem.get('content'):
                content = meta_elem['content'].strip()
                if content and 'Amazon' not in content and len(content) > 5:
                    content = self._clean_title_text(content)
                    if content:
                        return content
        
        # 3. h1タグから抽出
        h1_elem = soup.find('h1')
        if h1_elem:
            title_text = h1_elem.get_text().strip()
            if title_text and 'Amazon' not in title_text and len(title_text) > 5:
                title_text = self._clean_title_text(title_text)
                if title_text:
                    return title_text
        
        # 4. ページタイトルから抽出
        if soup.title:
            title_text = soup.title.get_text().strip()
            if title_text and 'Amazon' not in title_text:
                # Amazonの不要な部分を除去
                title_text = title_text.replace('Amazon.co.jp: ', '').replace(' | Amazon', '')
                title_text = title_text.replace('Amazon.com: ', '').replace(' | Amazon', '')
                title_text = self._clean_title_text(title_text)
                if title_text and len(title_text) > 5:
                    return title_text
        
        return ''
    
    def _clean_title_text(self, text: str) -> str:
        """タイトルテキストをクリーンアップ（改善版）"""
        if not text:
            return text
        
        # 不要な文字を除去（記号を全て除去）
        symbols_to_remove = [
            '|', '【', '】', '[', ']', '(', ')', '{', '}', 
            '！', '!', '？', '?', '＆', '&', '％', '%', 
            '「', '」', '"', '"', "'", "'", '`', '´',
            '＃', '#', '＠', '@', '＄', '$', '￥', '¥',
            '＊', '*', '＋', '+', '＝', '=', '－', '-',
            '＿', '_', '＼', '\\', '／', '/', '：', ':',
            '；', ';', '，', ',', '．', '.', '～', '~',
            '＾', '^', '＜', '<', '＞', '>', '｜', '|',
            '●', '○', '◆', '◇', '■', '□', '▲', '△',
            '★', '☆', '※', '→', '←', '↑', '↓', '⇒', '⇐', '⇑', '⇓'
        ]
        
        for symbol in symbols_to_remove:
            text = text.replace(symbol, '')
        
        # HTMLエンティティを除去
        text = text.replace('&nbsp;', ' ').replace('&amp;', '&')
        text = text.replace('&lt;', '<').replace('&gt;', '>')
        text = text.replace('&quot;', '"').replace('&apos;', "'")
        
        # 「○○に近い商品」パターンを除去
        text = re.sub(r'(.+?)に近い商品', r'\1', text)
        text = re.sub(r'(.+?)に似た商品', r'\1', text)
        text = re.sub(r'(.+?)のような商品', r'\1', text)
        text = re.sub(r'(.+?)系の商品', r'\1', text)
        text = re.sub(r'(.+?)タイプの商品', r'\1', text)
        text = re.sub(r'(.+?)スタイルの商品', r'\1', text)
        
        # その他の不要なパターンを除去
        text = re.sub(r'商品名[:：]\s*', '', text)
        text = re.sub(r'商品[:：]\s*', '', text)
        text = re.sub(r'タイトル[:：]\s*', '', text)
        text = re.sub(r'名称[:：]\s*', '', text)
        text = re.sub(r'品名[:：]\s*', '', text)
        
        # 不要なUI要素のテキストを除去
        unwanted_patterns = [
            r'こちらの商品もおすすめです',
            r'おすすめ商品',
            r'関連商品',
            r'類似商品',
            r'この商品もおすすめ',
            r'人気商品',
            r'注目商品',
            r'新着商品',
            r'ランキング',
            r'カテゴリ',
            r'ブランド',
            r'検索結果',
            r'商品一覧',
            r'商品リスト',
            r'フリマアプリ',
            r'ラクマ',
            r'楽天',
            r'会員登録',
            r'ログイン',
            r'カテゴリから探す',
            r'ブランドから探す'
        ]
        
        for pattern in unwanted_patterns:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE)
        
        # 重複スペースを削除
        text = re.sub(r'\s+', ' ', text)
        
        # 前後の空白を削除
        text = text.strip()
        
        return text
    
    
    def _clean_description_text(self, text: str) -> str:
        """商品説明テキストをクリーンアップ"""
        if not text:
            return text
        
        # 不要な文字を除去
        text = text.replace('|', '').replace('【', '').replace('】', '')
        text = text.replace('[', '').replace(']', '').replace('(', '').replace(')', '')
        text = text.replace('&nbsp;', ' ').replace('&amp;', '&')
        text = text.replace('&lt;', '<').replace('&gt;', '>')
        
        # 商品コードや商品名を除去
        text = re.sub(r'商品コード[：:]\s*【\d+】', '', text)
        text = re.sub(r'商品コード\s*\d+', '', text)
        text = re.sub(r'【\d+】', '', text)
        text = re.sub(r'\[\d+\]', '', text)
        text = re.sub(r'\(\d+\)', '', text)
        text = re.sub(r'商品名\s*【.*?】', '', text)
        text = re.sub(r'【.*?】', '', text)
        
        # 重複スペースを削除
        text = re.sub(r'\s+', ' ', text)
        
        # 前後の空白を削除
        text = text.strip()
        
        return text
    
    def _extract_amazon_price(self, soup, page_text: str) -> Optional[float]:
        """Amazonの価格を抽出"""
        # 1. メイン価格（優先）
        price_elem = soup.find('span', {'class': 'a-price-whole'})
        if price_elem:
            price_text = price_elem.get_text().strip()
            return self.clean_price(price_text)
        
        # 2. 価格範囲
        price_range = soup.find('span', {'class': 'a-price-range'})
        if price_range:
            price_text = price_range.get_text().strip()
            return self.clean_price(price_text)
        
        # 3. セール価格
        sale_price = soup.find('span', {'class': 'a-price a-text-price'})
        if sale_price:
            price_text = sale_price.get_text().strip()
            return self.clean_price(price_text)
        
        # 4. 正規表現で価格を検索
        price_match = re.search(r'¥(\d{1,3}(?:,\d{3})*)', page_text)
        if price_match:
            return self.clean_price(price_match.group(1))
        
        return None
    
    def _check_amazon_stock(self, soup, page_text: str) -> str:
        """Amazonの在庫状況を判定"""
        # 1. 在庫状況のテキストを検索
        stock_indicators = [
            '在庫あり', '在庫切れ', '残りわずか', '通常配送',
            'Available', 'Out of Stock', 'Limited Stock'
        ]
        
        page_text_lower = page_text.lower()
        for indicator in stock_indicators:
            if indicator.lower() in page_text_lower:
                if '在庫切れ' in indicator or 'out of stock' in indicator.lower():
                    return 'Sold'
                elif '残りわずか' in indicator or 'limited' in indicator.lower():
                    return 'Low'
                else:
                    return 'Available'
        
        # 2. 購入ボタンの存在を確認
        buy_button = soup.find('input', {'id': 'add-to-cart-button'})
        if buy_button:
            return 'Available'
        
        # 3. 在庫切れメッセージを確認
        if '在庫切れ' in page_text or 'out of stock' in page_text.lower():
            return 'Sold'
        
        return 'Unknown'
    
    def _extract_amazon_description(self, soup) -> str:
        """Amazonの商品説明を抽出（改善版）"""
        description_text = ""
        
        # 1. 商品説明セクション（最新のセレクター）
        description_selectors = [
            'div[id="productDescription"]',
            'div[id="feature-bullets"]',
            'div[id="detail-bullets"]',
            'div[class*="product-description"]',
            'div[class*="feature-bullets"]',
            'div[class*="detail-bullets"]',
            'div[data-feature-name="featurebullets"]',
            'div[data-feature-name="productDescription"]',
            'div[class*="a-expander-content"]',
            'div[id="aplus"]',
            'div[class*="aplus"]',
            'div[class*="productDescription"]',
            'div[class*="featureBullets"]',
            'div[class*="detailBullets"]',
            'div[class*="product-description-content"]',
            'div[class*="productDescriptionContent"]'
        ]
        
        for selector in description_selectors:
            desc_elem = soup.select_one(selector)
            if desc_elem:
                text = desc_elem.get_text().strip()
                if text and len(text) > 10:  # 最低10文字以上
                    description_text = self._clean_description_text(text)
                    if description_text:
                        return description_text
        
        # 2. 商品特徴セクション
        if not description_text:
            feature_selectors = [
                'ul[class*="a-unordered-list"]',
                'ul[class*="feature-bullets"]',
                'div[class*="a-section"] ul',
                'ul[class*="featureBullets"]',
                'ul[class*="a-unordered-list"] li',
                'div[class*="feature-bullets"] ul'
            ]
            
            for selector in feature_selectors:
                feature_elem = soup.select_one(selector)
                if feature_elem:
                    text = feature_elem.get_text().strip()
                    if text and len(text) > 10:
                        description_text = self._clean_description_text(text)
                        if description_text:
                            return description_text
        
        # 3. 商品詳細情報
        if not description_text:
            detail_selectors = [
                'div[class*="detail-bullets"]',
                'div[class*="product-details"]',
                'div[class*="technical-details"]',
                'div[class*="detailBullets"]',
                'div[class*="productDetails"]',
                'div[class*="technicalDetails"]'
            ]
            
            for selector in detail_selectors:
                detail_elem = soup.select_one(selector)
                if detail_elem:
                    text = detail_elem.get_text().strip()
                    if text and len(text) > 10:
                        description_text = text
                        break
        
        # 4. 商品仕様
        if not description_text:
            spec_selectors = [
                'div[class*="specifications"]',
                'div[class*="product-specs"]',
                'table[class*="specs"]'
            ]
            
            for selector in spec_selectors:
                spec_elem = soup.select_one(selector)
                if spec_elem:
                    text = spec_elem.get_text().strip()
                    if text and len(text) > 10:
                        description_text = text
                        break
        
        # 商品コードや商品名を除去
        if description_text:
            # 商品コードの除去
            description_text = re.sub(r'商品コード[：:]\s*【\d+】', '', description_text)
            description_text = re.sub(r'商品コード\s*\d+', '', description_text)
            description_text = re.sub(r'【\d+】', '', description_text)
            description_text = re.sub(r'\[\d+\]', '', description_text)
            description_text = re.sub(r'\(\d+\)', '', description_text)
            description_text = re.sub(r'商品名\s*【.*?】', '', description_text)
            
            # 不要な文字列の除去
            description_text = re.sub(r'Amazon\.co\.jp.*?$', '', description_text, flags=re.MULTILINE)
            description_text = re.sub(r'この商品について.*?$', '', description_text, flags=re.MULTILINE)
            description_text = re.sub(r'商品の詳細.*?$', '', description_text, flags=re.MULTILINE)
            
            # 重複スペースを削除
            final_text = re.sub(r'\s{2,}', ' ', description_text.strip())
            
            # 過度な改行を削除
            final_text = re.sub(r'\n{3,}', '\n\n', final_text)
            
            return final_text
        
        return ''
    
    def _extract_amazon_specifications(self, soup) -> list:
        """Amazonの商品仕様を抽出"""
        specifications = []
        
        # 1. 商品仕様テーブル
        spec_table = soup.find('table', {'id': 'productDetails_detailBullets_sections1'})
        if spec_table:
            rows = spec_table.find_all('tr')
            for row in rows:
                cells = row.find_all(['th', 'td'])
                if len(cells) >= 2:
                    name = cells[0].get_text().strip()
                    value = cells[1].get_text().strip()
                    if name and value:
                        specifications.append({'name': name, 'value': value})
        
        # 2. 技術仕様
        tech_spec = soup.find('table', {'id': 'productDetails_techSpec_section_1'})
        if tech_spec:
            rows = tech_spec.find_all('tr')
            for row in rows:
                cells = row.find_all(['th', 'td'])
                if len(cells) >= 2:
                    name = cells[0].get_text().strip()
                    value = cells[1].get_text().strip()
                    if name and value:
                        specifications.append({'name': name, 'value': value})
        
        return specifications
    
    def _extract_amazon_images(self, soup) -> list:
        """Amazonの商品画像を抽出"""
        images = []
        print(f"Amazon画像抽出開始")
        
        # 1. メイン画像（優先）- 最新のセレクター
        main_image_selectors = [
            'img[id="landingImage"]',
            'img[id="main-image"]',
            'img[class*="main-image"]',
            'img[class*="landing-image"]',
            'img[data-old-hires]',
            'img[data-a-dynamic-image]'
        ]
        
        for selector in main_image_selectors:
            main_img = soup.select_one(selector)
            if main_img:
                src = main_img.get('src') or main_img.get('data-old-hires') or main_img.get('data-src')
                if src and ('images-na.ssl-images-amazon.com' in src or 'm.media-amazon.com' in src):
                    images.append(src)
                    print(f"Amazon: メイン画像発見: {src}")
                    break
        
        # 2. 商品画像ギャラリー - 最新のセレクター
        gallery_selectors = [
            'img[class*="a-dynamic-image"]',
            'img[class*="gallery-image"]',
            'img[class*="thumbnail-image"]',
            'img[data-a-dynamic-image]',
            'img[data-old-hires]',
            'img[class*="image-stretch-vertical"]'
        ]
        
        for selector in gallery_selectors:
            gallery_images = soup.select(selector)
            print(f"Amazon: ギャラリー画像要素数 ({selector}): {len(gallery_images)}")
            for img in gallery_images:
                src = img.get('src') or img.get('data-old-hires') or img.get('data-src')
                if src and src not in images and ('images-na.ssl-images-amazon.com' in src or 'm.media-amazon.com' in src):
                    images.append(src)
                    print(f"Amazon: ギャラリー画像発見: {src}")
        
        # 3. 高解像度商品画像
        hi_res_selectors = [
            'img[data-old-hires]',
            'img[data-a-dynamic-image]',
            'img[data-src]',
            'img[class*="hi-res"]'
        ]
        
        for selector in hi_res_selectors:
            hi_res_images = soup.select(selector)
            print(f"Amazon: 高解像度画像要素数 ({selector}): {len(hi_res_images)}")
            for img in hi_res_images:
                src = img.get('data-old-hires') or img.get('data-src') or img.get('src')
                if src and src not in images and ('images-na.ssl-images-amazon.com' in src or 'm.media-amazon.com' in src):
                    images.append(src)
                    print(f"Amazon: 高解像度画像発見: {src}")
        
        # 4. JSON-LDから画像を抽出
        json_ld_scripts = soup.find_all('script', type='application/ld+json')
        for script in json_ld_scripts:
            try:
                data = json.loads(script.string)
                if isinstance(data, dict):
                    # 画像配列から抽出
                    if 'image' in data:
                        if isinstance(data['image'], list):
                            for img in data['image']:
                                if isinstance(img, str) and img not in images:
                                    if 'images-na.ssl-images-amazon.com' in img or 'm.media-amazon.com' in img:
                                        images.append(img)
                                        print(f"Amazon: JSON-LD画像発見: {img}")
                        elif isinstance(data['image'], str) and data['image'] not in images:
                            if 'images-na.ssl-images-amazon.com' in data['image'] or 'm.media-amazon.com' in data['image']:
                                images.append(data['image'])
                                print(f"Amazon: JSON-LD画像発見: {data['image']}")
            except (json.JSONDecodeError, AttributeError):
                continue
        
        # 5. data-a-dynamic-imageから画像を抽出
        dynamic_images = soup.find_all('img', attrs={'data-a-dynamic-image': True})
        for img in dynamic_images:
            try:
                dynamic_data = json.loads(img['data-a-dynamic-image'])
                for img_url in dynamic_data.keys():
                    if img_url not in images and ('images-na.ssl-images-amazon.com' in img_url or 'm.media-amazon.com' in img_url):
                        images.append(img_url)
                        print(f"Amazon: 動的画像発見: {img_url}")
            except (json.JSONDecodeError, KeyError):
                continue
        
        print(f"Amazon: 最終抽出結果 - {len(images)}枚")
        return images[:12]  # 最大12枚まで

    def _get_rakuten_info_detailed(self, url: str) -> Dict[str, Any]:
        """楽天市場の詳細な商品情報を取得"""
        try:
            print(f"楽天情報取得開始: {url}")
            response = self._make_request_with_retry(url)
            
            if response is None:
                return {'error': 'リクエスト失敗 - リトライ上限に達しました'}
            
            if response.status_code != 200:
                print(f"楽天 HTTP エラー: {response.status_code}")
                return {'error': f'HTTP {response.status_code}'}
            
            soup = BeautifulSoup(response.content, 'html.parser')
            page_text = soup.get_text()
            
            # 商品名を抽出
            title = self._extract_rakuten_title(soup)
            
            # 価格を抽出
            price = self._extract_rakuten_price(soup, page_text)
            
            # 在庫状況を判定
            stock = self._check_rakuten_stock(soup, page_text)
            
            # 商品説明を抽出
            description = self._extract_rakuten_description(soup)
            
            # 商品説明に改行を追加
            description = self._add_line_breaks_to_description(description)
            
            # 商品仕様を抽出
            specifications = self._extract_rakuten_specifications(soup)
            
            # 画像URLを抽出
            images = self._extract_rakuten_images(soup)
            
            # デバッグ情報を追加
            print(f"楽天市場抽出結果:")
            print(f"  タイトル: {title}")
            print(f"  価格: {price}")
            print(f"  在庫: {stock}")
            print(f"  説明長さ: {len(description) if description else 0}")
            print(f"  仕様数: {len(specifications) if specifications else 0}")
            print(f"  画像数: {len(images) if images else 0}")
            
            return {
                'title': title,
                'price': price,
                'stock': stock,
                'description': description,
                'specifications': specifications,
                'images': images,
                'site': 'rakuten',
                'error': None
            }
            
        except Exception as e:
            return {'error': str(e)}

    def _extract_rakuten_title(self, soup) -> str:
        """楽天市場の商品名を抽出（改善版）"""
        # 1. 楽天市場の商品名セレクター（最新の楽天市場に対応）
        rakuten_title_selectors = [
            # 商品名のメイン要素
            'h1[data-testid="item-title"]',
            'h1.item_name',
            'h1.item-name',
            'h1.itemName',
            'h1.product-name',
            'h1.productName',
            'h1.item_title',
            'h1.item-title',
            'h1.itemTitle',
            'h1.product_title',
            'h1.product-title',
            'h1.productTitle',
            'h1.item-name',
            'h1.itemName',
            'h1.product-name',
            'h1.productName',
            # 商品名のspan要素
            'span.item_name',
            'span.item-name',
            'span.itemName',
            'span.product-name',
            'span.productName',
            'span.item_title',
            'span.item-title',
            'span.itemTitle',
            'span.product_title',
            'span.product-title',
            'span.productTitle',
            # 商品名のdiv要素
            'div.item_name',
            'div.item-name',
            'div.itemName',
            'div.product-name',
            'div.productName',
            'div.item_title',
            'div.item-title',
            'div.itemTitle',
            'div.product_title',
            'div.product-title',
            'div.productTitle',
            # 商品名のクラス名パターン
            'h1[class*="item"]',
            'h1[class*="product"]',
            'span[class*="item"]',
            'span[class*="product"]',
            'div[class*="item"]',
            'div[class*="product"]',
            'h1[class*="title"]',
            'span[class*="title"]',
            'div[class*="title"]',
            'h1[class*="name"]',
            'span[class*="name"]',
            'div[class*="name"]'
        ]
        
        for selector in rakuten_title_selectors:
            try:
                title_elem = soup.select_one(selector)
                if title_elem:
                    title = title_elem.get_text().strip()
                    if title and len(title) > 5:
                        title = self._clean_title_text(title)
                        if title:
                            print(f"✅ 楽天商品名取得成功: {title}")
                            return title
            except Exception:
                continue
        
        # 2. メタタグから抽出
        meta_selectors = [
            'meta[property="og:title"]',
            'meta[name="title"]',
            'meta[property="twitter:title"]',
            'meta[name="description"]',
            'meta[property="og:description"]'
        ]
        
        for selector in meta_selectors:
            try:
                meta_title = soup.select_one(selector)
                if meta_title:
                    title = meta_title.get('content', '').strip()
                    if title and len(title) > 5:
                        title = self._clean_title_text(title)
                        if title:
                            return title
            except Exception:
                continue
        
        # 3. 商品名クラス（より広範囲）
        title_classes = [
            'item.*name',
            'product.*title',
            'item.*title',
            'product.*name',
            'itemName',
            'productName',
            'itemTitle',
            'productTitle',
            'item.*name',
            'product.*title',
            'item.*title',
            'product.*name'
        ]
        
        for class_pattern in title_classes:
            try:
                title_elem = soup.find(['span', 'div', 'h1', 'h2', 'h3'], class_=re.compile(class_pattern))
                if title_elem:
                    title = title_elem.get_text().strip()
                    if title and len(title) > 5:
                        title = self._clean_title_text(title)
                        if title:
                            return title
            except Exception:
                continue
        
        # 4. ページタイトルから抽出
        try:
            page_title = soup.find('title')
            if page_title:
                title = page_title.get_text().strip()
                if title and len(title) > 5:
                    # 楽天市場のタイトルから商品名部分を抽出
                    if '【楽天市場】' in title:
                        title = title.replace('【楽天市場】', '').strip()
                    if '楽天市場' in title:
                        title = title.replace('楽天市場', '').strip()
                    if '：' in title:
                        title = title.split('：')[-1].strip()
                    if '|' in title:
                        title = title.split('|')[0].strip()
                    if ' - ' in title:
                        title = title.split(' - ')[0].strip()
                    title = self._clean_title_text(title)
                    if title:
                        return title
        except Exception:
            pass
        
        # 5. 商品名を含む可能性のある要素を検索
        try:
            potential_title_elements = soup.find_all(['h1', 'h2', 'h3', 'span', 'div'], 
                                                   class_=re.compile(r'title|name|item|product'))
            for elem in potential_title_elements:
                title = elem.get_text().strip()
                if title and len(title) > 10 and len(title) < 200:  # 適切な長さのタイトル
                    title = self._clean_title_text(title)
                    if title:
                        return title
        except Exception:
            pass
        
        return ''

    def _extract_rakuten_price(self, soup, page_text: str) -> Optional[float]:
        """楽天市場の価格を抽出（改善版）"""
        # 1. HTML属性から価格を取得（data-price属性など）
        price_attrs = [
            'data-price',
            'data-value',
            'data-cost',
            'price',
            'value',
            'cost'
        ]
        
        for attr in price_attrs:
            price_elem = soup.find(attrs={attr: re.compile(r'\d+')})
            if price_elem:
                price_value = price_elem.get(attr)
                if price_value:
                    price = self.clean_price(price_value)
                    if price and 100 <= price <= 3000000:  # 妥当な価格範囲
                        print(f"楽天価格抽出成功 (HTML属性): {price}")
                        return price
        
        # 2. JavaScript変数から価格を取得
        scripts = soup.find_all('script')
        for script in scripts:
            if script.string:
                script_text = script.string
                # 価格を含むJavaScript変数を検索
                price_patterns = [
                    r'price["\']?\s*[:=]\s*["\']?(\d+)["\']?',
                    r'value["\']?\s*[:=]\s*["\']?(\d+)["\']?',
                    r'cost["\']?\s*[:=]\s*["\']?(\d+)["\']?',
                    r'["\']price["\']\s*:\s*(\d+)',
                    r'["\']value["\']\s*:\s*(\d+)'
                ]
                
                for pattern in price_patterns:
                    price_match = re.search(pattern, script_text)
                    if price_match:
                        price = self.clean_price(price_match.group(1))
                        if price and 100 <= price <= 3000000:
                            print(f"楽天価格抽出成功 (JavaScript): {price}")
                            return price
        
        # 3. 楽天市場特有の価格セレクター
        rakuten_price_selectors = [
            'span.price',
            'span.item_price',
            'span.item-price',
            'span.itemPrice',
            'div.price',
            'div.item_price',
            'div.item-price',
            'div.itemPrice',
            'span[class*="price"]',
            'div[class*="price"]',
            'span[class*="cost"]',
            'div[class*="cost"]',
            'span[class*="value"]',
            'div[class*="value"]',
            '.price-value',
            '.item-price-value',
            '.product-price'
        ]
        
        for selector in rakuten_price_selectors:
            price_elem = soup.select_one(selector)
            if price_elem:
                price_text = price_elem.get_text().strip()
                if price_text and ('円' in price_text or '¥' in price_text):
                    price = self.clean_price(price_text)
                    if price and 100 <= price <= 3000000:
                        print(f"楽天価格抽出成功 (セレクター): {price}")
                        return price
        
        # 4. 価格を含む要素を広範囲検索
        price_elements = soup.find_all(['span', 'div'], class_=re.compile(r'price|cost|value'))
        for elem in price_elements:
            price_text = elem.get_text().strip()
            if '円' in price_text or '¥' in price_text:
                price = self.clean_price(price_text)
                if price and 100 <= price <= 3000000:
                    print(f"楽天価格抽出成功 (広範囲検索): {price}")
                    return price
        
        # 5. 正規表現で価格を検索（最終手段）
        price_patterns = [
            r'¥(\d{1,3}(?:,\d{3})*)',
            r'(\d{1,3}(?:,\d{3})*)円',
            r'(\d{1,3}(?:,\d{3})*) 円',
            r'価格[：:]\s*(\d{1,3}(?:,\d{3})*)',
            r'(\d{1,3}(?:,\d{3})*)\s*円',
            r'税込[：:]\s*(\d{1,3}(?:,\d{3})*)',
            r'送料込[：:]\s*(\d{1,3}(?:,\d{3})*)'
        ]
        
        for pattern in price_patterns:
            price_match = re.search(pattern, page_text)
            if price_match:
                price = self.clean_price(price_match.group(1))
                if price and 100 <= price <= 3000000:
                    print(f"楽天価格抽出成功 (正規表現): {price}")
                    return price
        
        print("楽天価格抽出失敗")
        return None

    def _check_rakuten_stock(self, soup, page_text: str) -> str:
        """楽天市場の在庫状況を判定（改善版）"""
        page_text_lower = page_text.lower()
        
        # 在庫切れのキーワード
        sold_keywords = [
            '在庫切れ',
            '売り切れ',
            '完売',
            '品切れ',
            '売切れ',
            '在庫なし',
            'out of stock',
            'sold out'
        ]
        
        # 在庫ありのキーワード
        available_keywords = [
            '在庫あり',
            '購入',
            'カートに入れる',
            '買い物かごに入れる',
            '注文する',
            '購入手続き',
            'add to cart',
            'buy now'
        ]
        
        # 在庫切れチェック
        for keyword in sold_keywords:
            if keyword in page_text_lower:
                return 'Sold'
        
        # 在庫ありチェック
        for keyword in available_keywords:
            if keyword in page_text_lower:
                return 'Available'
        
        # ボタンテキストから判定
        buttons = soup.find_all(['button', 'a'], class_=re.compile(r'buy|cart|order|purchase'))
        for button in buttons:
            button_text = button.get_text().lower()
            if any(keyword in button_text for keyword in sold_keywords):
                return 'Sold'
            elif any(keyword in button_text for keyword in available_keywords):
                return 'Available'
        
        return 'Unknown'

    def _extract_rakuten_description(self, soup) -> str:
        """楽天市場の商品説明を抽出（シンプル実用版）"""
        print("🔍 楽天商品説明抽出開始")
        
        def clean_text(text):
            """テキストを整形する"""
            if not text:
                return ""
            # 改行と空白を整理
            text = re.sub(r'\n+', '\n', text)
            text = re.sub(r' +', ' ', text)
            text = re.sub(r'\t+', ' ', text)
            text = text.strip()
            return text
        
        # 1. 楽天市場の商品説明エリアを直接検索
        description_selectors = [
            # 楽天市場の実際の商品説明セレクター
            'div[class*="itemDescription"]',
            'div[class*="item-description"]',
            'div[class*="productDescription"]',
            'div[class*="product-description"]',
            'div[class*="description"]',
            'div[class*="detail"]',
            'div[class*="info"]',
            'div[class*="content"]',
            'div[class*="explanation"]',
            'div[class*="spec"]',
            'div[class*="feature"]',
            'div[class*="item"]',
            'div[class*="product"]',
            # 楽天市場の商品説明セクション
            'section[class*="description"]',
            'section[class*="detail"]',
            'section[class*="info"]',
            'section[class*="content"]',
            'section[class*="explanation"]',
            'section[class*="spec"]',
            'section[class*="feature"]',
            'section[class*="item"]',
            'section[class*="product"]',
            # 楽天市場の商品説明記事
            'article[class*="description"]',
            'article[class*="detail"]',
            'article[class*="info"]',
            'article[class*="content"]',
            'article[class*="explanation"]',
            'article[class*="spec"]',
            'article[class*="feature"]',
            'article[class*="item"]',
            'article[class*="product"]'
        ]
        
        for selector in description_selectors:
            try:
                elements = soup.select(selector)
                for elem in elements:
                    text = clean_text(elem.get_text())
                    if text and len(text) > 30:  # 最低30文字以上
                        print(f"✅ 楽天説明発見: {text[:100]}...")
                        return text
            except Exception as e:
                print(f"❌ 抽出エラー: {e}")
                continue
        
        # 2. 楽天市場の商品説明テキスト要素を検索
        try:
            text_elements = soup.find_all(['p', 'span', 'div'], class_=re.compile(r'description|detail|info|content|text|summary|explanation|spec|feature|item|product'))
            for elem in text_elements:
                text = clean_text(elem.get_text())
                if text and len(text) > 30:
                    print(f"✅ 楽天説明発見 (テキスト): {text[:100]}...")
                    return text
        except Exception as e:
            print(f"❌ テキスト抽出エラー: {e}")
        
        # 3. 楽天市場の商品説明を含む可能性のある要素を検索
        try:
            potential_elements = soup.find_all(['div', 'section', 'article', 'p', 'span'], class_=re.compile(r'description|detail|info|content|text|summary|explanation|spec|feature|item|product'))
            for elem in potential_elements:
                text = clean_text(elem.get_text())
                if text and len(text) > 50:  # より長いテキストを優先
                    print(f"✅ 楽天説明発見 (潜在): {text[:100]}...")
                    return text
        except Exception as e:
            print(f"❌ 潜在抽出エラー: {e}")
        
        # 4. 楽天市場の商品説明の最終検索
        try:
            all_text_elements = soup.find_all(['div', 'section', 'article', 'p', 'span', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6'])
            for elem in all_text_elements:
                text = clean_text(elem.get_text())
                if text and len(text) > 100:  # より長いテキストを優先
                    # 商品説明らしいキーワードを含むかチェック
                    if any(keyword in text for keyword in ['商品', '製品', '特徴', '仕様', '説明', '詳細', '機能', '用途', '使用方法', '注意事項', '材質', 'サイズ', '色', '重さ', '容量', '電源', 'バッテリー', '充電', '接続', '対応', '付属品', '保証', 'メーカー', 'ブランド', '型番', '品番', 'JAN', 'ISBN', '発売日', '製造国', '原産国']):
                        print(f"✅ 楽天説明発見 (最終): {text[:100]}...")
                        return text
        except Exception as e:
            print(f"❌ 最終抽出エラー: {e}")
        
        print("❌ 楽天商品説明抽出結果: 抽出できませんでした")
        return ''

    def _extract_rakuten_specifications(self, soup) -> list:
        """楽天市場の商品仕様を抽出"""
        specifications = []
        
        # 1. 商品仕様テーブル（Amazonと同じ方法）
        spec_tables = soup.find_all('table', class_=re.compile(r'spec|specification|detail|item|product'))
        for table in spec_tables:
            rows = table.find_all('tr')
            for row in rows:
                cells = row.find_all(['th', 'td'])
                if len(cells) >= 2:
                    name = cells[0].get_text().strip()
                    value = cells[1].get_text().strip()
                    if name and value and len(name) > 1 and len(value) > 1:
                        specifications.append({'name': name, 'value': value})
        
        # 2. 商品仕様のdl要素（Amazonと同じ方法）
        dl_elements = soup.find_all('dl')
        for dl in dl_elements:
            dts = dl.find_all('dt')
            dds = dl.find_all('dd')
            for i in range(min(len(dts), len(dds))):
                dt_text = dts[i].get_text().strip()
                dd_text = dds[i].get_text().strip()
                if dt_text and dd_text and len(dt_text) > 1 and len(dd_text) > 1:
                    specifications.append({'name': dt_text, 'value': dd_text})
        
        # 3. 商品仕様を含む可能性のある要素を検索（Amazonと同じ方法）
        spec_elements = soup.find_all(['div', 'section'], class_=re.compile(r'spec|specification|detail|feature|info'))
        for elem in spec_elements:
            text = elem.get_text().strip()
            if text and len(text) > 20:
                # 仕様らしいテキストを抽出
                lines = text.split('\n')
                for line in lines:
                    if ':' in line or '：' in line:
                        parts = re.split(r'[：:]', line, 1)
                        if len(parts) == 2:
                            name = parts[0].strip()
                            value = parts[1].strip()
                            if name and value and len(name) > 1 and len(value) > 1:
                                specifications.append({'name': name, 'value': value})
        
        return specifications

    def _extract_rakuten_images(self, soup) -> list:
        """楽天市場の商品画像を抽出（完全再構築版）"""
        images = []
        
        print("🔍 楽天画像抽出開始")
        
        # 1. 楽天市場の実際の構造に基づく画像抽出
        # 商品画像エリアを特定
        product_image_areas = [
            # 商品画像のメインエリア
            'div[class*="itemImage"]',
            'div[class*="productImage"]',
            'div[class*="item-image"]',
            'div[class*="product-image"]',
            'div[class*="mainImage"]',
            'div[class*="main-image"]',
            'div[class*="primaryImage"]',
            'div[class*="primary-image"]',
            # 商品画像ギャラリー
            'div[class*="gallery"]',
            'div[class*="thumbnail"]',
            'div[class*="subImage"]',
            'div[class*="sub-image"]',
            'div[class*="detailImage"]',
            'div[class*="detail-image"]',
            # 楽天市場特有の画像コンテナ
            'div[class*="item"]',
            'div[class*="product"]',
            'div[class*="image"]',
            'div[class*="photo"]',
            'div[class*="picture"]'
        ]
        
        for area_selector in product_image_areas:
            try:
                areas = soup.select(area_selector)
                for area in areas:
                    # エリア内のすべてのimg要素を取得
                    imgs = area.find_all('img')
                    for img in imgs:
                        # 複数の属性から画像URLを取得
                        src = (img.get('src') or 
                              img.get('data-src') or 
                              img.get('data-old-hires') or 
                              img.get('data-lazy-src') or
                              img.get('data-original') or
                              img.get('data-lazy') or
                              img.get('data-defer-src'))
                        
                        if src and self._is_valid_rakuten_image_url(src):
                            # URLを正規化
                            src = self._normalize_rakuten_image_url(src)
                            if src and src not in images:
                                images.append(src)
                                print(f"✅ 楽天画像発見: {src}")
            except Exception as e:
                print(f"❌ エリア抽出エラー: {e}")
                continue
        
        # 2. 直接的な画像要素の検索
        all_images = soup.find_all('img')
        print(f"📊 全画像要素数: {len(all_images)}")
        
        for img in all_images:
            try:
                # 複数の属性から画像URLを取得
                src = (img.get('src') or 
                      img.get('data-src') or 
                      img.get('data-old-hires') or 
                      img.get('data-lazy-src') or
                      img.get('data-original') or
                      img.get('data-lazy') or
                      img.get('data-defer-src'))
                
                if src and self._is_valid_rakuten_image_url(src):
                    # URLを正規化
                    src = self._normalize_rakuten_image_url(src)
                    if src and src not in images:
                        images.append(src)
                        print(f"✅ 楽天画像発見: {src}")
            except Exception as e:
                continue
        
        # 3. JavaScript内の画像URLを抽出
        scripts = soup.find_all('script')
        for script in scripts:
            if script.string:
                try:
                    # 楽天市場の画像URLパターンを検索
                    image_patterns = [
                        r'"(https://[^"]*\.(?:jpg|jpeg|png|gif|webp|png)[^"]*)"',
                        r"'(https://[^']*\.(?:jpg|jpeg|png|gif|webp|png)[^']*)'",
                        r'"(https://[^"]*rakuten[^"]*\.(?:jpg|jpeg|png|gif|webp|png)[^"]*)"',
                        r"'(https://[^']*rakuten[^']*\.(?:jpg|jpeg|png|gif|webp|png)[^']*)'",
                        r'"(https://[^"]*item[^"]*\.(?:jpg|jpeg|png|gif|webp|png)[^"]*)"',
                        r"'(https://[^']*item[^']*\.(?:jpg|jpeg|png|gif|webp|png)[^']*)'"
                    ]
                    
                    for pattern in image_patterns:
                        matches = re.findall(pattern, script.string, re.IGNORECASE)
                        for match in matches:
                            if self._is_valid_rakuten_image_url(match) and match not in images:
                                normalized_url = self._normalize_rakuten_image_url(match)
                                if normalized_url:
                                    images.append(normalized_url)
                                    print(f"✅ JS画像発見: {normalized_url}")
                except Exception as e:
                    continue
        
        # 4. 重複を除去し、高品質な画像を優先
        unique_images = []
        seen_urls = set()
        
        for img_url in images:
            if img_url not in seen_urls:
                # 高解像度画像を優先
                if any(keyword in img_url.lower() for keyword in ['large', 'high', 'detail', 'main', 'primary', 'original']):
                    unique_images.insert(0, img_url)
                else:
                    unique_images.append(img_url)
                seen_urls.add(img_url)
        
        print(f"🎯 楽天画像抽出完了: {len(unique_images)}枚")
        return unique_images[:12]  # 最大12枚まで
    
    def _is_valid_rakuten_image_url(self, url: str) -> bool:
        """楽天市場の有効な画像URLかチェック（厳密版）"""
        if not url or len(url) < 10:
            return False
        
        # 画像ファイル拡張子をチェック
        valid_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp']
        if not any(ext in url.lower() for ext in valid_extensions):
            return False
        
        url_lower = url.lower()
        
        # 無効なURLパターンを除外（大幅に拡張）
        invalid_patterns = [
            # ロゴ・アイコン関連
            'logo', 'icon', 'banner', 'ad', 'advertisement',
            'avatar', 'profile', 'user', 'member',
            'sprite', 'button', 'arrow', 'star', 'heart',
            'menu', 'nav', 'header', 'footer', 'sidebar',
            'loading', 'spinner', 'placeholder', 'dummy',
            '1x1', 'pixel', 'transparent', 'clear',
            'social', 'share', 'facebook', 'twitter',
            'instagram', 'youtube', 'tiktok',
            # バナー・広告関連（長方形画像の除外）
            'hp_bn', 'homepage_banner', 'top_banner', 'main_banner',
            'promo_banner', 'campaign_banner', 'sale_banner',
            'event_banner', 'special_banner', 'limited_banner',
            'new_banner', 'hot_banner', 'trend_banner',
            'recommend_banner', 'suggest_banner', 'featured_banner',
            'highlight_banner', 'showcase_banner', 'display_banner',
            'present_banner', 'introduce_banner', 'announce_banner',
            'notice_banner', 'info_banner', 'news_banner',
            'blog_banner', 'article_banner', 'review_banner',
            'comment_banner', 'rating_banner', 'star_banner',
            'score_banner', 'rank_banner', 'popular_banner',
            'category_banner', 'brand_banner', 'maker_banner',
            'manufacturer_banner', 'seller_banner', 'store_banner',
            'mall_banner', 'market_banner', 'plaza_banner',
            'shop_banner', 'event_banner', 'fair_banner',
            'exhibition_banner', 'show_banner', 'display_banner',
            'gift_banner', 'present_banner', 'bonus_banner',
            'reward_banner', 'prize_banner', 'limited_banner',
            'exclusive_banner', 'special_banner', 'premium_banner',
            'luxury_banner', 'eco_banner', 'green_banner',
            'organic_banner', 'natural_banner', 'healthy_banner',
            'safety_banner', 'security_banner', 'quality_banner',
            'certificate_banner', 'warranty_banner', 'return_banner',
            'exchange_banner', 'refund_banner', 'cancel_banner',
            'order_banner', 'track_banner', 'status_banner',
            'progress_banner', 'complete_banner', 'finish_banner',
            'start_banner', 'begin_banner', 'end_banner',
            'close_banner', 'open_banner', 'next_banner',
            'prev_banner', 'back_banner', 'forward_banner',
            'home_banner', 'search_banner', 'filter_banner',
            'sort_banner', 'view_banner', 'list_banner',
            'grid_banner', 'table_banner', 'form_banner',
            'input_banner', 'select_banner', 'check_banner',
            'radio_banner', 'toggle_banner', 'switch_banner',
            'slider_banner', 'progress_banner', 'bar_banner',
            'meter_banner', 'gauge_banner', 'indicator_banner',
            'alert_banner', 'warning_banner', 'error_banner',
            'success_banner', 'info_banner', 'empty_banner',
            'null_banner', 'none_banner', 'default_banner',
            'sample_banner', 'example_banner', 'demo_banner',
            'test_banner', 'mock_banner', 'dummy_banner',
            'fake_banner', 'virtual_banner', 'simulated_banner',
            'artificial_banner',
            # 楽天市場特有の除外パターン
            'rakuten_logo', 'rakuten_icon', 'rakuten_banner',
            'rakuten_ad', 'rakuten_social', 'rakuten_share',
            'rakuten_button', 'rakuten_menu', 'rakuten_nav',
            'rakuten_header', 'rakuten_footer', 'rakuten_sidebar',
            'rakuten_loading', 'rakuten_spinner', 'rakuten_placeholder',
            'rakuten_dummy', 'rakuten_1x1', 'rakuten_pixel',
            'rakuten_transparent', 'rakuten_clear',
            # カテゴリー・ナビゲーション関連
            'category', 'brand', 'maker', 'manufacturer', 'seller',
            'store', 'mall', 'market', 'plaza', 'shop',
            'event', 'fair', 'exhibition', 'show', 'display',
            'gift', 'present', 'bonus', 'reward', 'prize',
            'limited', 'exclusive', 'special', 'premium', 'luxury',
            'eco', 'green', 'organic', 'natural', 'healthy',
            'safety', 'security', 'quality', 'certificate', 'warranty',
            'return', 'exchange', 'refund', 'cancel', 'order',
            'track', 'status', 'progress', 'complete', 'finish',
            'start', 'begin', 'end', 'close', 'open',
            'next', 'prev', 'back', 'forward', 'home',
            'search', 'filter', 'sort', 'view', 'list',
            'grid', 'table', 'form', 'input', 'select',
            'check', 'radio', 'toggle', 'switch', 'slider',
            'progress', 'bar', 'meter', 'gauge', 'indicator',
            'alert', 'warning', 'error', 'success', 'info',
            'empty', 'null', 'none', 'default',
            'sample', 'example', 'demo', 'test', 'mock',
            'dummy', 'fake', 'virtual', 'simulated', 'artificial',
            # 楽天市場特有の除外キーワード
            'rakuten_category', 'rakuten_brand', 'rakuten_maker',
            'rakuten_manufacturer', 'rakuten_seller', 'rakuten_store',
            'rakuten_mall', 'rakuten_market', 'rakuten_plaza',
            'rakuten_shop', 'rakuten_event', 'rakuten_fair',
            'rakuten_exhibition', 'rakuten_show', 'rakuten_display',
            'rakuten_gift', 'rakuten_present', 'rakuten_bonus',
            'rakuten_reward', 'rakuten_prize', 'rakuten_limited',
            'rakuten_exclusive', 'rakuten_special', 'rakuten_premium',
            'rakuten_luxury', 'rakuten_eco', 'rakuten_green',
            'rakuten_organic', 'rakuten_natural', 'rakuten_healthy',
            'rakuten_safety', 'rakuten_security', 'rakuten_quality',
            'rakuten_certificate', 'rakuten_warranty', 'rakuten_return',
            'rakuten_exchange', 'rakuten_refund', 'rakuten_cancel',
            'rakuten_order', 'rakuten_track', 'rakuten_status',
            'rakuten_progress', 'rakuten_complete', 'rakuten_finish',
            'rakuten_start', 'rakuten_begin', 'rakuten_end',
            'rakuten_close', 'rakuten_open', 'rakuten_next',
            'rakuten_prev', 'rakuten_back', 'rakuten_forward',
            'rakuten_home', 'rakuten_search', 'rakuten_filter',
            'rakuten_sort', 'rakuten_view', 'rakuten_list',
            'rakuten_grid', 'rakuten_table', 'rakuten_form',
            'rakuten_input', 'rakuten_select', 'rakuten_check',
            'rakuten_radio', 'rakuten_toggle', 'rakuten_switch',
            'rakuten_slider', 'rakuten_bar', 'rakuten_meter',
            'rakuten_gauge', 'rakuten_indicator', 'rakuten_alert',
            'rakuten_warning', 'rakuten_error', 'rakuten_success',
            'rakuten_info', 'rakuten_empty', 'rakuten_null',
            'rakuten_none', 'rakuten_default', 'rakuten_sample',
            'rakuten_example', 'rakuten_demo', 'rakuten_test',
            'rakuten_mock', 'rakuten_fake', 'rakuten_virtual',
            'rakuten_simulated', 'rakuten_artificial',
            # その他の除外パターン
            'line', 'line_logo', 'line_icon', 'line_banner',
            'line_ad', 'line_social', 'line_share', 'line_button',
            'line_menu', 'line_nav', 'line_header', 'line_footer',
            'line_sidebar', 'line_loading', 'line_spinner',
            'line_placeholder', 'line_dummy', 'line_1x1',
            'line_pixel', 'line_transparent', 'line_clear',
            'shopping_r_34', 'furusato', 'lineBubble',
            'nu', '優', '初めての方', 'line', 'line_logo',
            'shopping_r_34', 'furusato', 'lineBubble'
        ]
        
        for pattern in invalid_patterns:
            if pattern in url_lower:
                return False
        
        # 楽天市場の実際の画像URLパターンを確認
        rakuten_domains = [
            'item.rakuten.co.jp',
            'image.rakuten.co.jp',
            'thumbnail.image.rakuten.co.jp',
            'thumbnail.image.rakuten.co.jp',
            'rakuten.co.jp'
        ]
        
        # 楽天市場のドメインかチェック
        is_rakuten_domain = any(domain in url_lower for domain in rakuten_domains)
        
        # 楽天市場の商品画像らしいURLパターンを確認
        product_patterns = [
            'item', 'product', 'goods', 'merchandise', 'commodity',
            'image', 'photo', 'picture', 'shot', 'view', 'detail',
            'closeup', 'macro', 'zoom', 'enlarge', 'main', 'primary',
            'principal', 'major', 'key', 'feature', 'highlight',
            'showcase', 'display', 'present'
        ]
        
        # 楽天市場のドメインまたは商品画像らしいパターンがあるかチェック
        has_product_pattern = any(pattern in url_lower for pattern in product_patterns)
        
        # 楽天市場のドメインか商品画像らしいパターンがある場合のみ許可
        if not (is_rakuten_domain or has_product_pattern):
            return False
        
        # 長方形のバナー画像を除外（アスペクト比チェック）
        # バナー画像の典型的なパターンを除外
        banner_patterns = [
            'hp_bn', 'homepage_banner', 'top_banner', 'main_banner',
            'promo_banner', 'campaign_banner', 'sale_banner',
            'event_banner', 'special_banner', 'limited_banner',
            'new_banner', 'hot_banner', 'trend_banner',
            'recommend_banner', 'suggest_banner', 'featured_banner',
            'highlight_banner', 'showcase_banner', 'display_banner',
            'present_banner', 'introduce_banner', 'announce_banner',
            'notice_banner', 'info_banner', 'news_banner',
            'blog_banner', 'article_banner', 'review_banner',
            'comment_banner', 'rating_banner', 'star_banner',
            'score_banner', 'rank_banner', 'popular_banner',
            'category_banner', 'brand_banner', 'maker_banner',
            'manufacturer_banner', 'seller_banner', 'store_banner',
            'mall_banner', 'market_banner', 'plaza_banner',
            'shop_banner', 'event_banner', 'fair_banner',
            'exhibition_banner', 'show_banner', 'display_banner',
            'gift_banner', 'present_banner', 'bonus_banner',
            'reward_banner', 'prize_banner', 'limited_banner',
            'exclusive_banner', 'special_banner', 'premium_banner',
            'luxury_banner', 'eco_banner', 'green_banner',
            'organic_banner', 'natural_banner', 'healthy_banner',
            'safety_banner', 'security_banner', 'quality_banner',
            'certificate_banner', 'warranty_banner', 'return_banner',
            'exchange_banner', 'refund_banner', 'cancel_banner',
            'order_banner', 'track_banner', 'status_banner',
            'progress_banner', 'complete_banner', 'finish_banner',
            'start_banner', 'begin_banner', 'end_banner',
            'close_banner', 'open_banner', 'next_banner',
            'prev_banner', 'back_banner', 'forward_banner',
            'home_banner', 'search_banner', 'filter_banner',
            'sort_banner', 'view_banner', 'list_banner',
            'grid_banner', 'table_banner', 'form_banner',
            'input_banner', 'select_banner', 'check_banner',
            'radio_banner', 'toggle_banner', 'switch_banner',
            'slider_banner', 'progress_banner', 'bar_banner',
            'meter_banner', 'gauge_banner', 'indicator_banner',
            'alert_banner', 'warning_banner', 'error_banner',
            'success_banner', 'info_banner', 'empty_banner',
            'null_banner', 'none_banner', 'default_banner',
            'sample_banner', 'example_banner', 'demo_banner',
            'test_banner', 'mock_banner', 'dummy_banner',
            'fake_banner', 'virtual_banner', 'simulated_banner',
            'artificial_banner'
        ]
        
        # バナー画像のパターンを除外
        if any(pattern in url_lower for pattern in banner_patterns):
            return False
        
        return True
    
    def _normalize_rakuten_image_url(self, url: str) -> str:
        """楽天市場の画像URLを正規化"""
        if not url:
            return url
        
        # 相対URLを絶対URLに変換
        if url.startswith('//'):
            url = 'https:' + url
        elif url.startswith('/'):
            url = 'https://item.rakuten.co.jp' + url
        
        # URLパラメータを整理
        if '?' in url:
            base_url, params = url.split('?', 1)
            # 重要なパラメータのみ保持
            important_params = []
            for param in params.split('&'):
                if any(key in param.lower() for key in ['size', 'width', 'height', 'quality', 'format']):
                    important_params.append(param)
            
            if important_params:
                url = base_url + '?' + '&'.join(important_params)
            else:
                url = base_url
        
        return url
    
    def _is_valid_image_url(self, url: str) -> bool:
        """有効な画像URLかチェック"""
        if not url or len(url) < 10:
            return False
        
        # 画像ファイル拡張子をチェック
        valid_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp']
        if not any(ext in url.lower() for ext in valid_extensions):
            return False
        
        # 無効なURLパターンを除外
        invalid_patterns = [
            'logo', 'icon', 'banner', 'ad', 'advertisement',
            'avatar', 'profile', 'user', 'member',
            'sprite', 'button', 'arrow', 'star', 'heart',
            'menu', 'nav', 'header', 'footer', 'sidebar',
            'loading', 'spinner', 'placeholder', 'dummy',
            '1x1', 'pixel', 'transparent', 'clear'
        ]
        
        url_lower = url.lower()
        for pattern in invalid_patterns:
            if pattern in url_lower:
                return False
        
        return True

    def _get_yahoo_shopping_info_detailed(self, url: str) -> Dict[str, Any]:
        """Yahoo!ショッピングの詳細な商品情報を取得"""
        try:
            response = self.session.get(url, timeout=10)
            if response.status_code != 200:
                return {'error': f'HTTP {response.status_code}'}
            
            soup = BeautifulSoup(response.content, 'html.parser')
            page_text = soup.get_text()
            
            # 商品名を抽出
            title = self._extract_yahoo_shopping_title(soup)
            
            # 価格を抽出
            price = self._extract_yahoo_shopping_price(soup, page_text)
            
            # 在庫状況を判定
            stock = self._check_yahoo_shopping_stock(soup, page_text)
            
            # 商品説明を抽出
            description = self._extract_yahoo_shopping_description(soup)
            
            # 商品説明に改行を追加
            description = self._add_line_breaks_to_description(description)
            
            # 商品仕様を抽出
            specifications = self._extract_yahoo_shopping_specifications(soup)
            
            # 画像URLを抽出
            images = self._extract_yahoo_shopping_images(soup)
            
            return {
                'title': title,
                'price': price,
                'stock': stock,
                'description': description,
                'specifications': specifications,
                'images': images,
                'site': 'yahoo_shopping',
                'error': None
            }
            
        except Exception as e:
            return {'error': str(e)}

    def _extract_yahoo_shopping_title(self, soup) -> str:
        """Yahoo!ショッピングの商品名を抽出"""
        title_candidates = []
        
        # 1. 商品タイトル（優先）
        title_elem = soup.find('h1', {'class': 'productTitle'})
        if title_elem:
            title_candidates.append(title_elem.get_text().strip())
        
        # 2. メタタグから抽出
        meta_title = soup.find('meta', {'property': 'og:title'})
        if meta_title:
            title_candidates.append(meta_title.get('content', '').strip())
        
        # 3. ページタイトルから抽出
        if soup.title:
            title_text = soup.title.get_text().strip()
            if title_text:
                title_candidates.append(title_text)
        
        # 最も長いタイトルを選択し、サイト名を除去
        if title_candidates:
            longest_title = max(title_candidates, key=len)
            
            # Yahooショッピング関連の文字を削除
            yahoo_patterns = [
                ' - Yahoo!ショッピング',
                ' - Yahooショッピング',
                'Yahoo!ショッピング',
                'Yahooショッピング',
                ' | Yahoo!ショッピング',
                ' | Yahooショッピング',
                '【Yahoo!ショッピング】',
                '【Yahooショッピング】'
            ]
            
            cleaned_title = longest_title
            for pattern in yahoo_patterns:
                cleaned_title = cleaned_title.replace(pattern, '')
            
            # その他の不要な文字列パターンを削除
            unwanted_patterns = [
                # 通販サイト関連
                '通販',
                'ネット通販',
                'オンラインショップ',
                'ショッピング',
                # キャンペーン・特典関連
                'ポイント.*倍',
                'ポイント10倍',
                'ポイント20倍',
                'ポイント30倍',
                'キャンペーン',
                '特典',
                'プレゼント',
                'ギフト',
                # カテゴリ関連
                '美容家電・ネイル用品',
                '美容家電',
                'ネイル用品',
                'クリスマス',
                'ギフト',
                'プレゼント',
                # その他の不要な文字列
                'の綺麗堂',
                '綺麗堂',
                '筆タイプ',
                '太字',
                '80色',
                'マーカーペン',
                'Ohuhu',
                'サンリオ×Ohuhu',
                # 区切り文字の後の不要な部分
                ' - 通販.*',
                ' | 通販.*',
                '【.*】.*',
                '（.*）.*'
            ]
            
            for pattern in unwanted_patterns:
                cleaned_title = re.sub(pattern, '', cleaned_title, flags=re.IGNORECASE)
            
            # 連続する空白や区切り文字を整理
            cleaned_title = re.sub(r'\s+', ' ', cleaned_title)  # 複数の空白を1つに
            cleaned_title = re.sub(r'[-\|]\s*$', '', cleaned_title)  # 末尾の区切り文字を削除
            cleaned_title = re.sub(r'^\s*[-\|]\s*', '', cleaned_title)  # 先頭の区切り文字を削除
            
            # 余分な空白を削除
            cleaned_title = cleaned_title.strip()
            
            return cleaned_title
        
        return ''

    def _extract_yahoo_shopping_price(self, soup, page_text: str) -> Optional[float]:
        """Yahoo!ショッピングの価格を抽出"""
        # 1. 価格要素を検索
        price_elem = soup.find('span', {'class': 'price'})
        if price_elem:
            price_text = price_elem.get_text().strip()
            return self.clean_price(price_text)
        
        # 2. 正規表現で価格を検索
        price_match = re.search(r'(\d{1,3}(?:,\d{3})*)円', page_text)
        if price_match:
            return self.clean_price(price_match.group(1))
        
        return None

    def _check_yahoo_shopping_stock(self, soup, page_text: str) -> str:
        """Yahoo!ショッピングの在庫状況を判定"""
        page_text_lower = page_text.lower()
        
        if '在庫切れ' in page_text_lower or '売り切れ' in page_text_lower:
            return 'Sold'
        elif '在庫あり' in page_text_lower or '購入' in page_text_lower:
            return 'Available'
        
        return 'Unknown'

    def _extract_yahoo_shopping_description(self, soup) -> str:
        """Yahoo!ショッピングの商品説明を抽出"""
        description_parts = []
        
        def clean_text(text):
            """テキストを整形する"""
            if not text:
                return ""
            # 改行と空白を整理
            text = re.sub(r'\n+', '\n', text)  # 複数の改行を1つに
            text = re.sub(r' +', ' ', text)    # 複数の空白を1つに
            text = re.sub(r'\t+', ' ', text)   # タブを空白に
            text = text.strip()
            return text
        
        def is_valid_description(text):
            """商品説明として有効かチェック（シンプル版）"""
            if not text or len(text) < 10:
                return False
            
            # 明らかに無効なもののみを除外
            exclude_keywords = [
                'この商品を購入された方のレビュー',
                'すべてのレビューを見る',
                'このショップのレビューを見る',
                'レビューを読み込んでるよー',
                '投稿日：',
                '評価',
                '購入者さん',
                'さん 代/男性',
                'さん 代/女性',
                'paypayステップ',
                '付与率',
                '獲得明細',
                'copyright',
                'all rights reserved'
            ]
            
            text_lower = text.lower()
            for keyword in exclude_keywords:
                if keyword in text_lower:
                    return False
            
            # 長すぎるテキスト（SEOキーワードの可能性）は除外
            if len(text) > 2000:
                return False
            
            # 基本的な商品説明らしいキーワードがあればOK
            valid_keywords = [
                '■', 'サイズ', '重量', '材質', '容量', '寸法', '仕様', '素材', '成分', 
                '規格', 'メーカー', '発売日', '対象年齢', 'キャラクター', '説明',
                '特徴', '詳細', 'スペック', '機能', '性能', '品質',
                '使用法', '使用方法', '注意事項', '備考', 'コメント', 'メモ',
                '色', 'カラー', 'デザイン', 'スタイル', 'タイプ', 'モデル',
                '対応機種', 'トレーニング', 'アプローチ', 'ジェル', '装着', '準備', '座る', 'バスタイム'
            ]
            
            return any(keyword in text for keyword in valid_keywords)
        
        # 1. 商品説明セクション（Yahoo!ショッピング特有のセレクター）
        description_selectors = [
            'div.productDescription',
            'div.product-description',
            'div.description',
            'div.item-description',
            'div.itemDescription',
            'div.product_description',
            'div.productDescription',
            'div[class*="description"]',
            'div[class*="detail"]',
            'div[class*="info"]'
        ]
        
        # 2. Yahoo!ショッピングの商品情報セクションを直接検索
        # 「商品情報」という見出しを探す
        info_headers = soup.find_all(['h1', 'h2', 'h3', 'h4'], string=re.compile(r'商品情報'))
        for header in info_headers:
            # 見出しの次の要素から商品情報を取得
            current = header.find_next_sibling()
            info_text = ""
            while current and current.name in ['div', 'p', 'ul', 'li']:
                text = clean_text(current.get_text())
                if text and len(text) > 10:
                    # 商品情報らしい内容かチェック（発送倉庫、種別、発売日、メーカーなど）
                    if any(keyword in text for keyword in ['発送倉庫', '種別', '発売日', 'メーカー', '対象年齢', '説明', 'カテゴリ', 'キャラクター', '登録日']):
                        info_text += text + "\n"
                current = current.find_next_sibling()
            
            if info_text:
                description_parts.append(info_text.strip())
                break
        
        # 3. 商品情報セクションの詳細情報を抽出
        # 商品情報の詳細テーブルやリストを検索
        info_sections = soup.find_all(['div', 'section'], class_=re.compile(r'product.*info|item.*info|product.*detail|item.*detail'))
        for section in info_sections:
            # テーブル形式の商品情報
            tables = section.find_all('table')
            for table in tables:
                rows = table.find_all('tr')
                for row in rows:
                    cells = row.find_all(['th', 'td'])
                    if len(cells) >= 2:
                        label = clean_text(cells[0].get_text())
                        value = clean_text(cells[1].get_text())
                        if label and value and len(label) > 1 and len(value) > 1:
                            # 重要な商品情報のみを抽出
                            important_labels = ['サイズ', '重量', '材質', '容量', '寸法', '仕様', '素材', '成分', '規格', 'メーカー', '発売日', '対象年齢', 'キャラクター']
                            if any(keyword in label for keyword in important_labels):
                                description_parts.append(f"{label}: {value}")
            
            # リスト形式の商品情報
            lists = section.find_all(['ul', 'ol'])
            for list_elem in lists:
                items = list_elem.find_all('li')
                for item in items:
                    text = clean_text(item.get_text())
                    if text and len(text) > 5:
                        # 商品情報らしい内容かチェック
                        if any(keyword in text for keyword in ['サイズ', '重量', '材質', '容量', '寸法', '仕様', '素材', '成分', '規格', 'メーカー', '発売日', '対象年齢', 'キャラクター']):
                            description_parts.append(text)
        
        # 4. Yahoo!ショッピングの商品情報を正規表現で抽出
        if not description_parts:
            # ページテキストを取得
            page_text = soup.get_text()
            # 商品情報のパターンを検索
            info_pattern = r'■発送倉庫:.*?■種別:.*?■発売日:.*?■メーカー:.*?■対象年齢:.*?■説明:.*?■カテゴリ_.*?■キャラクター:.*?■登録日:.*?'
            info_match = re.search(info_pattern, page_text, re.DOTALL)
            if info_match:
                info_text = clean_text(info_match.group(0))
                description_parts.append(info_text)
        
        for selector in description_selectors:
            elem = soup.select_one(selector)
            if elem:
                text = clean_text(elem.get_text())
                if text and len(text) > 10 and is_valid_description(text):
                    description_parts.append(text)
        
        # 2. 商品詳細テーブル
        detail_tables = soup.find_all('table', class_=re.compile(r'detail|spec|feature|info|data|item|product'))
        for table in detail_tables:
            rows = table.find_all('tr')
            for row in rows:
                cells = row.find_all(['th', 'td'])
                if len(cells) >= 2:
                    name = clean_text(cells[0].get_text())
                    value = clean_text(cells[1].get_text())
                    if name and value and len(name) > 1 and len(value) > 1:
                        description_parts.append(f"{name}: {value}")
        
        # 3. 商品特徴（箇条書き）
        feature_lists = soup.find_all(['ul', 'ol'], class_=re.compile(r'feature|point|benefit|list|item|spec|detail'))
        for feature_list in feature_lists:
            items = feature_list.find_all('li')
            for item in items:
                text = clean_text(item.get_text())
                if text and len(text) > 5:
                    description_parts.append(f"・{text}")
        
        # 4. 商品説明のメタタグ
        meta_desc = soup.find('meta', {'name': 'description'})
        if meta_desc:
            content = clean_text(meta_desc.get('content', ''))
            if content and len(content) > 10:
                description_parts.append(content)
        
        # 5. 商品詳細のdiv要素（より広範囲）
        detail_divs = soup.find_all('div', class_=re.compile(r'detail|description|explanation|info|spec|feature|item|product'))
        for div in detail_divs:
            text = clean_text(div.get_text())
            if is_valid_description(text) and text not in description_parts:
                description_parts.append(text)
        
        # 6. 商品仕様セクション
        spec_sections = soup.find_all(['section', 'div'], class_=re.compile(r'spec|specification|detail|item|product'))
        for section in spec_sections:
            text = clean_text(section.get_text())
            if is_valid_description(text) and text not in description_parts:
                description_parts.append(text)
        
        # 7. 商品情報のdl要素
        dl_elements = soup.find_all('dl')
        for dl in dl_elements:
            dts = dl.find_all('dt')
            dds = dl.find_all('dd')
            for i in range(min(len(dts), len(dds))):
                dt_text = clean_text(dts[i].get_text())
                dd_text = clean_text(dds[i].get_text())
                if dt_text and dd_text:
                    description_parts.append(f"{dt_text}: {dd_text}")
        
        # 最終的なテキスト整形（シンプル版）
        if description_parts:
            # 重複を除去し、有効な商品説明のみをフィルタリング
            unique_parts = []
            for part in description_parts:
                if part not in unique_parts and is_valid_description(part):
                    unique_parts.append(part)
            
            # 商品情報セクションを最優先
            for part in unique_parts:
                if any(keyword in part for keyword in ['■発送倉庫:', '■種別:', '■発売日:', '■メーカー:', '■対象年齢:', '■説明:', '■カテゴリ_', '■キャラクター:', '■登録日:']):
                    cleaned_part = clean_text(part)
                    return cleaned_part
            
            # 商品情報セクションがない場合は、有効な商品説明を結合
            valid_parts = []
            for part in unique_parts:
                cleaned_part = clean_text(part)
                if cleaned_part and len(cleaned_part) > 10:
                    valid_parts.append(cleaned_part)
            
            if valid_parts:
                # 最も長い有効な商品説明を返す
                longest_description = max(valid_parts, key=len)
                return longest_description
        
        return ''

    def _extract_yahoo_shopping_specifications(self, soup) -> list:
        """Yahoo!ショッピングの商品仕様を抽出"""
        specifications = []
        
        # 商品仕様テーブルを検索
        spec_tables = soup.find_all('table', class_=re.compile(r'spec|detail'))
        for table in spec_tables:
            rows = table.find_all('tr')
            for row in rows:
                cells = row.find_all(['th', 'td'])
                if len(cells) >= 2:
                    name = cells[0].get_text().strip()
                    value = cells[1].get_text().strip()
                    if name and value:
                        specifications.append({'name': name, 'value': value})
        
        return specifications

    def _extract_yahoo_shopping_images(self, soup) -> list:
        """Yahoo!ショッピングの商品画像を抽出"""
        images = []
        print(f"Yahoo!ショッピング画像抽出開始")
        
        # 除外すべき画像のキーワード（ロゴ、アイコン、ボタンなど）
        exclude_keywords = [
            'logo', 'icon', 'button', 'banner', 'ad', 'advertisement',
            'line', 'twitter', 'facebook', 'instagram', 'youtube',
            'credit', 'card', 'payment', 'shipping', 'delivery',
            'service', 'support', 'help', 'info', 'notice',
            'campaign', 'sale', 'discount', 'coupon', 'point',
            'member', 'login', 'register', 'account', 'cart',
            'wishlist', 'favorite', 'compare', 'share', 'print',
            'email', 'sms', 'phone', 'contact', 'chat',
            'faq', 'guide', 'manual', 'instruction', 'tutorial',
            'news', 'blog', 'article', 'review', 'comment',
            'rating', 'star', 'score', 'rank', 'popular',
            'new', 'hot', 'trend', 'recommend', 'suggest',
            'category', 'brand', 'maker', 'manufacturer', 'seller',
            'store', 'mall', 'market', 'plaza',
            'event', 'fair', 'exhibition', 'show', 'display',
            'gift', 'present', 'bonus', 'reward', 'prize',
            'limited', 'exclusive', 'special', 'premium', 'luxury',
            'eco', 'green', 'organic', 'natural', 'healthy',
            'safety', 'security', 'quality', 'certificate', 'warranty',
            'return', 'exchange', 'refund', 'cancel', 'order',
            'track', 'status', 'progress', 'complete', 'finish',
            'start', 'begin', 'end', 'close', 'open',
            'next', 'prev', 'back', 'forward', 'home',
            'menu', 'nav', 'breadcrumb', 'path', 'location',
            'search', 'filter', 'sort', 'view', 'list',
            'grid', 'table', 'form', 'input', 'select',
            'check', 'radio', 'toggle', 'switch', 'slider',
            'progress', 'bar', 'meter', 'gauge', 'indicator',
            'alert', 'warning', 'error', 'success', 'info',
            'loading', 'spinner', 'wait', 'busy', 'processing',
            'empty', 'null', 'none', 'default', 'placeholder',
            'sample', 'example', 'demo', 'test', 'mock',
            'dummy', 'fake', 'virtual', 'simulated', 'artificial',
            'nu', '優', '初めての方', 'line', 'line_logo',
            'shopping_r_34', 'furusato', 'lineBubble'
        ]
        
        # 商品画像らしいキーワード
        product_keywords = [
            'product', 'item', 'goods', 'merchandise', 'commodity',
            'image', 'photo', 'picture', 'shot', 'view',
            'detail', 'closeup', 'macro', 'zoom', 'enlarge',
            'main', 'primary', 'principal', 'major', 'key',
            'feature', 'highlight', 'showcase', 'display', 'present'
        ]
        
        # 1. 商品画像のimgタグを検索（より広範囲なセレクター）
        image_selectors = [
            'img[class*="product"]',
            'img[class*="image"]',
            'img[class*="photo"]',
            'img[class*="item"]',
            'img[class*="main"]',
            'img[class*="detail"]',
            'img[src*="image"]',
            'img[src*="photo"]',
            'img[src*="item"]',
            'img[alt*="商品"]',
            'img[alt*="product"]',
            'img[alt*="item"]'
        ]
        
        print(f"Yahoo!ショッピング: セレクターベースの画像検索開始")
        for selector in image_selectors:
            image_elements = soup.select(selector)
            print(f"Yahoo!ショッピング: セレクター '{selector}' で {len(image_elements)}個の要素を発見")
            for img in image_elements:
                src = img.get('src') or img.get('data-src') or img.get('data-original')
                if src and src not in images:
                    # 相対URLを絶対URLに変換
                    if src.startswith('//'):
                        src = 'https:' + src
                    elif src.startswith('/'):
                        src = 'https://store.shopping.yahoo.co.jp' + src
                    
                    # 除外キーワードチェック
                    src_lower = src.lower()
                    if any(exclude_key in src_lower for exclude_key in exclude_keywords):
                        print(f"Yahoo!ショッピング: 除外キーワードでスキップ: {src}")
                        continue
                    
                    # 商品画像らしいURLかチェック（条件を緩和）
                    if (not src.startswith('data:') and 
                        not 'placeholder' in src_lower and
                        not 'blank' in src_lower):
                        images.append(src)
                        print(f"Yahoo!ショッピング: 商品画像発見: {src}")
        
        # 2. メタタグから画像を取得
        meta_img = soup.find('meta', {'property': 'og:image'})
        if meta_img:
            src = meta_img.get('content', '')
            if src and src not in images:
                images.append(src)
                print(f"Yahoo!ショッピング: og:image発見: {src}")
        
        print(f"Yahoo!ショッピング: 最終抽出結果 - {len(images)}枚")
        return images[:10]  # 最大10枚まで
        
        # 3. 商品画像のギャラリー要素を検索（より厳密に）
        gallery_elements = soup.find_all(['div', 'ul', 'li'], class_=re.compile(r'gallery|image|photo|product'))
        for elem in gallery_elements:
            img_elements = elem.find_all('img')
            for img in img_elements:
                src = img.get('src') or img.get('data-src') or img.get('data-original')
                if src and src not in images:
                    # 相対URLを絶対URLに変換
                    if src.startswith('//'):
                        src = 'https:' + src
                    elif src.startswith('/'):
                        src = 'https://store.shopping.yahoo.co.jp' + src
                    
                    # 除外キーワードチェック
                    src_lower = src.lower()
                    if any(exclude_key in src_lower for exclude_key in exclude_keywords):
                        continue
                    
                    # プレースホルダー画像を除外
                    if not src.startswith('data:') and not 'placeholder' in src_lower and not 'blank' in src_lower:
                        images.append(src)
        
        return images[:10]  # 最大10枚まで

    def _get_mercari_info_detailed(self, url: str) -> Dict[str, Any]:
        """メルカリの詳細な商品情報を取得（Selenium使用）"""
        driver = None
        try:
            driver = webdriver.Chrome(options=self.chrome_options)
            driver.get(url)
            time.sleep(3)
            
            # 商品名を抽出
            title = self._extract_mercari_title_selenium(driver)
            
            # 価格を抽出
            price = self._extract_mercari_price_selenium(driver)
            
            # 在庫状況を判定
            stock = self._check_mercari_stock_selenium(driver)
            
            # 商品説明を抽出
            description = self._extract_mercari_description_selenium(driver)
            
            # 商品仕様を抽出
            specifications = self._extract_mercari_specifications_selenium(driver)
            
            # 画像URLを抽出
            images = self._extract_mercari_images_selenium(driver)
            
            return {
                'title': title,
                'price': price,
                'stock': stock,
                'description': description,
                'specifications': specifications,
                'images': images,
                'site': 'mercari',
                'error': None
            }
                
        except Exception as e:
            return {'error': str(e)}
        finally:
            if driver:
                driver.quit()

    def _extract_mercari_title_selenium(self, driver) -> str:
        """メルカリの商品名をSeleniumで抽出"""
        try:
            title_elem = driver.find_element(By.XPATH, "//h1[contains(@class, 'item-name')]")
            title = title_elem.text.strip()
            
            # メルカリ関連の文字を削除
            mercari_patterns = [
                ' - メルカリ',
                ' - メルカリショッピング',
                'メルカリ',
                'メルカリショッピング',
                ' | メルカリ',
                ' | メルカリショッピング',
                '【メルカリ】',
                '【メルカリショッピング】'
            ]
            
            for pattern in mercari_patterns:
                title = title.replace(pattern, '')
            
            return title.strip()
        except:
            try:
                title_elem = driver.find_element(By.XPATH, "//meta[@property='og:title']")
                title = title_elem.get_attribute('content').strip()
                
                # メルカリ関連の文字を削除
                mercari_patterns = [
                    ' - メルカリ',
                    ' - メルカリショッピング',
                    'メルカリ',
                    'メルカリショッピング',
                    ' | メルカリ',
                    ' | メルカリショッピング',
                    '【メルカリ】',
                    '【メルカリショッピング】'
                ]
                
                for pattern in mercari_patterns:
                    title = title.replace(pattern, '')
                
                return title.strip()
            except:
                return ''

    def _extract_mercari_description_selenium(self, driver) -> str:
        """メルカリの商品説明をSeleniumで抽出"""
        try:
            desc_elem = driver.find_element(By.XPATH, "//div[contains(@class, 'item-description')]")
            description_text = desc_elem.text.strip()
            
            # 商品コードや商品名を除去
            if description_text:
                description_text = re.sub(r'商品コード[：:]\s*【\d+】', '', description_text)
                description_text = re.sub(r'商品コード\s*\d+', '', description_text)
                description_text = re.sub(r'【\d+】', '', description_text)
                description_text = re.sub(r'\[\d+\]', '', description_text)
                description_text = re.sub(r'\(\d+\)', '', description_text)
                description_text = re.sub(r'商品名\s*【.*?】', '', description_text)
                description_text = re.sub(r'【.*?】', '', description_text)
                
                # 重複スペースを削除
                description_text = re.sub(r'\s{2,}', ' ', description_text.strip())
            
            return description_text
        except:
            return ''

    def _extract_mercari_specifications_selenium(self, driver) -> list:
        """メルカリの商品仕様をSeleniumで抽出"""
        specifications = []
        try:
            spec_elements = driver.find_elements(By.XPATH, "//div[contains(@class, 'item-detail')]//li")
            for elem in spec_elements:
                text = elem.text.strip()
                if ':' in text:
                    parts = text.split(':', 1)
                    if len(parts) == 2:
                        specifications.append({'name': parts[0].strip(), 'value': parts[1].strip()})
        except:
            pass
        return specifications

    def _extract_mercari_images_selenium(self, driver) -> list:
        """メルカリの商品画像をSeleniumで抽出（改善版）"""
        images = []
        try:
            # 1. 商品画像のセレクターを複数試行
            image_selectors = [
                "//img[contains(@class, 'item-image')]",
                "//img[contains(@class, 'product-image')]",
                "//img[contains(@class, 'main-image')]",
                "//img[contains(@class, 'gallery-image')]",
                "//img[contains(@class, 'slider-image')]",
                "//img[contains(@class, 'photo')]",
                "//img[contains(@class, 'picture')]",
                "//img[contains(@class, 'thumbnail')]",
                "//div[contains(@class, 'item-image')]//img",
                "//div[contains(@class, 'product-image')]//img",
                "//div[contains(@class, 'main-image')]//img",
                "//div[contains(@class, 'gallery')]//img",
                "//div[contains(@class, 'slider')]//img"
            ]
            
            for selector in image_selectors:
                try:
                    image_elements = driver.find_elements(By.XPATH, selector)
                    for img in image_elements:
                        src = img.get_attribute('src') or img.get_attribute('data-src') or img.get_attribute('data-lazy')
                        if src and self._is_mercari_product_image(src) and src not in images:
                            images.append(src)
                except:
                    continue
            
            # 2. 汎用的なimgタグから抽出
            if not images:
                all_images = driver.find_elements(By.TAG_NAME, "img")
                for img in all_images:
                    src = img.get_attribute('src') or img.get_attribute('data-src') or img.get_attribute('data-lazy')
                    if src and self._is_mercari_product_image(src) and src not in images:
                        images.append(src)
            
        except Exception as e:
            print(f"メルカリ画像抽出エラー: {e}")
        
        return images[:10]  # 最大10枚まで
    
    def _is_mercari_product_image(self, url: str) -> bool:
        """メルカリの商品画像かどうかを判定"""
        if not url:
            return False
        
        url_lower = url.lower()
        
        # メルカリのドメインをチェック
        mercari_domains = ['static.mercdn.net', 'mercdn.net', 'mercdn.com']
        if not any(domain in url_lower for domain in mercari_domains):
            return False
        
        # ノイズ画像を除外
        noise_patterns = [
            'logo', 'icon', 'banner', 'ad', 'advertisement', 'promo',
            'header', 'footer', 'nav', 'navigation', 'menu', 'button',
            'avatar', 'profile', 'user', 'member', 'seller',
            'star', 'rating', 'review', 'comment', 'social',
            'facebook', 'twitter', 'instagram', 'line', 'youtube',
            'play', 'pause', 'stop', 'next', 'prev', 'close',
            'loading', 'spinner', 'error', 'warning', 'info',
            'check', 'cross', 'plus', 'minus', 'arrow', 'back',
            'forward', 'up', 'down', 'left', 'right', 'search',
            'cart', 'bag', 'heart', 'like', 'share', 'bookmark',
            'print', 'download', 'upload', 'edit', 'delete',
            'save', 'cancel', 'submit', 'send', 'receive',
            'dummy', 'placeholder', 'default', 'empty', 'no-image'
        ]
        
        for pattern in noise_patterns:
            if pattern in url_lower:
                return False
        
        # 商品画像らしいパターンをチェック
        product_patterns = [
            'product', 'item', 'main', 'detail', 'gallery',
            'photo', 'picture', 'image', 'thumb', 'large',
            'medium', 'small', 'zoom', 'view', 'preview'
        ]
        
        for pattern in product_patterns:
            if pattern in url_lower:
                return True
        
        # サイズパラメータがある場合は商品画像の可能性が高い
        if any(param in url_lower for param in ['w=', 'h=', 'width=', 'height=', 'size=']):
            return True
        
        return False

    def _extract_price_generic(self, soup, page_text: str, site: str) -> Optional[float]:
        """汎用的な価格抽出"""
        if site == 'rakuma':
            # ラクマの価格パターンを複数試行
            price_match = re.search(r'¥(\d{1,3}(?:,\d{3})*)', page_text)
            if not price_match:
                price_match = re.search(r'(\d{1,3}(?:,\d{3})*)円', page_text)
            if not price_match:
                price_match = re.search(r'(\d{1,3}(?:,\d{3})*)', page_text)
            
            if price_match:
                price_value = self.clean_price(price_match.group(1))
                if price_value and price_value >= 100:  # 100円以上のみ有効
                    return price_value
            
            # 複数の価格が見つかった場合、最も大きな価格を返す
            all_prices = re.findall(r'¥(\d{1,3}(?:,\d{3})*)', page_text)
            if not all_prices:
                all_prices = re.findall(r'(\d{1,3}(?:,\d{3})*)円', page_text)
            if not all_prices:
                all_prices = re.findall(r'(\d{1,3}(?:,\d{3})*)', page_text)
            if not all_prices:
                # より大きな価格パターンも検索（10万円以上）
                all_prices = re.findall(r'(\d{1,3}(?:,\d{3}){2,})', page_text)
            
            if all_prices:
                valid_prices = []
                for price_str in all_prices:
                    price_value = self.clean_price(price_str)
                    if price_value and 100 <= price_value <= 500000:  # 100円〜50万円の範囲
                        valid_prices.append(price_value)
                
                if valid_prices:
                    # 最も多く出現する価格を取得（汎用的なアプローチ）
                    from collections import Counter
                    price_counts = Counter(valid_prices)
                    
                    # 出現回数が同じ場合は、より高い価格を優先
                    most_common = price_counts.most_common()
                    max_count = most_common[0][1]
                    
                    # 同じ出現回数の価格を取得
                    same_count_prices = [price for price, count in most_common if count == max_count]
                    
                    if len(same_count_prices) > 1:
                        # 同じ出現回数の場合は、より高い価格を返す
                        return max(same_count_prices)
                    else:
                        return same_count_prices[0]
            
            return None
        elif site == 'rakuten':
            # 楽天の価格パターンを複数試行（HTML属性優先）
            # まず、HTML属性から価格を抽出
            # 1. data-price属性
            price_elem = soup.find(attrs={'data-price': True})
            if price_elem:
                price_value = price_elem.get('data-price')
                if price_value and price_value.isdigit():
                    return float(price_value)
            
            # 2. ratPriceのinput要素
            price_elem = soup.find('input', {'id': 'ratPrice'})
            if price_elem:
                price_value = price_elem.get('value')
                if price_value and price_value.isdigit():
                    return float(price_value)
            
            # 3. name="price"のinput要素
            price_elem = soup.find('input', {'name': 'price'})
            if price_elem:
                price_value = price_elem.get('value')
                if price_value and price_value.isdigit():
                    return float(price_value)
            
            # 4. Schema.orgの価格情報
            price_elem = soup.find('meta', {'itemprop': 'price'})
            if price_elem:
                price_value = price_elem.get('content')
                if price_value and price_value.isdigit():
                    return float(price_value)
            
            # 5. 価格関連のHTML要素を検索
            price_elements = soup.find_all(['span', 'div', 'p'], class_=re.compile(r'price|Price|PRICE|lossleader'))
            for elem in price_elements:
                elem_text = elem.get_text()
                price_match = re.search(r'(\d{1,3}(?:,\d{3})*)円', elem_text)
                if price_match:
                    return self.clean_price(price_match.group(1))
            
            # 6. JavaScriptデータから価格を抽出
            price_match = re.search(r'"ratPrice":\s*"(\d+)"', page_text)
            if not price_match:
                # 別のJavaScriptデータパターンを試行
                price_match = re.search(r'ratPrice["\']?\s*:\s*["\']?(\d+)', page_text)
            
            # JavaScriptデータから価格が見つかった場合は、そのまま返す
            if price_match:
                return float(price_match.group(1))
            
            # 7. ページ全体から価格パターンを検索
            if not price_match:
                price_match = re.search(r'(\d{1,3}(?:,\d{3})*)円', page_text)
            if not price_match:
                price_match = re.search(r'¥(\d{1,3}(?:,\d{3})*)', page_text)
            if not price_match:
                price_match = re.search(r'(\d{1,3}(?:,\d{3})*)', page_text)
            
            if price_match:
                return self.clean_price(price_match.group(1))
            
                return None
        else:
            # 汎用的な価格抽出
            price_match = re.search(r'¥(\d{1,3}(?:,\d{3})*)', page_text)
            if not price_match:
                price_match = re.search(r'(\d{1,3}(?:,\d{3})*)円', page_text)
            if not price_match:
                price_match = re.search(r'(\d{1,3}(?:,\d{3})*)', page_text)
        
        if price_match:
            return self.clean_price(price_match.group(1))
            
        return None
    
    def _check_stock_generic(self, soup, page_text: str, site: str) -> str:
        """汎用的な在庫状況判定"""
        page_text_lower = page_text.lower()
        
        # 在庫切れのキーワード
        sold_keywords = ['売り切れ', '在庫切れ', 'sold out', 'out of stock', '品切れ']
        for keyword in sold_keywords:
            if keyword in page_text_lower:
                return 'Sold'
        
        # 在庫ありのキーワード
        available_keywords = ['在庫あり', 'available', '購入', 'buy', 'カートに入れる']
        for keyword in available_keywords:
            if keyword in page_text_lower:
                return 'Available'
        
        return 'Unknown'
    
    def _get_mercari_info_selenium(self, url: str) -> Dict[str, Any]:
        """メルカリの情報をSeleniumで取得"""
        driver = None
        try:
            driver = webdriver.Chrome(options=self.chrome_options)
            driver.get(url)
            time.sleep(2)
            
            # 在庫状況を判定
            stock = self._check_mercari_stock_selenium(driver)
            
            # 価格を抽出
            price = self._extract_mercari_price_selenium(driver)
            
            return {
                'price': price,
                'stock': stock,
                'site': 'mercari',
                'error': None
            }
                
        except Exception as e:
            print(f"メルカリSelenium処理エラー: {e}")
            return {'price': None, 'stock': 'Unknown', 'site': 'mercari', 'error': str(e)}
        finally:
            if driver:
                driver.quit()
    
    def _check_mercari_stock_selenium(self, driver) -> str:
        """メルカリの在庫状況をSeleniumで判定"""
        try:
            # 売り切れボタンを検索
            sold_button = driver.find_element(By.XPATH, "//button[contains(text(), '売り切れました')]")
            print("売り切れボタンを発見")
            return 'Sold'
        except NoSuchElementException:
            pass
        
        try:
            # 購入ボタンを検索
            buy_button = driver.find_element(By.XPATH, "//button[contains(text(), '購入手続き')]")
            print("購入ボタンを発見")
            return 'Available'
        except NoSuchElementException:
            pass
        
        # ページテキストから判定
        page_text = driver.page_source.lower()
        if '売り切れました' in page_text or '売り切れ' in page_text:
            print("売り切れキーワードを発見")
            return 'Sold'
        elif '購入手続き' in page_text or '購入' in page_text:
            print("購入キーワードを発見")
            return 'Available'
        else:
            print("判定不能")
            return 'Unknown'
    
    def _extract_mercari_price_selenium(self, driver) -> Optional[float]:
        """メルカリの価格をSeleniumで抽出"""
        try:
            # 1. まずメタタグから価格を抽出（優先）
            try:
                meta_elem = driver.find_element(By.XPATH, "//meta[@name='product:price:amount']")
                price_value = meta_elem.get_attribute('content')
                if price_value and price_value.isdigit():
                    price = float(price_value)
                    print(f"メタタグから価格抽出成功: {price}")
                    return price
            except:
                pass
            
            # 2. 価格クラスを含む要素を検索
            price_elements = driver.find_elements(By.XPATH, "//*[contains(@class, 'price') or contains(@class, 'Price')]")
            print(f"価格要素数: {len(price_elements)}")
            
            # 価格を抽出
            valid_prices = []
            
            for elem in price_elements:
                text = elem.text.strip()
                if text and '¥' in text:
                    # 価格パターンを検索
                    price_match = re.search(r'¥(\d{1,3}(?:,\d{3})*)', text)
                    if price_match:
                        price = float(price_match.group(1).replace(',', ''))
                        if 100 <= price <= 1000000:  # 100円〜100万円の範囲
                            valid_prices.append(price)
            
            if valid_prices:
                # 最も頻出する価格を返す
                from collections import Counter
                price_counts = Counter(valid_prices)
                most_common = price_counts.most_common(1)
                if most_common:
                    price = most_common[0][0]
                    count = most_common[0][1]
                    print(f"価格要素から価格抽出成功: {price} (出現回数: {count})")
                    return price
            
            print("価格が見つかりませんでした")
            return None
                
        except Exception as e:
            print(f"メルカリ価格抽出エラー: {e}")
            return None

    def _get_yahoo_auction_info_selenium(self, url: str) -> Dict[str, Any]:
        """Yahoo!オークションの詳細な商品情報を取得（Selenium使用）"""
        if not SELENIUM_AVAILABLE:
            print("⚠️ Seleniumが利用できません。通常のHTTPリクエストで試行します。")
            return self._get_yahoo_auction_info_detailed(url)
        
        driver = None
        try:
            print("🚀 ヤフオク Selenium取得開始...")
            
            # Chromeオプションを設定（JavaScriptを有効にする）
            chrome_options = Options()
            chrome_options.add_argument('--headless')
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument('--disable-web-security')
            chrome_options.add_argument('--disable-features=VizDisplayCompositor')
            chrome_options.add_argument('--window-size=1920,1080')
            chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
            chrome_options.add_argument('--disable-extensions')
            chrome_options.add_argument('--disable-plugins')
            # JavaScriptを有効にする（デフォルトで有効）
            # chrome_options.add_argument('--disable-javascript')  # この行をコメントアウト
            
            driver = webdriver.Chrome(options=chrome_options)
            driver.get(url)
            
            # ページの読み込み完了を待機（短縮）
            time.sleep(2)
            
            # 商品説明が読み込まれるまで追加で待機（短縮）
            try:
                # 商品説明要素が表示されるまで待機（短縮）
                driver.implicitly_wait(3)
                # 商品説明らしい要素を探して待機
                driver.find_element(By.CSS_SELECTOR, "div[class*='Description'], div[class*='description'], div[class*='ItemDetail'], div[class*='Content']")
            except NoSuchElementException:
                print("⚠️ 商品説明要素が見つかりませんでした。")
            
            # ページソースを取得
            page_source = driver.page_source
            soup = BeautifulSoup(page_source, 'html.parser')
            
            print("✅ ヤフオク Selenium取得完了")
            
            # 商品情報を抽出
            title = self._extract_yahoo_auction_title(soup)
            price = self._extract_yahoo_auction_price(soup, soup.get_text())
            stock = self._check_yahoo_auction_stock(soup, soup.get_text())
            
            # 商品説明は簡単版を優先的に試行
            description = self._extract_yahoo_auction_description_simple(soup)
            if not description:
                description = self._extract_yahoo_auction_description_selenium(soup)
            
            specifications = self._extract_yahoo_auction_specifications(soup)
            images = self._extract_yahoo_auction_images(soup)
            
            return {
                'title': title,
                'price': price,
                'stock': stock,
                'description': description,
                'specifications': specifications,
                'images': images,
                'site': 'yahoo_auction',
                'error': None
            }
            
        except Exception as e:
            print(f"❌ ヤフオク Selenium取得エラー: {e}")
            # フォールバック：通常のHTTPリクエストを試行
            return self._get_yahoo_auction_info_detailed(url)
        finally:
            if driver:
                driver.quit()

    def _get_yahoo_auction_info_detailed(self, url: str) -> Dict[str, Any]:
        """Yahoo!オークションの詳細な商品情報を取得"""
        try:
            response = self.session.get(url, timeout=10)
            if response.status_code != 200:
                return {'error': f'HTTP {response.status_code}'}
            
            soup = BeautifulSoup(response.content, 'html.parser')
            page_text = soup.get_text()
            
            # 商品名を抽出
            title = self._extract_yahoo_auction_title(soup)
            
            # 価格を抽出
            price = self._extract_yahoo_auction_price(soup, page_text)
            
            # 在庫状況を判定
            stock = self._check_yahoo_auction_stock(soup, page_text)
            
            # 商品説明を抽出（簡単版を優先）
            print("🔍 ヤフオク商品説明抽出開始...")
            description = self._extract_yahoo_auction_description_simple(soup)
            if not description:
                description = self._extract_yahoo_auction_description(soup)
            print(f"📝 抽出された商品説明: {description[:200] if description else 'なし'}...")
            
            # 商品仕様を抽出
            specifications = self._extract_yahoo_auction_specifications(soup)
            
            # 画像URLを抽出
            images = self._extract_yahoo_auction_images(soup)
            
            return {
                'title': title,
                'price': price,
                'stock': stock,
                'description': description,
                'specifications': specifications,
                'images': images,
                'site': 'yahoo_auction',
                'error': None
            }
            
        except Exception as e:
            return {'error': str(e)}

    def _extract_yahoo_auction_title(self, soup) -> str:
        """Yahoo!オークションの商品名を抽出（改善版）"""
        title_candidates = []
        
        # 1. 商品タイトル（優先）
        title_elem = soup.find('h1', {'class': 'ProductTitle'})
        if title_elem:
            title_candidates.append(title_elem.get_text().strip())
        
        # 2. 商品名クラス
        title_elem = soup.find('div', {'class': 'ProductTitle'})
        if title_elem:
            title_candidates.append(title_elem.get_text().strip())
        
        # 3. 新しいクラス名もチェック
        gv_title_elem = soup.find('span', class_=re.compile(r'gv-Heading_title'))
        if gv_title_elem:
            title_candidates.append(gv_title_elem.get_text().strip())
        
        # 4. メタタグから抽出
        meta_title = soup.find('meta', {'property': 'og:title'})
        if meta_title:
            title_candidates.append(meta_title.get('content', '').strip())
        
        # 5. タイトルタグ
        title_tag = soup.find('title')
        if title_tag:
            title_text = title_tag.get_text().strip()
            if title_text:
                title_candidates.append(title_text)
        
        # 6. 入力フィールドから商品名を取得（完全なテキスト）
        title_input = soup.find('input', {'name': 'title'})
        if title_input:
            title_value = title_input.get('value', '').strip()
            if title_value:
                title_candidates.append(title_value)
        
        # 7. テキストエリアから商品名を取得
        title_textarea = soup.find('textarea', {'name': 'title'})
        if title_textarea:
            title_value = title_textarea.get_text().strip()
            if title_value:
                title_candidates.append(title_value)
        
        # 最も長いタイトルを選択（完全なテキストを優先）
        if title_candidates:
            longest_title = max(title_candidates, key=len)
            
            # 不要な文字列を削除
            cleaned_title = longest_title
            
            # Yahooオークション関連の文字を削除
            yahoo_patterns = [
                ' - Yahoo!オークション',
                ' - Yahooオークション', 
                'Yahooオークション',
                'Yahoo!オークション',
                ' | Yahoo!オークション',
                ' | Yahooオークション'
            ]
            
            for pattern in yahoo_patterns:
                cleaned_title = cleaned_title.replace(pattern, '')
            
            # 余分な空白を削除
            cleaned_title = cleaned_title.strip()
            
            print(f"✅ 商品名を発見: {cleaned_title[:100]}...")
            return cleaned_title
        
        return ''

    def _extract_yahoo_auction_price(self, soup, page_text: str) -> Optional[float]:
        """Yahoo!オークションの価格を抽出"""
        # 1. 現在価格
        price_elem = soup.find('span', {'class': 'Price'})
        if price_elem:
            price_text = price_elem.get_text().strip()
            return self.clean_price(price_text)
        
        # 2. 価格クラス
        price_elem = soup.find('div', {'class': 'Price'})
        if price_elem:
            price_text = price_elem.get_text().strip()
            return self.clean_price(price_text)
        
        # 3. 正規表現で価格を検索
        price_match = re.search(r'(\d{1,3}(?:,\d{3})*)円', page_text)
        if price_match:
            return self.clean_price(price_match.group(1))
        
        return None

    def _check_yahoo_auction_stock(self, soup, page_text: str) -> str:
        """Yahoo!オークションの在庫状況を判定（改善版）"""
        page_text_lower = page_text.lower()
        
        print("🔍 ヤフオク在庫判定開始")
        
        # 1. オークション終了の明確なキーワードをチェック
        auction_ended_keywords = [
            'オークション終了',
            '落札済み',
            '入札受付終了',
            'このオークションは終了しました',
            'auction ended',
            'bid ended',
            'sold to',
            '落札者',
            '取引完了'
        ]
        
        for keyword in auction_ended_keywords:
            if keyword in page_text_lower:
                print(f"✅ オークション終了キーワード発見: {keyword}")
                return 'Sold'
        
        # 2. 入札中の明確なキーワードをチェック（入札・即決ボタン混在対応）
        auction_active_keywords = [
            '入札中',
            '現在の価格',
            '残り時間',
            'オークション中',
            '入札受付中',
            'bidding active',
            'current bid',
            'time left',
            'auction active',
            '入札する',
            '今すぐ落札',
            '即決価格',
            '現在価格',
            '即決',
            '落札',
            '購入',
            '買い物'
        ]
        
        for keyword in auction_active_keywords:
            if keyword in page_text_lower:
                print(f"✅ オークション進行中キーワード発見: {keyword}")
                return 'Available'
        
        # 3. ボタンの存在をチェック（入札・即決ボタン混在対応）
        try:
            # 入札ボタンと即決ボタンの存在をチェック
            bid_button = soup.find('button', string=re.compile(r'入札する|入札'))
            buy_now_button = soup.find('button', string=re.compile(r'今すぐ落札|即決|落札'))
            
            if bid_button or buy_now_button:
                print("✅ 入札・即決ボタンが存在するため、在庫ありと判定")
                return 'Available'
            
            # リンク形式のボタンもチェック
            bid_link = soup.find('a', string=re.compile(r'入札する|入札'))
            buy_now_link = soup.find('a', string=re.compile(r'今すぐ落札|即決|落札'))
            
            if bid_link or buy_now_link:
                print("✅ 入札・即決リンクが存在するため、在庫ありと判定")
                return 'Available'
                
        except Exception as e:
            print(f"⚠️ ボタンチェックエラー: {e}")
        
        # 4. セレクターベースの判定
        try:
            # ヤフオクのステータス表示要素を検索
            status_selectors = [
                '.Status',
                '.AuctionStatus',
                '.AuctionInfo',
                '.BidInfo',
                '.PriceInfo',
                '[class*="status"]',
                '[class*="auction"]',
                '[class*="bid"]',
                '[class*="price"]'
            ]
            
            for selector in status_selectors:
                elements = soup.select(selector)
                for elem in elements:
                    text = elem.get_text().strip().lower()
                    if text:
                        # 終了キーワードをチェック
                        for keyword in auction_ended_keywords:
                            if keyword in text:
                                print(f"✅ セレクターで終了キーワード発見: {keyword}")
                                return 'Sold'
                        
                        # 進行中キーワードをチェック
                        for keyword in auction_active_keywords:
                            if keyword in text:
                                print(f"✅ セレクターで進行中キーワード発見: {keyword}")
                                return 'Available'
        except Exception as e:
            print(f"❌ セレクターベース判定エラー: {e}")
        
        # 4. 価格情報から判定
        try:
            # 価格が表示されている場合はオークション中と判定
            price_patterns = [
                r'¥\s*(\d{1,3}(?:,\d{3})*)',
                r'(\d{1,3}(?:,\d{3})*)\s*円',
                r'現在価格[：:]\s*¥?\s*(\d{1,3}(?:,\d{3})*)',
                r'即決価格[：:]\s*¥?\s*(\d{1,3}(?:,\d{3})*)'
            ]
            
            for pattern in price_patterns:
                if re.search(pattern, page_text):
                    print("✅ 価格情報からオークション進行中と判定")
                    return 'Available'
        except Exception as e:
            print(f"❌ 価格ベース判定エラー: {e}")
        
        # 5. 時間情報から判定
        try:
            # 残り時間が表示されている場合はオークション中
            time_patterns = [
                r'残り\s*(\d+)\s*日',
                r'残り\s*(\d+)\s*時間',
                r'残り\s*(\d+)\s*分',
                r'(\d+)\s*日\s*(\d+)\s*時間',
                r'(\d+)\s*時間\s*(\d+)\s*分'
            ]
            
            for pattern in time_patterns:
                if re.search(pattern, page_text):
                    print("✅ 残り時間情報からオークション進行中と判定")
                    return 'Available'
        except Exception as e:
            print(f"❌ 時間ベース判定エラー: {e}")
        
        # 6. デフォルトは在庫切れとして判定（安全側に倒す）
        print("❌ 在庫状況が不明なため、在庫切れとして判定")
        return 'Sold'

    def _extract_yahoo_auction_specifications(self, soup) -> list:
        """Yahoo!オークションの商品仕様を抽出"""
        specifications = []
        
        # 商品仕様テーブルを検索
        spec_tables = soup.find_all('table', class_=re.compile(r'spec|detail|info'))
        for table in spec_tables:
            rows = table.find_all('tr')
            for row in rows:
                cells = row.find_all(['th', 'td'])
                if len(cells) >= 2:
                    name = cells[0].get_text().strip()
                    value = cells[1].get_text().strip()
                    if name and value:
                        specifications.append({'name': name, 'value': value})
        
        return specifications

    def _extract_yahoo_auction_images(self, soup) -> list:
        """Yahoo!オークションの商品画像を抽出（改善版）"""
        images = []
        
        def clean_image_url(url):
            """画像URLをクリーニング"""
            if not url:
                return None
            
            # 相対URLを絶対URLに変換
            if url.startswith('//'):
                url = 'https:' + url
            elif url.startswith('/'):
                url = 'https://auctions.yahoo.co.jp' + url
            
            return url
        
        # 1. メタタグから画像を取得（優先）
        meta_img = soup.find('meta', {'property': 'og:image'})
        if meta_img:
            src = meta_img.get('content', '')
            if src:
                cleaned_src = clean_image_url(src)
                if cleaned_src:
                    images.append(cleaned_src)
        
        # 2. 商品画像のimgタグを検索（より厳密に）
        img_elements = soup.find_all('img')
        
        for img in img_elements:
            src = img.get('src', '')
            if not src:
                continue
            
            # 画像ファイル拡張子をチェック
            if not re.search(r'\.(jpg|jpeg|png|gif|webp)', src, re.I):
                continue
            
            # Yahoo関連のURLのみを取得
            if any(domain in src.lower() for domain in ['yahoo', 'auctions.yahoo.co.jp', 'img.yahoo.co.jp']):
                cleaned_src = clean_image_url(src)
                if cleaned_src and cleaned_src not in images:
                    images.append(cleaned_src)
        
        # 3. data-src属性もチェック（遅延読み込み画像）
        for img in img_elements:
            data_src = img.get('data-src', '')
            if data_src and re.search(r'\.(jpg|jpeg|png|gif|webp)', data_src, re.I):
                if any(domain in data_src.lower() for domain in ['yahoo', 'auctions.yahoo.co.jp', 'img.yahoo.co.jp']):
                    cleaned_src = clean_image_url(data_src)
                    if cleaned_src and cleaned_src not in images:
                        images.append(cleaned_src)
        
        # 4. 重複を削除して最大10枚まで
        unique_images = []
        for img in images:
            if img not in unique_images:
                unique_images.append(img)
                if len(unique_images) >= 10:  # 最大10枚まで
                    break
        
        print(f"✅ ヤフオク画像抽出完了: {len(unique_images)}枚")
        return unique_images

    def _extract_yahoo_auction_description(self, soup) -> str:
        """Yahoo!オークションの商品説明を抽出（改善版）"""
        description_parts = []
        
        def clean_text(text):
            """テキストを整形する"""
            if not text:
                return ""
            # 改行と空白を整理
            text = re.sub(r'\n+', '\n', text)  # 複数の改行を1つに
            text = re.sub(r' +', ' ', text)    # 複数の空白を1つに
            text = re.sub(r'\t+', ' ', text)   # タブを空白に
            text = text.strip()
            return text
        
        def is_valid_description(text):
            """商品説明として有効かチェック（厳密版）"""
            if not text or len(text) < 10:  # 最小文字数を増加
                return False
            
            text_lower = text.lower()
            
            # 1. JavaScript関連のメッセージを除外
            js_keywords = [
                'javascriptの設定を有効にしてください',
                'すべての機能を利用するには',
                'javascriptが無効になっています',
                'このページを表示するには',
                'ブラウザの設定',
                'please enable javascript',
                'you can purchase it immediately',
                'we only sell genuine products',
                '確認する', '設定', '有効', '無効'
            ]
            
            for keyword in js_keywords:
                if keyword in text_lower:
                    return False
            
            # 2. オークション関連の不要なキーワード
            auction_keywords = [
                '入札履歴', '落札者', 'このオークションは終了しました',
                '入札受付終了', 'オークション終了', '残り時間',
                '現在価格', '即決価格', '開始価格', 'yahoo!オークション',
                'この商品を購入された方のレビュー', 'すべてのレビューを見る',
                'このショップのレビューを見る', '投稿日：', '購入者さん',
                'さん 代/男性', 'さん 代/女性', '商品番号', '出品日',
                '終了日', '配送方法', '支払い方法', '返品・交換',
                '注意事項', '免責事項', '入札', '落札', 'オークション',
                '評価', 'レビュー', 'カテゴリ', 'カテゴリー'
            ]
            
            for keyword in auction_keywords:
                if keyword in text_lower:
                    return False
            
            # 3. ナビゲーション・メニュー関連を除外
            nav_keywords = [
                'ホーム', 'ログイン', '会員登録', 'マイページ', 'お気に入り',
                'カート', 'ショッピング', '検索', 'フィルター', '並び替え',
                'ページ', '次へ', '前へ', 'トップ', '戻る', '進む',
                'メニュー', 'ナビ', 'リンク', 'ボタン', 'クリック'
            ]
            
            for keyword in nav_keywords:
                if keyword in text_lower:
                    return False
            
            # 4. 商品説明らしいキーワードが含まれているかチェック（必須）
            product_keywords = [
                '新品', '未使用', '未開封', '状態', '保管', 'コレクション',
                '使用', '特徴', '詳細', '商品', '説明', '内容', '仕様',
                '付属', '附属', '同梱', '含む', 'サイズ', '色', '材質',
                'ブランド', 'メーカー', '型番', 'シリアル', '保証', '保証書',
                '説明書', 'マニュアル', '箱', 'ケース', 'コンディション',
                '使用感', '汚れ', 'キズ', '傷', 'hermes', 'エルメス',
                '■', '・', '●', '※', '注意', 'ご注意'
            ]
            
            has_product_keyword = any(keyword in text_lower for keyword in product_keywords)
            if not has_product_keyword:
                return False
            
            # 5. 文字数制限（短すぎる、長すぎるテキストを除外）
            if len(text) < 20 or len(text) > 2000:
                return False
            
            # 6. 数字のみ、記号のみ、URLのみのテキストを除外
            if text.replace(' ', '').replace('\n', '').replace('\t', '').isdigit():
                return False
            
            if re.match(r'^[^\w\s]+$', text.replace(' ', '')):
                return False
            
            if 'http' in text_lower or 'www.' in text_lower:
                return False
            
            # 7. 商品説明らしい構造かチェック
            # ■や・で始まる項目があるかチェック
            has_structure = any(text.strip().startswith(marker) for marker in ['■', '・', '●', '-', '*'])
            if not has_structure and len(text) > 100:
                # 構造がない長いテキストは除外
                return False
            
            return True
        
        # 1. Yahoo!オークション特有の商品説明セクション（拡張版）
        description_selectors = [
            # Yahoo!オークションの実際のクラス名
            'span.gv-Heading_title--MgXtObZTEVUts8ZX5BGE',  # 商品説明タイトル
            'div[class*="gv-Heading"]',  # gv-Headingクラスを含む要素
            'div[class*="gv-"]',  # gv-で始まるクラス
            'div[class*="Heading"]',  # Headingを含むクラス
            'span[class*="Heading_title"]',  # Heading_titleを含むクラス
            
            # 従来のセレクター
            'div.ItemDescription',  # Yahoo!オークションの商品説明クラス
            'div.itemDescription',
            'div.ItemDescription__text',  # 新しいクラス名
            'div[data-testid="item-description"]',  # テストID
            'div.description',
            'div.item-description',
            'div.product-description',
            'div.productDescription',
            
            # 追加のセレクター
            'div[class*="Description"]',  # Descriptionを含むクラス
            'div[class*="description"]',  # descriptionを含むクラス
            'div[class*="ItemDetail"]',   # ItemDetailを含むクラス
            'div[class*="ProductDetail"]', # ProductDetailを含むクラス
            'div[class*="Content"]',      # Contentを含むクラス
            'div[class*="content"]',      # contentを含むクラス
            'div[class*="Text"]',         # Textを含むクラス
            'div[class*="text"]',         # textを含むクラス
            'section[class*="Description"]', # section要素もチェック
            'section[class*="description"]',
            'article[class*="Description"]', # article要素もチェック
            'article[class*="description"]'
        ]
        
        for selector in description_selectors:
            elem = soup.select_one(selector)
            if elem:
                text = clean_text(elem.get_text())
                if text and len(text) > 10 and is_valid_description(text):  # 最小文字数を緩和
                    description_parts.append(text)
                    print(f"✅ 商品説明を発見 (セレクター: {selector}): {text[:100]}...")  # デバッグ用
        
        # 2. 商品説明のテキストエリア
        textarea_elem = soup.find('textarea', {'name': 'description'})
        if textarea_elem:
            text = clean_text(textarea_elem.get_text())
            if text and len(text) > 20 and is_valid_description(text):
                description_parts.append(text)
        
        # 3. 商品説明のpre要素（フォーマット済みテキスト）
        pre_elem = soup.find('pre', class_=re.compile(r'description|item|product'))
        if pre_elem:
            text = clean_text(pre_elem.get_text())
            if text and len(text) > 20 and is_valid_description(text):
                description_parts.append(text)
        
        # 4. 商品説明のメタタグ（Yahoo!オークションではこれが主要な商品説明）
        meta_desc = soup.find('meta', {'name': 'description'})
        if meta_desc:
            content = clean_text(meta_desc.get('content', ''))
            if content:  # 文字数制限を削除
                description_parts.append(content)
        
        # 5. og:descriptionメタタグ
        og_desc = soup.find('meta', {'property': 'og:description'})
        if og_desc:
            content = clean_text(og_desc.get('content', ''))
            if content and content not in description_parts:
                description_parts.append(content)
        
        # 6. 商品説明のテキストエリア（より長い説明を取得）
        textarea_elem = soup.find('textarea', {'name': 'description'})
        if textarea_elem:
            text = clean_text(textarea_elem.get_text())
            if text and len(text) > 10:  # より短い説明も許可
                description_parts.append(text)
        
        # 7. 商品詳細のdiv要素（より具体的なセレクター）
        detail_divs = soup.find_all('div', class_=re.compile(r'ItemDescription|itemDescription|description|detail|explanation'))
        for div in detail_divs:
            # 親要素にオークション関連のクラスがないかチェック
            parent = div.parent
            parent_classes = parent.get('class', []) if parent else []
            parent_class_str = ' '.join(parent_classes).lower()
            
            # オークション関連のクラスが含まれていない場合のみ処理
            if not any(keyword in parent_class_str for keyword in ['auction', 'bid', 'price', 'seller', 'review']):
                text = clean_text(div.get_text())
                if text and len(text) > 20 and is_valid_description(text):
                    description_parts.append(text)
        
        # 8. 商品説明らしきテキストを含む要素を検索（フォールバック）
        if not description_parts:
            all_divs = soup.find_all('div')
            for div in all_divs:
                text = clean_text(div.get_text())
                if len(text) > 30 and len(text) < 2000:  # より長いテキストも許可
                    # 商品説明らしいキーワードが含まれているかチェック
                    if any(keyword in text for keyword in ['商品', '説明', '特徴', '仕様', '詳細', '内容', '新品', '未使用', '状態', 'コレクション', '保管', '使用']):
                        # オークション関連の不要なキーワードが含まれていないかチェック
                        if not any(keyword in text for keyword in ['入札', '落札', 'オークション', '終了', '開始', '残り時間', '現在価格', '即決価格']):
                            description_parts.append(text)
                            break
        
        # 9. より広範囲な商品説明検索
        if not description_parts:
            # すべてのテキスト要素を検索
            text_elements = soup.find_all(['p', 'div', 'span', 'td'])
            for elem in text_elements:
                text = clean_text(elem.get_text())
                if len(text) > 50 and len(text) < 3000:  # より長いテキストを許可
                    # 商品説明らしい内容かチェック
                    if any(keyword in text for keyword in ['新品', '未使用', '未開封', '状態', '保管', 'コレクション', '使用', '特徴', '詳細']):
                        # オークション関連の不要なキーワードが含まれていないかチェック
                        if not any(keyword in text for keyword in ['入札', '落札', 'オークション', '終了', '開始', '残り時間', '現在価格', '即決価格', 'Yahoo!オークション']):
                            description_parts.append(text)
                            break
        
        # 10. Yahoo!オークションの商品説明セクションを直接検索
        if not description_parts:
            # 「商品説明」という見出しを探す（複数の方法）
            desc_headers = soup.find_all(['h1', 'h2', 'h3', 'h4', 'span', 'div'], string=re.compile(r'商品説明'))
            
            # 新しいクラス名もチェック
            gv_headers = soup.find_all('span', class_=re.compile(r'gv-Heading_title'))
            desc_headers.extend(gv_headers)
            
            for header in desc_headers:
                # 見出しの次の要素を取得
                next_elem = header.find_next_sibling()
                if next_elem:
                    text = clean_text(next_elem.get_text())
                    if text and len(text) > 20 and is_valid_description(text):
                        description_parts.append(text)
                        print(f"✅ 商品説明を発見 (見出しの次の要素): {text[:100]}...")
                        break
                
                # 見出しの親要素の次の要素を取得
                parent = header.parent
                if parent:
                    next_sibling = parent.find_next_sibling()
                    if next_sibling:
                        text = clean_text(next_sibling.get_text())
                        if text and len(text) > 20 and is_valid_description(text):
                            description_parts.append(text)
                            print(f"✅ 商品説明を発見 (親要素の次の要素): {text[:100]}...")
                            break
                
                # 見出しを含むセクション全体を取得
                section = header.find_parent(['div', 'section', 'article'])
                if section:
                    section_text = clean_text(section.get_text())
                    if section_text and len(section_text) > 50 and is_valid_description(section_text):
                        description_parts.append(section_text)
                        print(f"✅ 商品説明を発見 (セクション全体): {section_text[:100]}...")
                        break
        
        # 11. より包括的な商品説明検索（新しいアプローチ）
        if not description_parts:
            # すべてのテキスト要素を検索して商品説明らしいものを探す
            all_elements = soup.find_all(['p', 'div', 'span', 'td', 'li'])
            for elem in all_elements:
                text = clean_text(elem.get_text())
                if len(text) > 20 and len(text) < 2000:  # 適切な長さのテキスト
                    # 商品説明らしいキーワードを含むかチェック
                    product_keywords = [
                        '新品', '未使用', '未開封', '状態', '保管', 'コレクション', 
                        '使用', '特徴', '詳細', '商品', '説明', '内容', '仕様',
                        '付属', '附属', '同梱', '含む', 'サイズ', '色', '材質',
                        'ブランド', 'メーカー', '型番', '型番', 'シリアル',
                        '保証', '保証書', '説明書', 'マニュアル', '箱', 'ケース'
                    ]
                    
                    # オークション関連の不要なキーワードをチェック
                    auction_keywords = [
                        '入札', '落札', 'オークション', '終了', '開始', '残り時間',
                        '現在価格', '即決価格', 'Yahoo!オークション', '出品者',
                        '評価', 'レビュー', 'この商品を購入された方のレビュー'
                    ]
                    
                    has_product_keyword = any(keyword in text for keyword in product_keywords)
                    has_auction_keyword = any(keyword in text for keyword in auction_keywords)
                    
                    if has_product_keyword and not has_auction_keyword:
                        description_parts.append(text)
                        print(f"✅ 商品説明を発見 (キーワード検索): {text[:100]}...")  # デバッグ用
                        break
        
        # 12. Yahoo!オークションの商品説明セクションをより詳細に検索
        if not description_parts:
            # 「商品説明」というテキストを含む要素を探す
            for elem in soup.find_all(['h1', 'h2', 'h3', 'h4', 'div', 'section']):
                if elem.get_text().strip() == '商品説明':
                    # この要素の次の要素から商品説明を取得
                    current = elem.find_next_sibling()
                    description_text = ""
                    while current and current.name in ['div', 'p', 'section']:
                        text = clean_text(current.get_text())
                        if text and len(text) > 10:
                            description_text += text + "\n\n"
                        current = current.find_next_sibling()
                    
                    if description_text:
                        description_parts.append(description_text.strip())
                        break
        
        # 12. Yahoo!オークションの商品説明セクションを直接特定
        if not description_parts:
            # 商品説明のspan要素を探す
            desc_span = soup.find('span', {'class': 'gv-Heading__title--MgXtObZTEVUts8ZX5BGE'})
            if desc_span and '商品説明' in desc_span.get_text():
                # 親要素を辿って商品説明セクションを特定
                parent = desc_span.parent
                if parent:
                    grandparent = parent.parent
                    if grandparent:
                        # 商品説明セクション全体のテキストを取得
                        all_text = clean_text(grandparent.get_text())
                        if all_text and len(all_text) > 50:
                            # 「商品説明」の部分を除去
                            all_text = all_text.replace('商品説明', '').strip()
                            if all_text:
                                description_parts.append(all_text)
        
        # 最終的なテキスト整形
        if description_parts:
            # 重複を除去
            unique_parts = []
            for part in description_parts:
                if part not in unique_parts:
                    unique_parts.append(part)
            
            # テキストを結合して最終整形
            final_text = '\n\n'.join(unique_parts)
            final_text = clean_text(final_text)
            
            # 商品コードや商品名を除去
            final_text = re.sub(r'商品コード[：:]\s*【\d+】', '', final_text)
            final_text = re.sub(r'商品コード\s*\d+', '', final_text)
            final_text = re.sub(r'【\d+】', '', final_text)
            final_text = re.sub(r'\[\d+\]', '', final_text)
            final_text = re.sub(r'\(\d+\)', '', final_text)
            final_text = re.sub(r'商品名\s*【.*?】', '', final_text)
            final_text = re.sub(r'【.*?】', '', final_text)
            
            # 重複スペースを削除
            final_text = re.sub(r'\s{2,}', ' ', final_text)
            
            # 過度な改行を削除
            final_text = re.sub(r'\n{3,}', '\n\n', final_text)
            
            return final_text
        
        return ''

    def _extract_yahoo_auction_description_selenium(self, soup) -> str:
        """Yahoo!オークションの商品説明を抽出（Selenium用・改善版）"""
        description_parts = []
        
        def clean_text(text):
            """テキストを整形する"""
            if not text:
                return ""
            # 改行と空白を整理
            text = re.sub(r'\n+', '\n', text)
            text = re.sub(r' +', ' ', text)
            text = re.sub(r'\t+', ' ', text)
            text = text.strip()
            return text
        
        def is_valid_description(text):
            """商品説明として有効かチェック（厳密版）"""
            if not text or len(text) < 10:  # 最小文字数を増加
                return False
            
            text_lower = text.lower()
            
            # 1. JavaScript関連のメッセージを除外
            js_keywords = [
                'javascriptの設定を有効にしてください',
                'すべての機能を利用するには',
                'javascriptが無効になっています',
                'このページを表示するには',
                'ブラウザの設定',
                'please enable javascript',
                'you can purchase it immediately',
                'we only sell genuine products',
                '確認する', '設定', '有効', '無効'
            ]
            
            for keyword in js_keywords:
                if keyword in text_lower:
                    return False
            
            # 2. オークション関連の不要なキーワード
            auction_keywords = [
                '入札履歴', '落札者', 'このオークションは終了しました',
                '入札受付終了', 'オークション終了', '残り時間',
                '現在価格', '即決価格', '開始価格', 'yahoo!オークション',
                'この商品を購入された方のレビュー', 'すべてのレビューを見る',
                'このショップのレビューを見る', '投稿日：', '購入者さん',
                'さん 代/男性', 'さん 代/女性', '商品番号', '出品日',
                '終了日', '配送方法', '支払い方法', '返品・交換',
                '注意事項', '免責事項', '入札', '落札', 'オークション',
                '評価', 'レビュー', 'カテゴリ', 'カテゴリー'
            ]
            
            for keyword in auction_keywords:
                if keyword in text_lower:
                    return False
            
            # 3. ナビゲーション・メニュー関連を除外
            nav_keywords = [
                'ホーム', 'ログイン', '会員登録', 'マイページ', 'お気に入り',
                'カート', 'ショッピング', '検索', 'フィルター', '並び替え',
                'ページ', '次へ', '前へ', 'トップ', '戻る', '進む',
                'メニュー', 'ナビ', 'リンク', 'ボタン', 'クリック'
            ]
            
            for keyword in nav_keywords:
                if keyword in text_lower:
                    return False
            
            # 4. 商品説明らしいキーワードが含まれているかチェック（必須）
            product_keywords = [
                '新品', '未使用', '未開封', '状態', '保管', 'コレクション',
                '使用', '特徴', '詳細', '商品', '説明', '内容', '仕様',
                '付属', '附属', '同梱', '含む', 'サイズ', '色', '材質',
                'ブランド', 'メーカー', '型番', 'シリアル', '保証', '保証書',
                '説明書', 'マニュアル', '箱', 'ケース', 'コンディション',
                '使用感', '汚れ', 'キズ', '傷', 'hermes', 'エルメス',
                '■', '・', '●', '※', '注意', 'ご注意'
            ]
            
            has_product_keyword = any(keyword in text_lower for keyword in product_keywords)
            if not has_product_keyword:
                return False
            
            # 5. 文字数制限（短すぎる、長すぎるテキストを除外）
            if len(text) < 20 or len(text) > 2000:
                return False
            
            # 6. 数字のみ、記号のみ、URLのみのテキストを除外
            if text.replace(' ', '').replace('\n', '').replace('\t', '').isdigit():
                return False
            
            if re.match(r'^[^\w\s]+$', text.replace(' ', '')):
                return False
            
            if 'http' in text_lower or 'www.' in text_lower:
                return False
            
            # 7. 商品説明らしい構造かチェック
            # ■や・で始まる項目があるかチェック
            has_structure = any(text.strip().startswith(marker) for marker in ['■', '・', '●', '-', '*'])
            if not has_structure and len(text) > 100:
                # 構造がない長いテキストは除外
                return False
            
            return True
        
        print("🔍 ヤフオク商品説明抽出（Selenium版）開始...")
        
        # 1. 商品説明の主要セレクター（Selenium用・拡張版）
        description_selectors = [
            # Yahoo!オークションの実際のクラス名
            'span.gv-Heading_title--MgXtObZTEVUts8ZX5BGE',  # 商品説明タイトル
            'div[class*="gv-Heading"]',  # gv-Headingクラスを含む要素
            'div[class*="gv-"]',  # gv-で始まるクラス
            'div[class*="Heading"]',  # Headingを含むクラス
            'span[class*="Heading_title"]',  # Heading_titleを含むクラス
            
            # 従来のセレクター
            'div.ItemDescription',
            'div.itemDescription', 
            'div.ItemDescription__text',
            'div[data-testid="item-description"]',
            'div.description',
            'div.item-description',
            'div.product-description',
            'div.productDescription',
            'div[class*="Description"]',
            'div[class*="description"]',
            'div[class*="ItemDetail"]',
            'div[class*="ProductDetail"]',
            'div[class*="Content"]',
            'div[class*="content"]',
            'div[class*="Text"]',
            'div[class*="text"]',
            'section[class*="Description"]',
            'section[class*="description"]',
            'article[class*="Description"]',
            'article[class*="description"]',
            
            # 追加のセレクター
            'div[class*="Detail"]',
            'div[class*="detail"]',
            'div[class*="Info"]',
            'div[class*="info"]',
            'div[class*="Spec"]',
            'div[class*="spec"]',
            'div[class*="Comment"]',
            'div[class*="comment"]',
            'div[class*="Note"]',
            'div[class*="note"]'
        ]
        
        for selector in description_selectors:
            elements = soup.select(selector)
            for elem in elements:
                text = clean_text(elem.get_text())
                if text and len(text) > 10 and is_valid_description(text):
                    description_parts.append(text)
                    print(f"✅ 商品説明を発見 (Selenium版・セレクター: {selector}): {text[:100]}...")
        
        # 2. 商品説明見出しからの検索（Selenium用）
        if not description_parts:
            print("🔍 商品説明見出しからの検索を実行...")
            # 「商品説明」という見出しを探す（複数の方法）
            desc_headers = soup.find_all(['h1', 'h2', 'h3', 'h4', 'span', 'div'], string=re.compile(r'商品説明'))
            
            # 新しいクラス名もチェック
            gv_headers = soup.find_all('span', class_=re.compile(r'gv-Heading_title'))
            desc_headers.extend(gv_headers)
            
            for header in desc_headers:
                print(f"🔍 見出しを発見: {header.get_text()}")
                
                # 見出しの次の要素を取得
                next_elem = header.find_next_sibling()
                if next_elem:
                    text = clean_text(next_elem.get_text())
                    if text and len(text) > 20 and is_valid_description(text):
                        description_parts.append(text)
                        print(f"✅ 商品説明を発見 (見出しの次の要素): {text[:100]}...")
                        break
                
                # 見出しの親要素の次の要素を取得
                parent = header.parent
                if parent:
                    next_sibling = parent.find_next_sibling()
                    if next_sibling:
                        text = clean_text(next_sibling.get_text())
                        if text and len(text) > 20 and is_valid_description(text):
                            description_parts.append(text)
                            print(f"✅ 商品説明を発見 (親要素の次の要素): {text[:100]}...")
                            break
                
                # 見出しを含むセクション全体を取得
                section = header.find_parent(['div', 'section', 'article'])
                if section:
                    section_text = clean_text(section.get_text())
                    if section_text and len(section_text) > 50 and is_valid_description(section_text):
                        description_parts.append(section_text)
                        print(f"✅ 商品説明を発見 (セクション全体): {section_text[:100]}...")
                        break
        
        # 3. より包括的な検索（Selenium用・厳密版）
        if not description_parts:
            print("🔍 包括的検索を実行（厳密版）...")
            all_elements = soup.find_all(['p', 'div', 'span', 'td', 'li', 'section', 'article'])
            for elem in all_elements:
                text = clean_text(elem.get_text())
                
                # 厳密な検証を使用
                if is_valid_description(text):
                    description_parts.append(text)
                    print(f"✅ 商品説明を発見 (Selenium版・厳密検証): {text[:100]}...")
                    break
                else:
                    print(f"❌ 除外されたテキスト: {text[:50]}...")
        
        # 3. 最終的なテキスト整形
        if description_parts:
            # 重複を除去
            unique_parts = []
            for part in description_parts:
                if part not in unique_parts:
                    unique_parts.append(part)
            
            # テキストを結合して最終整形
            final_text = '\n\n'.join(unique_parts)
            final_text = clean_text(final_text)
            
            # 不要なパターンを除去
            final_text = re.sub(r'商品コード[：:]\s*【\d+】', '', final_text)
            final_text = re.sub(r'商品コード\s*\d+', '', final_text)
            final_text = re.sub(r'【\d+】', '', final_text)
            final_text = re.sub(r'\[\d+\]', '', final_text)
            final_text = re.sub(r'\(\d+\)', '', final_text)
            final_text = re.sub(r'商品名\s*【.*?】', '', final_text)
            final_text = re.sub(r'【.*?】', '', final_text)
            
            # 重複スペースを削除
            final_text = re.sub(r'\s{2,}', ' ', final_text)
            
            # 過度な改行を削除
            final_text = re.sub(r'\n{3,}', '\n\n', final_text)
            
            print(f"✅ 最終的な商品説明: {final_text[:200]}...")
            return final_text
        
        print("❌ 商品説明が見つかりませんでした")
        return ''

    def _extract_yahoo_auction_description_simple(self, soup) -> str:
        """Yahoo!オークションの商品説明を抽出（最初のシンプル版）"""
        print("🔍 ヤフオク商品説明抽出（シンプル版）開始...")
        
        # 1. 最もシンプルな方法：商品説明という文字を含む要素の次の要素
        desc_elements = soup.find_all(text=re.compile(r'商品説明'))
        for desc_text in desc_elements:
            parent = desc_text.parent
            if parent:
                # 親要素の次の兄弟要素を取得
                next_sibling = parent.find_next_sibling()
                if next_sibling:
                    text = next_sibling.get_text().strip()
                    if text and len(text) > 10:
                        print(f"✅ 商品説明を発見（シンプル版）: {text[:100]}...")
                        return text
                
                # 親要素を含むセクション全体を取得（完全なテキストを取得）
                section = parent.find_parent(['div', 'section', 'article'])
                if section:
                    section_text = section.get_text().strip()
                    if section_text and len(section_text) > 50:
                        print(f"✅ 商品説明を発見（セクション全体）: {section_text[:100]}...")
                        return section_text
        
        # 2. ■で始まるテキストを探す（商品説明の典型的なパターン）- 複数行対応・拡張版
        all_text = soup.get_text()
        lines = all_text.split('\n')
        description_lines = []
        
        # ■で始まる行を収集
        for line in lines:
            line = line.strip()
            if line.startswith('■') and len(line) > 5:
                description_lines.append(line)
        
        # ■で始まらないが商品説明らしい行も収集
        for line in lines:
            line = line.strip()
            if line and not line.startswith('■') and len(line) > 10:
                # 汎用的な商品説明らしいキーワードが含まれているかチェック
                if any(keyword in line for keyword in ['ブランド', 'サイズ', '素材', 'コンディション', '使用感', '汚れ', '状態', '特徴', '詳細', '新品', '未使用', '付属', '同梱']):
                    description_lines.append(line)
        
        if description_lines:
            # 複数の行をまとめる
            full_description = '\n'.join(description_lines)
            print(f"✅ 商品説明を発見（■パターン・複数行・拡張版）: {full_description[:100]}...")
            return full_description
        
        # 3. メタタグから商品説明を取得（最もシンプル）
        meta_desc = soup.find('meta', {'name': 'description'})
        if meta_desc:
            content = meta_desc.get('content', '').strip()
            if content and len(content) > 10:
                print(f"✅ 商品説明を発見（メタタグ）: {content[:100]}...")
                return content
        
        # 4. og:descriptionメタタグ
        og_desc = soup.find('meta', {'property': 'og:description'})
        if og_desc:
            content = og_desc.get('content', '').strip()
            if content and len(content) > 10:
                print(f"✅ 商品説明を発見（og:description）: {content[:100]}...")
                return content
        
        # 5. テキストエリアから商品説明を取得（完全なテキスト）
        textarea_elem = soup.find('textarea', {'name': 'description'})
        if textarea_elem:
            text = textarea_elem.get_text().strip()
            if text and len(text) > 10:
                print(f"✅ 商品説明を発見（テキストエリア）: {text[:100]}...")
                return text
        
        # 6. pre要素から商品説明を取得（フォーマット済みテキスト）
        pre_elem = soup.find('pre')
        if pre_elem:
            text = pre_elem.get_text().strip()
            if text and len(text) > 20 and ('■' in text or 'ブランド' in text or 'サイズ' in text):
                print(f"✅ 商品説明を発見（pre要素）: {text[:100]}...")
                return text
        
        # 7. 最も長いテキストブロックを取得（フォールバック・拡張版）
        text_blocks = []
        for elem in soup.find_all(['div', 'p', 'span', 'section', 'article']):
            text = elem.get_text().strip()
            if text and 50 < len(text) < 5000:  # より長いテキストも許可
                # 汎用的な商品説明らしいキーワードが含まれているかチェック
                if any(keyword in text for keyword in ['■', 'ブランド', 'サイズ', '素材', 'コンディション', '使用感', '汚れ', '状態', '特徴', '詳細', '新品', '未使用', '付属', '同梱']):
                    text_blocks.append(text)
        
        if text_blocks:
            # 最も長いテキストを選択
            longest_text = max(text_blocks, key=len)
            print(f"✅ 商品説明を発見（最長テキスト）: {longest_text[:100]}...")
            return longest_text
        
        # 8. より包括的な検索（商品説明セクション全体）
        all_text = soup.get_text()
        # 商品説明らしい部分を抽出
        lines = all_text.split('\n')
        description_parts = []
        
        in_description_section = False
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # 商品説明の開始を検出
            if any(keyword in line for keyword in ['商品説明', '商品詳細', '説明', '詳細']):
                in_description_section = True
                continue
            
            # 商品説明セクション内のテキストを収集
            if in_description_section:
                # セクション終了を検出
                if any(keyword in line for keyword in ['入札', '落札', 'オークション', '評価', 'レビュー', 'カテゴリ', '配送', '支払い']):
                    break
                
                # 汎用的な商品説明らしいテキストを追加
                if any(keyword in line for keyword in ['■', '・', '●', 'ブランド', 'サイズ', '素材', 'コンディション', '使用感', '汚れ', '状態', '新品', '未使用', '付属', '同梱']):
                    description_parts.append(line)
        
        if description_parts:
            full_description = '\n'.join(description_parts)
            print(f"✅ 商品説明を発見（包括的検索）: {full_description[:100]}...")
            return full_description
        
        print("❌ 商品説明が見つかりませんでした（シンプル版）")
        return ''

    def _extract_paypay_description(self, soup) -> str:
        """PayPayフリマの商品説明を抽出"""
        description_parts = []
        
        def clean_text(text):
            """テキストを整形する"""
            if not text:
                return ""
            # 改行と空白を整理
            text = re.sub(r'\n+', '\n', text)  # 複数の改行を1つに
            text = re.sub(r' +', ' ', text)    # 複数の空白を1つに
            text = re.sub(r'\t+', ' ', text)   # タブを空白に
            text = text.strip()
            return text
        
        def is_valid_description(text):
            """商品説明として有効かチェック"""
            if not text or len(text) < 10:
                return False
            
            # 不要なキーワードを除外
            exclude_keywords = [
                'この商品を購入された方のレビュー',
                'すべてのレビューを見る',
                'このショップのレビューを見る',
                'レビューを読み込んでるよー',
                '投稿日：',
                '評価',
                '購入者さん',
                'さん 代/男性',
                'さん 代/女性',
                'PayPay',
                'フリマ',
                '出品者',
                '購入者'
            ]
            
            for keyword in exclude_keywords:
                if keyword in text:
                    return False
            
            return True
        
        # 1. 商品説明セクション（PayPayフリマ特有のセレクター）
        description_selectors = [
            'div.itemDescription',
            'div.item-description',
            'div.description',
            'div.product-description',
            'div.productDescription',
            'div[class*="description"]',
            'div[class*="detail"]',
            'div[class*="info"]',
            'div[class*="item"]',
            'div[class*="product"]'
        ]
        
        for selector in description_selectors:
            elem = soup.select_one(selector)
            if elem:
                text = clean_text(elem.get_text())
                if text and len(text) > 10 and is_valid_description(text):
                    description_parts.append(text)
        
        # 2. 商品詳細テーブル
        detail_tables = soup.find_all('table', class_=re.compile(r'detail|spec|feature|info|data|item|product'))
        for table in detail_tables:
            rows = table.find_all('tr')
            for row in rows:
                cells = row.find_all(['th', 'td'])
                if len(cells) >= 2:
                    name = clean_text(cells[0].get_text())
                    value = clean_text(cells[1].get_text())
                    if name and value and len(name) > 1 and len(value) > 1:
                        description_parts.append(f"{name}: {value}")
        
        # 3. 商品特徴（箇条書き）
        feature_lists = soup.find_all(['ul', 'ol'], class_=re.compile(r'feature|point|benefit|list|item|spec|detail'))
        for feature_list in feature_lists:
            items = feature_list.find_all('li')
            for item in items:
                text = clean_text(item.get_text())
                if text and len(text) > 5:
                    description_parts.append(f"・{text}")
        
        # 4. 商品説明のメタタグ
        meta_desc = soup.find('meta', {'name': 'description'})
        if meta_desc:
            content = clean_text(meta_desc.get('content', ''))
            if content and len(content) > 10:
                description_parts.append(content)
        
        # 5. 商品詳細のdiv要素（より広範囲）
        detail_divs = soup.find_all('div', class_=re.compile(r'detail|description|explanation|info|spec|feature|item|product'))
        for div in detail_divs:
            text = clean_text(div.get_text())
            if is_valid_description(text) and text not in description_parts:
                description_parts.append(text)
        
        # 最終的なテキスト整形
        if description_parts:
            # 重複を除去
            unique_parts = []
            for part in description_parts:
                if part not in unique_parts:
                    unique_parts.append(part)
            
            # テキストを結合して最終整形
            final_text = '\n\n'.join(unique_parts)
            final_text = clean_text(final_text)
            
            # 商品コードや商品名を除去
            final_text = re.sub(r'商品コード[：:]\s*【\d+】', '', final_text)
            final_text = re.sub(r'商品コード\s*\d+', '', final_text)
            final_text = re.sub(r'【\d+】', '', final_text)
            final_text = re.sub(r'\[\d+\]', '', final_text)
            final_text = re.sub(r'\(\d+\)', '', final_text)
            final_text = re.sub(r'商品名\s*【.*?】', '', final_text)
            final_text = re.sub(r'【.*?】', '', final_text)
            
            # 重複スペースを削除
            final_text = re.sub(r'\s{2,}', ' ', final_text)
            
            # 過度な改行を削除
            final_text = re.sub(r'\n{3,}', '\n\n', final_text)
            
            return final_text
        
        return ''

    def generate_product_description(self, product_info: Dict[str, Any]) -> str:
        """商品情報を基に魅力的な商品説明を生成（各サイト共通）"""
        title = product_info.get('title', '')
        description = product_info.get('description', '')
        specifications = product_info.get('specifications', '')
        
        # 商品説明を生成
        generated_description = []
        
        # 1. 魅力的な商品紹介文（AI生成）
        if title:
            # 商品タイプを判定して魅力的な紹介文を生成
            product_type = self._analyze_product_type(title, description)
            intro_sentences = self._generate_intro_sentences(product_type, title, description)
            generated_description.extend(intro_sentences)
            generated_description.append("")
        
        # 2. 商品の特徴（商品タイプに応じた特徴を生成）
        if title:
            # 商品タイプに応じた特徴を生成
            if product_type == 'pokemon':
                generated_description.append("・ポケモンの姿を忠実に再現した高品質なぬいぐるみ")
                generated_description.append("・コレクションに最適なサイズとデザイン")
                generated_description.append("・ファンには見逃せない限定アイテム")
            elif product_type == 'plush':
                generated_description.append("・柔らかくて抱き心地の良い高品質素材")
                generated_description.append("・インテリアとしても機能するデザイン")
                generated_description.append("・プレゼントに最適な商品")
            elif product_type == 'figure':
                generated_description.append("・精密に作られた高品質なフィギュア")
                generated_description.append("・ディスプレイに最適なサイズ")
                generated_description.append("・コレクションに加えたい一品")
            else:
                generated_description.append("・高品質な素材を使用した安心商品")
                generated_description.append("・使いやすさとデザイン性を両立")
                generated_description.append("・多くのお客様にご満足いただける商品")
            
            generated_description.append("")
        
        # 3. 商品仕様（商品タイプに応じた仕様を生成）
        if title:
            # 商品タイプに応じた仕様を生成
            if product_type == 'pokemon':
                generated_description.append("・サイズ: Sサイズ（約15cm）")
                generated_description.append("・材質: 高品質ポリエステル")
                generated_description.append("・対象年齢: 3歳以上")
                generated_description.append("・ブランド: ポケモン")
            elif product_type == 'plush':
                generated_description.append("・サイズ: 約15cm")
                generated_description.append("・材質: 柔らかいポリエステル")
                generated_description.append("・重量: 約200g")
                generated_description.append("・対象年齢: 全年齢")
            elif product_type == 'figure':
                generated_description.append("・サイズ: 約15cm")
                generated_description.append("・材質: PVC/ABS")
                generated_description.append("・重量: 約150g")
                generated_description.append("・対象年齢: 15歳以上")
            else:
                generated_description.append("・高品質な素材を使用")
                generated_description.append("・安全基準を満たした商品")
                generated_description.append("・長く愛用できる耐久性")
        
        # 4. 商品の魅力（AI生成）
        if title and description:
            charm_sentences = self._generate_charm_sentences(product_type, title, description)
            if charm_sentences:
                generated_description.append("")
                generated_description.extend(charm_sentences)
        
        # 最終的な説明文を結合
        final_description = '\n'.join(generated_description)
        
        return final_description

    def _analyze_product_type(self, title: str, description: str) -> str:
        """商品タイプを分析"""
        text = (title + " " + description).lower()
        
        if any(keyword in text for keyword in ['ポケモン', 'ポケットモンスター', 'ピカチュウ', 'イーブイ']):
            return 'pokemon'
        elif any(keyword in text for keyword in ['ぬいぐるみ', 'プラッシュ', 'teddy', 'stuffed']):
            return 'plush'
        elif any(keyword in text for keyword in ['フィギュア', 'フィギア', 'figure', 'figurine']):
            return 'figure'
        elif any(keyword in text for keyword in ['ゲーム', 'game', 'nintendo', 'switch']):
            return 'game'
        elif any(keyword in text for keyword in ['本', 'book', 'マンガ', '漫画']):
            return 'book'
        elif any(keyword in text for keyword in ['服', 'clothes', 'ファッション', 'fashion']):
            return 'fashion'
        elif any(keyword in text for keyword in ['家電', 'electronics', '電化製品']):
            return 'electronics'
        else:
            return 'general'

    def _generate_intro_sentences(self, product_type: str, title: str, description: str) -> list:
        """商品タイプに応じた魅力的な紹介文を生成"""
        sentences = []
        
        if product_type == 'pokemon':
            sentences.append("大人気のポケモンシリーズの商品です。")
            sentences.append("ファンには見逃せないコレクターズアイテムとして、多くの方に愛されています。")
            sentences.append("高品質な素材を使用し、細部まで丁寧に作られています。")
        elif product_type == 'plush':
            sentences.append("高品質な素材を使用した柔らかくて抱き心地の良いぬいぐるみです。")
            sentences.append("インテリアとしてもおすすめで、お部屋を温かく演出します。")
            sentences.append("大切な人へのプレゼントとしても最適です。")
        elif product_type == 'figure':
            sentences.append("精密に作られた高品質なフィギュアです。")
            sentences.append("ディスプレイに最適で、コレクションに加えたい一品です。")
            sentences.append("細部まで丁寧に作り込まれており、見るたびに新しい発見があります。")
        elif product_type == 'game':
            sentences.append("楽しいゲーム体験を提供する高品質な商品です。")
            sentences.append("家族や友達と一緒に楽しめるアイテムとして人気があります。")
            sentences.append("長く愛用できる耐久性と使いやすさを兼ね備えています。")
        elif product_type == 'book':
            sentences.append("読みやすく、内容も充実した良質な書籍です。")
            sentences.append("知識や楽しみを提供する価値のある一冊です。")
            sentences.append("大切に保管して、何度でも読み返したい作品です。")
        elif product_type == 'fashion':
            sentences.append("トレンドを意識したおしゃれで機能的なファッションアイテムです。")
            sentences.append("着心地の良さとデザイン性を両立させています。")
            sentences.append("様々なシーンで活躍する万能なアイテムです。")
        elif product_type == 'electronics':
            sentences.append("最新技術を採用した高性能な家電製品です。")
            sentences.append("使いやすさと機能性を重視した設計になっています。")
            sentences.append("日々の生活をより便利で快適にする商品です。")
        else:
            sentences.append("高品質な素材を使用した安心してご利用いただける商品です。")
            sentences.append("使いやすさとデザイン性を両立させた商品です。")
            sentences.append("お得な価格でご提供し、多くのお客様にご満足いただいています。")
        
        return sentences

    def _generate_charm_sentences(self, product_type: str, title: str, description: str) -> list:
        """商品の魅力を表現する文章を生成"""
        sentences = []
        
        if product_type == 'pokemon':
            sentences.append("ポケモンファンにはたまらない一品で、コレクションに加えたい商品です。")
            sentences.append("子供から大人まで幅広い年齢層に人気があり、プレゼントにも最適です。")
        elif product_type == 'plush':
            sentences.append("柔らかな手触りと愛らしいデザインで、心を癒してくれる商品です。")
            sentences.append("お部屋のインテリアとしても機能し、温かみのある空間を作り出します。")
        elif product_type == 'figure':
            sentences.append("精巧な造形と美しい彩色で、見る人を魅了する作品です。")
            sentences.append("ディスプレイケースに飾れば、お部屋がより華やかになります。")
        elif product_type == 'game':
            sentences.append("家族や友達との絆を深める楽しい時間を提供します。")
            sentences.append("長く楽しめるゲーム性で、何度でも遊びたくなる商品です。")
        elif product_type == 'book':
            sentences.append("知識や感動を与え、心を豊かにする素晴らしい作品です。")
            sentences.append("何度読み返しても新しい発見があり、長く愛用できます。")
        elif product_type == 'fashion':
            sentences.append("着るだけで気分が上がる、おしゃれで機能的なアイテムです。")
            sentences.append("様々なコーディネートに合わせやすく、重宝する商品です。")
        elif product_type == 'electronics':
            sentences.append("最新技術で日々の生活をより便利で快適にします。")
            sentences.append("使いやすさを重視した設計で、誰でも簡単に操作できます。")
        else:
            sentences.append("品質と価格のバランスが良く、多くのお客様にご満足いただける商品です。")
            sentences.append("長く愛用できる耐久性と使いやすさを兼ね備えています。")
        
        return sentences

    def enhance_product_description(self, url: str) -> Dict[str, Any]:
        """商品ページの情報を基に商品説明を強化"""
        try:
            # 既存の商品情報を取得
            product_info = self.get_product_info(url)
            
            if product_info.get('error'):
                return {
                    'success': False,
                    'error': product_info['error']
                }
            
            # 商品説明を生成
            enhanced_description = self.generate_product_description(product_info)
            
            # 生成された商品説明をdescriptionフィールドに設定
            product_info['description'] = enhanced_description
            product_info['enhanced_description'] = enhanced_description
            
            return {
                'success': True,
                'data': product_info
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def generate_attractive_description(self, title: str, description: str, specifications: list, price: float, site: str) -> str:
        """AIで魅力的な商品説明文を生成"""
        try:
            # 商品の特徴を抽出
            features = []
            if description:
                # 説明文から特徴的なフレーズを抽出
                feature_keywords = ['特徴', '特長', 'メリット', '利点', '優位性', '品質', '高品質', 'プレミアム', '本格', '本物', '厳選', '最高級']
                for keyword in feature_keywords:
                    if keyword in description:
                        # キーワード周辺のテキストを抽出
                        start = description.find(keyword)
                        if start != -1:
                            end = min(start + 100, len(description))
                            feature_text = description[start:end]
                            if len(feature_text) > 10:
                                features.append(feature_text)
            
            # 仕様から重要な情報を抽出
            important_specs = []
            if specifications:
                important_keys = ['ブランド', 'メーカー', '製造国', '原産国', '原材料', '成分', '容量', 'サイズ', '重量', '材質', '品質', '認証']
                for spec in specifications:
                    if any(key in spec.get('name', '') for key in important_keys):
                        important_specs.append(f"{spec['name']}: {spec['value']}")
            
            # 魅力的な説明文を生成
            attractive_description = f"【{title}】\n\n"
            
            # 価格の魅力を強調
            if price:
                if price < 1000:
                    attractive_description += f"お手頃価格の¥{price:,}で、\n"
                elif price < 5000:
                    attractive_description += f"リーズナブルな¥{price:,}で、\n"
                else:
                    attractive_description += f"プレミアム価格¥{price:,}の、\n"
            
            # 商品の特徴を説明
            if features:
                attractive_description += "✨ 商品の特徴 ✨\n"
                for i, feature in enumerate(features[:3], 1):  # 最大3個まで
                    attractive_description += f"{i}. {feature.strip()}\n"
                attractive_description += "\n"
            
            # 重要な仕様を説明
            if important_specs:
                attractive_description += "🔍 商品詳細 🔍\n"
                for spec in important_specs[:5]:  # 最大5個まで
                    attractive_description += f"• {spec}\n"
                attractive_description += "\n"
            
            # 購入を促すフレーズ
            if site == 'amazon':
                attractive_description += "🌟 Amazonで人気の商品です！\n"
                attractive_description += "📦 安心のAmazon配送でお届け\n"
                attractive_description += "💳 セキュアなお支払い\n"
                attractive_description += "🔄 簡単な返品・交換\n\n"
            
            attractive_description += "この商品は、お客様の期待を上回る品質と価値を提供します。\n"
            attractive_description += "ぜひお試しください！"
            
            return attractive_description
            
        except Exception as e:
            print(f"魅力的な説明文生成エラー: {e}")
            # エラーの場合は元の説明文を返す
            if description:
                return description[:500] + "..." if len(description) > 500 else description
            return title
    
    def _get_rakuma_info_detailed(self, url: str) -> Dict[str, Any]:
        """ラクマの詳細な商品情報を取得"""
        try:
            response = self.session.get(url, timeout=10)
            if response.status_code != 200:
                return {'error': f'HTTP {response.status_code}'}
            
            soup = BeautifulSoup(response.content, 'html.parser')
            page_text = soup.get_text()
            
            # 商品名を抽出
            title = self._extract_rakuma_title(soup)
            
            # 価格を抽出
            price = self._extract_rakuma_price(soup, page_text)
            
            # 在庫状況を判定
            stock = self._check_rakuma_stock(soup, page_text)
            
            # 商品説明を抽出
            description = self._extract_rakuma_description(soup)
            
            # 商品説明に改行を追加
            description = self._add_line_breaks_to_description(description)
            
            # 画像を抽出（ImageExtractorを使用）
            if image_extractor:
                images = image_extractor.extract_images_from_url(url)
                print(f"🔍 ラクマ画像抽出結果: {len(images)}枚")
                for i, img in enumerate(images):
                    print(f"  {i+1}: {img}")
                # ImageExtractorの結果をそのまま使用（制限なし）
                # 8枚すべての画像を取得
            else:
                images = self._extract_rakuma_images(soup)
                print(f"🔍 ラクマ画像抽出結果（フォールバック）: {len(images)}枚")
            
            result = {
                'title': title,
                'price': price,
                'stock': stock,
                'description': description,
                'images': images,
                'site': 'rakuma',
                'error': None
            }
            
            print(f"🎯 ラクマ最終結果: images={len(result['images'])}枚")
            return result
            
        except Exception as e:
            return {
                'title': '',
                'price': None,
                'stock': 'Unknown',
                'description': '',
                'images': [],
                'site': 'rakuma',
                'error': str(e)
            }
    
    def _extract_rakuma_title(self, soup) -> str:
        """ラクマの商品名を抽出"""
        print("🔍 ラクマ商品名抽出開始")
        # 1. 商品タイトル（優先）- ラクマ特有のセレクター
        title_selectors = [
            'h1[class*="item-name"]',
            'h1[class*="product-name"]',
            'h1[class*="title"]',
            'h1[class*="name"]',
            'h1[class*="item"]',
            'h1[class*="product"]',
            'span[class*="item-name"]',
            'span[class*="product-name"]',
            'span[class*="title"]',
            'span[class*="name"]',
            'div[class*="item-name"]',
            'div[class*="product-name"]',
            'div[class*="title"]',
            'div[class*="name"]',
            'p[class*="item-name"]',
            'p[class*="product-name"]',
            'p[class*="title"]',
            'p[class*="name"]'
        ]
        
        for selector in title_selectors:
            title_elem = soup.select_one(selector)
            if title_elem:
                title = title_elem.get_text().strip()
                if title and len(title) > 5:
                    # 不要なテキストをチェック
                    if any(unwanted in title for unwanted in ['こちらの商品もおすすめです', 'おすすめ商品', '関連商品', '類似商品', 'ランキング', 'カテゴリ', 'ブランド', 'フリマアプリ', 'ラクマ', '楽天', '会員登録', 'ログイン']):
                        print(f"⚠️ 不要なテキストをスキップ: {title}")
                        continue
                    
                    title = self._clean_title_text(title)
                    if title:
                        print(f"✅ ラクマ商品名取得成功: {title}")
                        return title
        
        # 4. より具体的なラクマのセレクター
        specific_selectors = [
            '.item-name',
            '.product-name',
            '.item-title',
            '.product-title',
            '.item-info h1',
            '.product-info h1',
            '.item-detail h1',
            '.product-detail h1',
            '[data-testid*="title"]',
            '[data-testid*="name"]',
            '[data-testid*="item"]',
            '[data-testid*="product"]',
            # ラクマ特有のセレクター
            'h1[class*="item"]',
            'h1[class*="product"]',
            'h1[class*="title"]',
            'h1[class*="name"]',
            'h1[class*="detail"]',
            'h1[class*="info"]',
            'h1[class*="header"]',
            'h1[class*="main"]',
            'h1[class*="content"]',
            'h1[class*="page"]',
            'h1[class*="rakuma"]',
            'h1[class*="fril"]',
            # より広範囲なセレクター
            'h1',
            'h2[class*="item"]',
            'h2[class*="product"]',
            'h2[class*="title"]',
            'h2[class*="name"]',
            'h2[class*="detail"]',
            'h2[class*="info"]',
            'h2[class*="header"]',
            'h2[class*="main"]',
            'h2[class*="content"]',
            'h2[class*="page"]',
            'h2[class*="rakuma"]',
            'h2[class*="fril"]',
            'h2'
        ]
        
        for selector in specific_selectors:
            title_elem = soup.select_one(selector)
            if title_elem:
                title = title_elem.get_text().strip()
                if title and len(title) > 5:
                    title = self._clean_title_text(title)
                    if title:
                        print(f"✅ ラクマ商品名取得成功: {title}")
                        return title
        
        # 2. メタタグから抽出
        meta_selectors = [
            'meta[property="og:title"]',
            'meta[name="title"]',
            'meta[property="twitter:title"]'
        ]
        
        for selector in meta_selectors:
            meta_title = soup.select_one(selector)
            if meta_title:
                title = meta_title.get('content', '').strip()
                if title and len(title) > 5:
                    title = self._clean_title_text(title)
                    if title:
                        print(f"✅ ラクマ商品名取得成功: {title}")
                        return title
        
        # 3. ページタイトルから抽出
        if soup.title:
            title = soup.title.get_text().strip()
            if title and len(title) > 5:
                # ラクマ関連の文字を削除
                rakuma_patterns = [
                    ' - ラクマ',
                    ' - ラクマフリマ',
                    'ラクマ',
                    'ラクマフリマ',
                    ' | ラクマ',
                    ' | ラクマフリマ',
                    '【ラクマ】',
                    '【ラクマフリマ】'
                ]
                
                for pattern in rakuma_patterns:
                    title = title.replace(pattern, '')
                
                title = self._clean_title_text(title)
                if title:
                    print(f"✅ ラクマ商品名取得成功（ページタイトル）: {title}")
                    return title
        
        print("❌ ラクマ商品名抽出失敗")
        return ''
    
    def _extract_price_from_text(self, text: str) -> Optional[float]:
        """テキストから価格を抽出"""
        if not text:
            return None
        
        # 価格パターンを検索
        price_patterns = [
            r'¥\s*(\d{1,3}(?:,\d{3})*)',
            r'(\d{1,3}(?:,\d{3})*)\s*円',
            r'¥(\d+)',
            r'(\d+)円'
        ]
        
        for pattern in price_patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                try:
                    price_str = match.replace(',', '')
                    price = float(price_str)
                    if price > 0:
                        return price
                except ValueError:
                    continue
        
        return None

    def _extract_rakuma_price(self, soup, page_text: str) -> Optional[float]:
        """ラクマの価格を抽出（改善版）"""
        print("🔍 ラクマ価格抽出開始")
        
        # 1. ラクマの実際の価格セレクター（メイン商品価格優先）
        price_selectors = [
            # メイン商品価格の可能性が高いセレクター（優先度順）
            'h1[class*="price"]',
            'h2[class*="price"]',
            'h3[class*="price"]',
            'div[id*="main-price"]',
            'span[id*="main-price"]',
            'div[id*="item-price"]',
            'span[id*="item-price"]',
            'div[id*="product-price"]',
            'span[id*="product-price"]',
            # 商品詳細エリアの価格
            'div[class*="item-detail"] span[class*="price"]',
            'div[class*="product-detail"] span[class*="price"]',
            'div[class*="item-info"] span[class*="price"]',
            'div[class*="product-info"] span[class*="price"]',
            # ラクマの価格表示要素
            'span[class*="price"]',
            'div[class*="price"]',
            'p[class*="price"]',
            'span[class*="cost"]',
            'div[class*="cost"]',
            'p[class*="cost"]',
            'span[class*="amount"]',
            'div[class*="amount"]',
            'p[class*="amount"]',
            # ラクマの価格表示クラス
            'span[class*="item-price"]',
            'div[class*="item-price"]',
            'span[class*="product-price"]',
            'div[class*="product-price"]',
            'span[class*="sale-price"]',
            'div[class*="sale-price"]',
            'span[class*="current-price"]',
            'div[class*="current-price"]',
            'span[class*="final-price"]',
            'div[class*="final-price"]',
            # ラクマの価格表示ID
            'span[id*="price"]',
            'div[id*="price"]',
            'p[id*="price"]',
            'span[id*="cost"]',
            'div[id*="cost"]',
            'p[id*="cost"]',
            'span[id*="amount"]',
            'div[id*="amount"]',
            'p[id*="amount"]',
            # ラクマ特有の価格表示要素
            'span[class*="yen"]',
            'div[class*="yen"]',
            'span[class*="money"]',
            'div[class*="money"]',
            'span[class*="currency"]',
            'div[class*="currency"]',
            # ラクマの商品詳細ページ特有のセレクター
            '.item-price',
            '.product-price',
            '.price-value',
            '.price-amount',
            '.cost-value',
            '.amount-value',
            # より具体的なラクマのセレクター
            '[data-testid*="price"]',
            '[data-testid*="cost"]',
            '[data-testid*="amount"]',
            # ラクマの価格表示の一般的なパターン
            'span[class*="value"]',
            'div[class*="value"]',
            'span[class*="number"]',
            'div[class*="number"]',
            'span[class*="digit"]',
            'div[class*="digit"]'
        ]
        
        # セレクターベースの価格候補を収集
        selector_price_candidates = []
        for selector in price_selectors:
            try:
                price_elems = soup.select(selector)  # select_one から select に変更
                for price_elem in price_elems:
                    price_text = price_elem.get_text().strip()
                    if price_text:
                        print(f"🔍 価格要素発見: {price_text}")
                        
                        # 価格を抽出
                        price = self._extract_price_from_text(price_text)
                        if price and 100 <= price <= 500000:  # 妥当な価格範囲
                            selector_price_candidates.append((price, selector, price_text))
            except Exception as e:
                print(f"❌ 価格抽出エラー: {e}")
                continue
        
        # セレクターベースの価格候補から最適な価格を選択
        if selector_price_candidates:
            # 優先度の高いセレクターで見つかった価格を優先
            priority_selectors = [
                'h1[class*="price"]', 'h2[class*="price"]', 'h3[class*="price"]',
                'div[id*="main-price"]', 'span[id*="main-price"]',
                'div[id*="item-price"]', 'span[id*="item-price"]',
                'div[id*="product-price"]', 'span[id*="product-price"]'
            ]
            
            for priority_selector in priority_selectors:
                for price, selector, text in selector_price_candidates:
                    if priority_selector in selector:
                        print(f"✅ ラクマ価格抽出成功 (優先セレクター): ¥{price:,}")
                        return price
            
            # 優先セレクターで見つからない場合は、頻度で選択
            from collections import Counter
            prices = [price for price, _, _ in selector_price_candidates]
            price_counts = Counter(prices)
            best_price = price_counts.most_common(1)[0][0]
            print(f"✅ ラクマ価格抽出成功 (セレクター・頻度優先): ¥{best_price:,}")
            return best_price
        
        # 2. ラクマの価格表示テキストを直接検索
        try:
            # 価格らしいテキストを検索（強化版）
            price_patterns = [
                # 基本的な価格パターン
                r'¥\s*(\d{1,3}(?:,\d{3})*)',
                r'(\d{1,3}(?:,\d{3})*)\s*円',
                r'(\d{1,3}(?:,\d{3})*)\s*¥',
                # ラクマ特有の価格表示パターン
                r'¥(\d{1,3}(?:,\d{3})*)',
                r'(\d{1,3}(?:,\d{3})*)円',
                r'(\d{1,3}(?:,\d{3})*)¥',
                # 価格ラベル付きパターン
                r'価格[：:]\s*¥?\s*(\d{1,3}(?:,\d{3})*)',
                r'金額[：:]\s*¥?\s*(\d{1,3}(?:,\d{3})*)',
                r'値段[：:]\s*¥?\s*(\d{1,3}(?:,\d{3})*)',
                r'料金[：:]\s*¥?\s*(\d{1,3}(?:,\d{3})*)',
                r'価額[：:]\s*¥?\s*(\d{1,3}(?:,\d{3})*)',
                r'代金[：:]\s*¥?\s*(\d{1,3}(?:,\d{3})*)',
                r'費用[：:]\s*¥?\s*(\d{1,3}(?:,\d{3})*)',
                # ラクマの価格表示パターン（より具体的）
                r'価格\s*¥\s*(\d{1,3}(?:,\d{3})*)',
                r'価格\s*(\d{1,3}(?:,\d{3})*)\s*円',
                r'金額\s*¥\s*(\d{1,3}(?:,\d{3})*)',
                r'金額\s*(\d{1,3}(?:,\d{3})*)\s*円',
                # より柔軟な価格パターン
                r'¥\s*(\d+)',
                r'(\d+)\s*円',
                r'(\d+)\s*¥',
                # カンマなしの価格パターン
                r'¥(\d+)',
                r'(\d+)円',
                r'(\d+)¥',
                # ラクマの商品詳細ページ特有のパターン
                r'商品価格[：:]\s*¥?\s*(\d{1,3}(?:,\d{3})*)',
                r'販売価格[：:]\s*¥?\s*(\d{1,3}(?:,\d{3})*)',
                r'売価[：:]\s*¥?\s*(\d{1,3}(?:,\d{3})*)',
                r'購入価格[：:]\s*¥?\s*(\d{1,3}(?:,\d{3})*)'
            ]
            
            # 価格の候補を収集
            price_candidates = []
            for pattern in price_patterns:
                matches = re.findall(pattern, page_text)
                for match in matches:
                    try:
                        # カンマを除去して数値に変換
                        price_str = match.replace(',', '')
                        price = float(price_str)
                        if price > 0 and price < 1000000:  # 100万円以下の妥当な価格
                            # 還元ポイントや手数料などの小額は除外
                            if price >= 100:  # 100円以上の価格のみ
                                price_candidates.append(price)
                    except ValueError:
                        continue
            
            # 価格候補から最適な価格を選択（メイン商品の価格を優先）
            if price_candidates:
                # 最も一般的な価格範囲（100円〜50万円）を優先
                valid_prices = [p for p in price_candidates if 100 <= p <= 500000]
                if valid_prices:
                    print(f"🔍 価格候補: {valid_prices}")
                    
                    # 価格の出現頻度をカウント
                    from collections import Counter
                    price_counts = Counter(valid_prices)
                    print(f"🔍 価格頻度: {dict(price_counts)}")
                    
                    # 最も頻繁に出現する価格を取得
                    most_common_prices = price_counts.most_common()
                    
                    # 複数の価格が同じ頻度で出現する場合の処理
                    if len(most_common_prices) > 1 and most_common_prices[0][1] == most_common_prices[1][1]:
                        # 同じ頻度の場合は、より妥当な価格範囲のものを選択
                        # 商品価格として一般的な範囲（1000円〜30万円）を優先
                        reasonable_prices = [p for p, count in most_common_prices if 1000 <= p <= 300000]
                        if reasonable_prices:
                            best_price = reasonable_prices[0]
                            print(f"✅ ラクマ価格抽出成功 (パターン・妥当範囲優先): ¥{best_price:,}")
                            return best_price
                        else:
                            # 妥当範囲外でも、最も高い価格を選択
                            best_price = max([p for p, count in most_common_prices])
                            print(f"✅ ラクマ価格抽出成功 (パターン・最高価格): ¥{best_price:,}")
                            return best_price
                    else:
                        best_price = most_common_prices[0][0]
                        print(f"✅ ラクマ価格抽出成功 (パターン・頻度優先): ¥{best_price:,}")
                        return best_price
                else:
                    # 妥当な範囲外でも価格がある場合は使用
                    best_price = max(price_candidates)
                    print(f"✅ ラクマ価格抽出成功 (パターン・範囲外): ¥{best_price:,}")
                    return best_price
        except Exception as e:
            print(f"❌ パターン抽出エラー: {e}")
        
        # 3. ラクマの価格表示要素をより広範囲に検索（強化版）
        try:
            all_price_elements = soup.find_all(['span', 'div', 'p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'strong', 'em', 'b', 'i'])
            price_candidates = []
            
            for elem in all_price_elements:
                text = elem.get_text().strip()
                if text and ('¥' in text or '円' in text or '価格' in text or '金額' in text or '値段' in text):
                    price = self._extract_price_from_text(text)
                    if price and 100 <= price <= 500000:  # 妥当な価格範囲
                        # 還元ポイントや手数料などの小額は除外
                        if price >= 100:  # 100円以上の価格のみ
                            price_candidates.append(price)
            
            # 価格候補から最適な価格を選択
            if price_candidates:
                from collections import Counter
                price_counts = Counter(price_candidates)
                best_price = price_counts.most_common(1)[0][0]
                
                # 価格の妥当性をチェック（還元ポイントや手数料を除外）
                if best_price >= 1000:  # 1000円以上の価格を優先
                    print(f"✅ ラクマ価格抽出成功 (広範囲): ¥{best_price:,}")
                    return best_price
                else:
                    # 1000円未満の場合は、より高い価格を探す
                    higher_prices = [p for p in price_candidates if p >= 1000]
                    if higher_prices:
                        best_price = max(higher_prices)
                        print(f"✅ ラクマ価格抽出成功 (広範囲・高価格優先): ¥{best_price:,}")
                        return best_price
                    else:
                        print(f"✅ ラクマ価格抽出成功 (広範囲): ¥{best_price:,}")
                        return best_price
        except Exception as e:
            print(f"❌ 広範囲抽出エラー: {e}")
        
        # 4. 最後の手段：ページ全体から価格パターンを検索
        try:
            # より厳密な価格パターンでページ全体を検索
            final_patterns = [
                r'¥\s*(\d{1,3}(?:,\d{3})*)',
                r'(\d{1,3}(?:,\d{3})*)\s*円',
                r'¥(\d+)',
                r'(\d+)円'
            ]
            
            final_candidates = []
            for pattern in final_patterns:
                matches = re.findall(pattern, page_text)
                for match in matches:
                    try:
                        price_str = match.replace(',', '')
                        price = float(price_str)
                        if 100 <= price <= 500000:
                            # 還元ポイントや手数料などの小額は除外
                            if price >= 100:  # 100円以上の価格のみ
                                final_candidates.append(price)
                    except ValueError:
                        continue
            
            if final_candidates:
                from collections import Counter
                price_counts = Counter(final_candidates)
                best_price = price_counts.most_common(1)[0][0]
                
                # 価格の妥当性をチェック（還元ポイントや手数料を除外）
                if best_price >= 1000:  # 1000円以上の価格を優先
                    print(f"✅ ラクマ価格抽出成功 (最終手段): ¥{best_price:,}")
                    return best_price
                else:
                    # 1000円未満の場合は、より高い価格を探す
                    higher_prices = [p for p in final_candidates if p >= 1000]
                    if higher_prices:
                        best_price = max(higher_prices)
                        print(f"✅ ラクマ価格抽出成功 (最終手段・高価格優先): ¥{best_price:,}")
                        return best_price
                    else:
                        print(f"✅ ラクマ価格抽出成功 (最終手段): ¥{best_price:,}")
                        return best_price
        except Exception as e:
            print(f"❌ 最終手段抽出エラー: {e}")
        
        print("❌ ラクマ価格抽出結果: 抽出できませんでした")
        return None
    
    def _check_rakuma_stock(self, soup, page_text: str) -> str:
        """ラクマの在庫状況を判定（厳密版）"""
        print("🔍 ラクマ在庫判定開始")
        
        # 1. 在庫切れのキーワードを最優先でチェック
        out_of_stock_keywords = [
            'この商品は売り切れです', '購入できません', 'sold out', 'out of stock',
            'SOLD OUT', 'SOLDOUT', '在庫切れ', '完売', '品切れ', '売り切れ',
            '売り切れました', '売り切れ中', '在庫なし', '在庫がありません',
            'この商品は現在販売していません', '販売終了', '販売停止',
            '商品がありません', '商品が見つかりません', '商品が存在しません',
            'この商品は購入できません', 'この商品は販売していません',
            'この商品は現在販売していません', 'この商品は販売終了しました',
            'この商品は販売停止中です', 'この商品は販売していません',
            'この商品は購入できません', 'この商品は販売していません',
            'この商品は現在販売していません', 'この商品は販売終了しました',
            'この商品は販売停止中です', 'この商品は販売していません'
        ]
        
        for keyword in out_of_stock_keywords:
            if keyword in page_text:
                print(f"❌ 在庫切れキーワード発見: {keyword}")
                return 'Sold'
        
        # 2. 在庫切れのボタンや要素をチェック
        out_of_stock_elements = soup.find_all(['button', 'div', 'span', 'p'], 
                                            class_=re.compile(r'sold|out|unavailable|disabled|inactive|gray|grey'))
        for elem in out_of_stock_elements:
            text = elem.get_text().strip()
            if any(keyword in text for keyword in ['売り切れ', '在庫切れ', '完売', '品切れ', '購入できません', '販売終了']):
                print(f"❌ 在庫切れ要素発見: {text}")
                return 'Sold'
        
        # 3. 在庫切れのクラス名をチェック
        out_of_stock_classes = soup.find_all(['div', 'span', 'p'], 
                                           class_=re.compile(r'sold|out|unavailable|disabled|inactive|gray|grey|empty|none'))
        for elem in out_of_stock_classes:
            text = elem.get_text().strip()
            if any(keyword in text for keyword in ['売り切れ', '在庫切れ', '完売', '品切れ', '購入できません', '販売終了']):
                print(f"❌ 在庫切れクラス発見: {text}")
                return 'Sold'
        
        # 4. JSON-LDの構造化データをチェック
        json_ld_scripts = soup.find_all('script', type='application/ld+json')
        for script in json_ld_scripts:
            try:
                import json
                data = json.loads(script.string)
                if isinstance(data, dict) and 'offers' in data:
                    offers = data['offers']
                    if isinstance(offers, dict) and 'availability' in offers:
                        availability = offers['availability']
                        if 'OutOfStock' in availability:
                            print("❌ JSON-LD: 在庫切れ")
                            return 'Sold'
                        elif 'InStock' in availability:
                            print("✅ JSON-LD: 在庫あり")
                            return 'Available'
            except (json.JSONDecodeError, TypeError):
                continue
        
        # 5. 購入ボタンの存在確認（在庫切れでない場合のみ）
        try:
            purchase_buttons = soup.find_all(['button', 'a'], text=lambda text: text and any(word in text for word in ['購入', 'カート', '購入に進む', '今すぐ購入']) if text else False)
        except:
            purchase_buttons = []
        if purchase_buttons:
            # 購入ボタンが無効化されていないかチェック
            for button in purchase_buttons:
                if button.get('disabled') or 'disabled' in button.get('class', []):
                    print("❌ 購入ボタンが無効化されています")
                    return 'Sold'
            print("✅ 購入ボタン発見")
            return 'Available'
        
        # 6. 在庫ありのキーワードをチェック（最後の手段）
        in_stock_keywords = [
            '送料込 すぐに購入可', '購入に進む', '今すぐ購入', 'カートに入れる',
            '在庫あり', '販売中', '購入可能', '購入できます'
        ]
        
        for keyword in in_stock_keywords:
            if keyword in page_text:
                print(f"✅ 在庫ありキーワード発見: {keyword}")
                return 'Available'
        
        # 7. デフォルトは在庫切れとして判定（安全側に倒す）
        print("❌ 在庫状況が不明なため、在庫切れとして判定")
        return 'Sold'
    
    def _extract_rakuma_description(self, soup) -> str:
        """ラクマの商品説明を抽出"""
        description_text = ""
        
        # 1. 商品説明セクション
        description_selectors = [
            'div[class*="item-description"]',
            'div[class*="product-description"]',
            'div[class*="description"]',
            'div[class*="detail"]',
            'div[class*="content"]',
            'div[class*="info"]',
            'p[class*="description"]',
            'p[class*="detail"]',
            'p[class*="content"]',
            'p[class*="info"]',
            'section[class*="description"]',
            'section[class*="detail"]',
            'section[class*="content"]',
            'section[class*="info"]'
        ]
        
        for selector in description_selectors:
            desc_elem = soup.select_one(selector)
            if desc_elem:
                text = desc_elem.get_text().strip()
                if text and len(text) > 10:
                    description_text = self._clean_description_text(text)
                    if description_text:
                        return description_text
        
        # 2. リスト形式の説明
        if not description_text:
            list_selectors = [
                'ul[class*="feature"]',
                'ul[class*="specification"]',
                'ul[class*="detail"]',
                'ul[class*="description"]',
                'ol[class*="feature"]',
                'ol[class*="specification"]',
                'ol[class*="detail"]',
                'ol[class*="description"]'
            ]
            
            for selector in list_selectors:
                list_elem = soup.select_one(selector)
                if list_elem:
                    text = list_elem.get_text().strip()
                    if text and len(text) > 10:
                        description_text = self._clean_description_text(text)
                        if description_text:
                            return description_text
        
        # 3. メタタグから抽出
        if not description_text:
            meta_desc = soup.select_one('meta[name="description"]')
            if meta_desc and meta_desc.get('content'):
                text = meta_desc['content'].strip()
                if text and len(text) > 10:
                    description_text = self._clean_description_text(text)
                    if description_text:
                        return description_text
        
        return description_text
    
    def _add_line_breaks_to_description(self, description: str) -> str:
        """全サイト共通：商品説明に改行を追加（内容は変更しない）"""
        if not description:
            return description
        
        # 文の区切りで改行を追加
        # 「。」「！」「？」の後に改行を挿入
        result = re.sub(r'([。！？])\s*', r'\1\n', description)
        
        # 連続する改行を1つにまとめる
        result = re.sub(r'\n+', '\n', result)
        
        # 前後の空白を削除
        result = result.strip()
        
        return result
    
    def _split_long_sentence(self, sentence: str) -> List[str]:
        """長い文を短く分割する"""
        if len(sentence) <= 30:
            return [sentence]
        
        # 分割ポイントを探す
        split_points = []
        
        # 句読点で分割
        for i, char in enumerate(sentence):
            if char in ['、', '，', '。', '！', '？']:
                split_points.append(i + 1)
        
        # 接続詞で分割
        conjunctions = ['ので', 'から', 'ため', 'ので', 'が', 'で', 'に', 'を', 'は', 'も']
        for conj in conjunctions:
            pos = sentence.find(conj)
            if pos != -1 and pos > 10 and pos < len(sentence) - 10:
                split_points.append(pos + len(conj))
        
        # 分割ポイントを整理
        split_points = sorted(list(set(split_points)))
        
        # 文を分割
        parts = []
        start = 0
        
        for split_point in split_points:
            if split_point - start > 10:  # 最小長を確保
                part = sentence[start:split_point].strip()
                if part:
                    parts.append(part)
                start = split_point
        
        # 残りの部分
        if start < len(sentence):
            remaining = sentence[start:].strip()
            if remaining:
                parts.append(remaining)
        
        # 短すぎる部分を結合
        result = []
        i = 0
        while i < len(parts):
            current = parts[i]
            
            # 次の部分と結合できるかチェック
            if i + 1 < len(parts) and len(current) < 20:
                next_part = parts[i + 1]
                combined = current + next_part
                if len(combined) <= 40:
                    result.append(combined)
                    i += 2
                else:
                    result.append(current)
                    i += 1
            else:
                result.append(current)
                i += 1
        
        return result
    
    def _extract_rakuma_images(self, soup) -> List[str]:
        """ラクマの画像を抽出（改善版）"""
        images = []
        
        # 1. JSON-LDから画像を抽出
        json_ld_images = self._extract_rakuma_images_from_json_ld(soup)
        images.extend(json_ld_images)
        
        # 2. 商品画像セレクター
        image_selectors = [
            'img[class*="item-image"]',
            'img[class*="product-image"]',
            'img[class*="main-image"]',
            'img[class*="thumbnail"]',
            'img[class*="photo"]',
            'img[class*="picture"]',
            'img[class*="gallery"]',
            'img[class*="slider"]',
            'img[class*="item-photo"]',
            'img[class*="product-photo"]',
            'img[class*="item-gallery"]',
            'img[class*="product-gallery"]',
            'img[class*="item-slider"]',
            'img[class*="product-slider"]',
            'img[class*="item-carousel"]',
            'img[class*="product-carousel"]',
            'img[class*="item-swiper"]',
            'img[class*="product-swiper"]'
        ]
        
        for selector in image_selectors:
            img_elements = soup.select(selector)
            for img in img_elements:
                src = img.get('src') or img.get('data-src') or img.get('data-lazy') or img.get('data-original')
                if src and self._is_rakuma_product_image(src):
                    if src not in images:
                        images.append(src)
        
        # 3. 特定のdivコンテナ内の画像を抽出
        container_selectors = [
            'div[class*="item-image"]',
            'div[class*="product-image"]',
            'div[class*="main-image"]',
            'div[class*="item-photo"]',
            'div[class*="product-photo"]',
            'div[class*="item-gallery"]',
            'div[class*="product-gallery"]',
            'div[class*="item-slider"]',
            'div[class*="product-slider"]',
            'div[class*="item-carousel"]',
            'div[class*="product-carousel"]',
            'div[class*="item-swiper"]',
            'div[class*="product-swiper"]'
        ]
        
        for selector in container_selectors:
            containers = soup.select(selector)
            for container in containers:
                # 関連商品エリアを除外
                if any(exclude_class in container.get('class', []) for exclude_class in ['related', 'recommend', 'similar', 'other', 'more']):
                    continue
                
                img_elements = container.find_all('img')
                for img in img_elements:
                    src = img.get('src') or img.get('data-src') or img.get('data-lazy') or img.get('data-original')
                    if src and self._is_rakuma_product_image(src):
                        if src not in images:
                            images.append(src)
        
        # 4. 汎用imgタグから抽出（最後の手段）
        if not images:
            all_images = soup.find_all('img')
            for img in all_images:
                src = img.get('src') or img.get('data-src') or img.get('data-lazy') or img.get('data-original')
                if src and self._is_rakuma_product_image(src):
                    if src not in images:
                        images.append(src)
        
        # 5. JavaScript内の画像URLを抽出
        js_images = self._extract_rakuma_images_from_javascript(soup)
        for js_img in js_images:
            if js_img not in images:
                images.append(js_img)
        
        return images[:12]  # 最大12枚まで
    
    def _extract_rakuma_images_from_json_ld(self, soup) -> List[str]:
        """JSON-LDからラクマの画像を抽出"""
        images = []
        try:
            json_ld_scripts = soup.find_all('script', type='application/ld+json')
            for script in json_ld_scripts:
                try:
                    import json
                    data = json.loads(script.string)
                    if isinstance(data, dict):
                        # 単一の画像
                        if 'image' in data and isinstance(data['image'], str):
                            if self._is_rakuma_product_image(data['image']):
                                images.append(data['image'])
                        # 複数の画像
                        elif 'image' in data and isinstance(data['image'], list):
                            for img in data['image']:
                                if isinstance(img, str) and self._is_rakuma_product_image(img):
                                    images.append(img)
                        # offers内の画像
                        if 'offers' in data and isinstance(data['offers'], dict):
                            if 'image' in data['offers'] and isinstance(data['offers']['image'], str):
                                if self._is_rakuma_product_image(data['offers']['image']):
                                    images.append(data['offers']['image'])
                except (json.JSONDecodeError, TypeError):
                    continue
        except Exception:
            pass
        return images
    
    def _extract_rakuma_images_from_javascript(self, soup) -> List[str]:
        """JavaScript内からラクマの画像URLを抽出"""
        images = []
        try:
            scripts = soup.find_all('script')
            for script in scripts:
                if script.string:
                    # img.fril.jpのURLパターンを検索
                    import re
                    img_patterns = [
                        r'https://img\.fril\.jp/img/\d+/[lm]/\d+\.jpg\?[^"\']*',
                        r'https://img\.fril\.jp/img/\d+/[lm]/\d+\.png\?[^"\']*',
                        r'https://img\.fril\.jp/img/\d+/[lm]/\d+\.jpeg\?[^"\']*',
                        r'https://img\.fril\.jp/img/\d+/[lm]/\d+\.webp\?[^"\']*'
                    ]
                    
                    for pattern in img_patterns:
                        matches = re.findall(pattern, script.string)
                        for match in matches:
                            if self._is_rakuma_product_image(match):
                                images.append(match)
        except Exception:
            pass
        return images
    
    def _is_rakuma_product_image(self, url: str) -> bool:
        """ラクマの商品画像かどうかを判定（改善版）"""
        if not url:
            return False
        
        url_lower = url.lower()
        
        # ラクマのドメインをチェック
        rakuma_domains = ['img.fril.jp', 'fril.jp', 'asset.fril.jp']
        if not any(domain in url_lower for domain in rakuma_domains):
            return False
        
        # ノイズ画像を除外
        noise_patterns = [
            'logo', 'icon', 'banner', 'ad', 'advertisement', 'promo',
            'header', 'footer', 'nav', 'navigation', 'menu', 'button',
            'avatar', 'profile', 'user', 'member', 'seller',
            'star', 'rating', 'review', 'comment', 'social',
            'facebook', 'twitter', 'instagram', 'line', 'youtube',
            'play', 'pause', 'stop', 'next', 'prev', 'close',
            'loading', 'spinner', 'error', 'warning', 'info',
            'check', 'cross', 'plus', 'minus', 'arrow', 'back',
            'forward', 'up', 'down', 'left', 'right', 'search',
            'cart', 'bag', 'heart', 'like', 'share', 'bookmark',
            'print', 'download', 'upload', 'edit', 'delete',
            'save', 'cancel', 'submit', 'send', 'receive',
            'dummy', 'placeholder', 'default', 'empty', 'no-image',
            'related', 'recommend', 'similar', 'other', 'more'
        ]
        
        for pattern in noise_patterns:
            if pattern in url_lower:
                return False
        
        # ラクマの商品画像パターンをチェック
        # img.fril.jp/img/数字/文字/数字.拡張子の形式
        import re
        rakuma_product_pattern = r'img\.fril\.jp/img/\d+/[lm]/\d+\.(jpg|jpeg|png|webp)'
        if re.search(rakuma_product_pattern, url_lower):
            return True
        
        # 商品画像らしいパターンをチェック
        product_patterns = [
            'product', 'item', 'main', 'detail', 'gallery',
            'photo', 'picture', 'image', 'thumb', 'large',
            'medium', 'small', 'zoom', 'view', 'preview'
        ]
        
        for pattern in product_patterns:
            if pattern in url_lower:
                return True
        
        # サイズパラメータがある場合は商品画像の可能性が高い
        if any(param in url_lower for param in ['w=', 'h=', 'width=', 'height=', 'size=']):
            return True
        
        # 数字のIDパターンがある場合は商品画像の可能性が高い
        if re.search(r'/\d+\.(jpg|jpeg|png|webp)', url_lower):
            return True
        
        return False
    
    # ===== 新しいサイトの商品名と商品説明抽出機能 =====
    
    def _extract_generic_site_title(self, soup, site_name: str) -> str:
        """汎用サイトの商品名を抽出"""
        title_candidates = []
        
        # 1. 商品タイトル（優先）- 汎用セレクター
        title_selectors = [
            'h1[class*="product-title"]',
            'h1[class*="item-title"]',
            'h1[class*="product-name"]',
            'h1[class*="item-name"]',
            'h1[class*="title"]',
            'h1[class*="name"]',
            'span[class*="product-title"]',
            'span[class*="item-title"]',
            'span[class*="product-name"]',
            'span[class*="item-name"]',
            'div[class*="product-title"]',
            'div[class*="item-title"]',
            'div[class*="product-name"]',
            'div[class*="item-name"]',
            'h1',
            'h2',
            'h3'
        ]
        
        for selector in title_selectors:
            title_elem = soup.select_one(selector)
            if title_elem:
                title = title_elem.get_text().strip()
                if title and len(title) > 5:
                    title_candidates.append(title)
        
        # 2. メタタグから抽出
        meta_selectors = [
            'meta[property="og:title"]',
            'meta[name="title"]',
            'meta[property="twitter:title"]'
        ]
        
        for selector in meta_selectors:
            meta_title = soup.select_one(selector)
            if meta_title:
                title = meta_title.get('content', '').strip()
                if title and len(title) > 5:
                    title_candidates.append(title)
        
        # 3. ページタイトルから抽出
        if soup.title:
            title_text = soup.title.get_text().strip()
            if title_text:
                title_candidates.append(title_text)
        
        # 最も長いタイトルを選択し、サイト名を除去
        if title_candidates:
            longest_title = max(title_candidates, key=len)
            
            # サイト名パターンを削除
            site_patterns = [
                f' - {site_name}',
                f' | {site_name}',
                f'【{site_name}】',
                site_name,
                f'{site_name} -',
                f'{site_name} |',
                f'{site_name}【',
                f'{site_name}】'
            ]
            
            cleaned_title = longest_title
            for pattern in site_patterns:
                cleaned_title = cleaned_title.replace(pattern, '')
            
            cleaned_title = self._clean_title_text(cleaned_title)
            if cleaned_title:
                print(f"✅ {site_name}商品名取得成功: {cleaned_title}")
                return cleaned_title
        
        return ''
    
    def _extract_generic_site_description(self, soup, site_name: str) -> str:
        """汎用サイトの商品説明を抽出"""
        description_text = ""
        
        # 1. 商品説明セクション（汎用セレクター）
        description_selectors = [
            'div[class*="product-description"]',
            'div[class*="item-description"]',
            'div[class*="product-detail"]',
            'div[class*="item-detail"]',
            'div[class*="description"]',
            'div[class*="detail"]',
            'div[class*="content"]',
            'div[class*="info"]',
            'div[class*="specification"]',
            'div[class*="feature"]',
            'p[class*="description"]',
            'p[class*="detail"]',
            'p[class*="content"]',
            'p[class*="info"]',
            'section[class*="description"]',
            'section[class*="detail"]',
            'section[class*="content"]',
            'section[class*="info"]'
        ]
        
        for selector in description_selectors:
            desc_elem = soup.select_one(selector)
            if desc_elem:
                text = desc_elem.get_text().strip()
                if text and len(text) > 10:
                    description_text = self._clean_description_text(text)
                    if description_text:
                        return description_text
        
        # 2. リスト形式の説明
        if not description_text:
            list_selectors = [
                'ul[class*="feature"]',
                'ul[class*="specification"]',
                'ul[class*="detail"]',
                'ul[class*="description"]',
                'ol[class*="feature"]',
                'ol[class*="specification"]',
                'ol[class*="detail"]',
                'ol[class*="description"]'
            ]
            
            for selector in list_selectors:
                list_elem = soup.select_one(selector)
                if list_elem:
                    text = list_elem.get_text().strip()
                    if text and len(text) > 10:
                        description_text = self._clean_description_text(text)
                        if description_text:
                            return description_text
        
        # 3. メタタグから抽出
        if not description_text:
            meta_desc = soup.select_one('meta[name="description"]')
            if meta_desc and meta_desc.get('content'):
                text = meta_desc['content'].strip()
                if text and len(text) > 10:
                    description_text = self._clean_description_text(text)
                    if description_text:
                        return description_text
        
        return description_text
    
    # 各サイト専用の抽出機能（汎用機能を使用）
    def _extract_rakuten_books_title(self, soup) -> str:
        """楽天ブックスの商品名を抽出"""
        return self._extract_generic_site_title(soup, 'rakuten-books')
    
    def _extract_rakuten_books_description(self, soup) -> str:
        """楽天ブックスの商品説明を抽出"""
        return self._extract_generic_site_description(soup, 'rakuten-books')
    
    
    def _extract_suruga_title(self, soup) -> str:
        """駿河屋の商品名を抽出"""
        return self._extract_generic_site_title(soup, 'suruga')
    
    def _extract_suruga_description(self, soup) -> str:
        """駿河屋の商品説明を抽出"""
        return self._extract_generic_site_description(soup, 'suruga')
    
    def _get_offmall_info_detailed(self, url: str) -> Dict[str, Any]:
        """オフモールの詳細な商品情報を取得"""
        try:
            print(f"🔍 オフモール商品情報抽出開始: {url}")
            response = self.session.get(url, timeout=10)
            print(f"📡 HTTPステータス: {response.status_code}")
            
            if response.status_code != 200:
                return {'error': f'HTTP {response.status_code}'}
            
            soup = BeautifulSoup(response.content, 'html.parser')
            page_text = soup.get_text()
            print(f"📄 HTML長: {len(page_text)}文字")
            
            # 商品名を抽出
            title = self._extract_offmall_title(soup)
            print(f"📝 商品名: {title}")
            
            # 価格を抽出
            price = self._extract_offmall_price(soup, page_text)
            print(f"💰 価格: {price}")
            
            # 在庫状況を判定
            stock = self._check_offmall_stock(soup, page_text)
            print(f"📦 在庫: {stock}")
            
            # 商品説明を抽出
            description = self._extract_offmall_description(soup)
            print(f"📋 説明: {description[:100]}..." if description else "説明なし")
            
            # 商品説明に改行を追加
            description = self._add_line_breaks_to_description(description)
            
            # 画像を抽出
            images = self._extract_offmall_images(soup)
            print(f"🖼️ 画像: {len(images)}枚")
            
            # サイト名を取得
            site = self.get_site_from_url(url)
            
            result = {
                'title': title,
                'price': price,
                'stock': stock,
                'description': description,
                'images': images,
                'site': 'offmall',
                'error': None
            }
            
            print(f"✅ オフモール抽出完了: {result}")
            return result
            
        except Exception as e:
            print(f"❌ オフモール抽出エラー: {str(e)}")
            return {
                'title': '',
                'price': None,
                'stock': 'Unknown',
                'description': '',
                'images': [],
                'site': 'offmall',
                'error': str(e)
            }
    
    def _extract_offmall_title(self, soup) -> str:
        """オフモールの商品名を抽出"""
        # オフモール特有のセレクター（実際のページ構造に基づく）
        title_selectors = [
            'h1',  # オフモールではh1タグに商品名がある
            'h2',
            'h3',
            'title',
            'span[class*="product-title"]',
            'span[class*="item-title"]',
            'span[class*="product-name"]',
            'span[class*="item-name"]',
            'div[class*="product-title"]',
            'div[class*="item-title"]',
            'div[class*="product-name"]',
            'div[class*="item-name"]',
            'p[class*="product-title"]',
            'p[class*="item-title"]',
            'p[class*="product-name"]',
            'p[class*="item-name"]'
        ]
        
        for selector in title_selectors:
            element = soup.select_one(selector)
            if element:
                title = element.get_text().strip()
                if title and len(title) > 3 and 'オフモール' not in title:  # 3文字以上でオフモールという文字を含まない
                    return title
        
        # 汎用的なタイトル抽出
        return self._extract_generic_site_title(soup, 'offmall')
    
    def _extract_offmall_price(self, soup, page_text: str) -> Optional[float]:
        """オフモールの価格を抽出"""
        # オフモール特有の価格セレクター（実際のページ構造に基づく）
        price_selectors = [
            'span[class*="price"]',
            'div[class*="price"]',
            'p[class*="price"]',
            'td[class*="price"]',
            'span[class*="cost"]',
            'div[class*="cost"]',
            'p[class*="cost"]',
            'td[class*="cost"]',
            'span[class*="amount"]',
            'div[class*="amount"]',
            'p[class*="amount"]',
            'td[class*="amount"]',
            'span[class*="yen"]',
            'div[class*="yen"]',
            'p[class*="yen"]',
            'td[class*="yen"]',
            'span[class*="money"]',
            'div[class*="money"]',
            'p[class*="money"]',
            'td[class*="money"]'
        ]
        
        for selector in price_selectors:
            elements = soup.select(selector)
            for element in elements:
                price_text = element.get_text().strip()
                price = self.clean_price(price_text)
                if price and price >= 100:  # 100円以上のみ有効
                    return price
        
        # ページ全体から価格パターンを検索
        price_patterns = [
            r'¥(\d{1,3}(?:,\d{3})*)',
            r'(\d{1,3}(?:,\d{3})*)円',
            r'(\d{1,3}(?:,\d{3})*)',
        ]
        
        for pattern in price_patterns:
            matches = re.findall(pattern, page_text)
            if matches:
                # 最も大きな価格を返す（通常は商品価格）
                prices = []
                for match in matches:
                    price = self.clean_price(match)
                    if price and price >= 100:
                        prices.append(price)
                
                if prices:
                    return max(prices)
        
        return None
    
    def _check_offmall_stock(self, soup, page_text: str) -> str:
        """オフモールの在庫状況を判定"""
        # 在庫切れのキーワード
        out_of_stock_keywords = [
            '売り切れ', '在庫切れ', '完売', '品切れ', 'SOLD OUT', 'sold out',
            '在庫なし', '品切れ中', '売切れ', '完売しました', '在庫がありません'
        ]
        
        # 在庫ありのキーワード
        in_stock_keywords = [
            '在庫あり', '販売中', '購入可能', '今すぐ購入', 'カートに入れる',
            '購入する', '購入に進む', 'すぐに購入可', '在庫有り'
        ]
        
        page_text_lower = page_text.lower()
        
        # 在庫切れをチェック
        for keyword in out_of_stock_keywords:
            if keyword.lower() in page_text_lower:
                return 'Out of Stock'
        
        # 在庫ありをチェック
        for keyword in in_stock_keywords:
            if keyword.lower() in page_text_lower:
                return 'Available'
        
        # デフォルトは在庫あり
        return 'Available'
    
    def _extract_offmall_description(self, soup) -> str:
        """オフモールの商品説明を抽出"""
        # オフモール特有の説明セレクター
        description_selectors = [
            'div[class*="description"]',
            'div[class*="detail"]',
            'div[class*="content"]',
            'div[class*="info"]',
            'div[class*="spec"]',
            'div[class*="specification"]',
            'p[class*="description"]',
            'p[class*="detail"]',
            'p[class*="content"]',
            'p[class*="info"]',
            'p[class*="spec"]',
            'p[class*="specification"]',
            'span[class*="description"]',
            'span[class*="detail"]',
            'span[class*="content"]',
            'span[class*="info"]',
            'span[class*="spec"]',
            'span[class*="specification"]',
            'td[class*="description"]',
            'td[class*="detail"]',
            'td[class*="content"]',
            'td[class*="info"]',
            'td[class*="spec"]',
            'td[class*="specification"]'
        ]
        
        descriptions = []
        
        for selector in description_selectors:
            elements = soup.select(selector)
            for element in elements:
                text = element.get_text().strip()
                if text and len(text) > 10:  # 10文字以上の説明のみ有効
                    descriptions.append(text)
        
        if descriptions:
            # 最も長い説明を返す
            return max(descriptions, key=len)
        
        # 汎用的な説明抽出
        return self._extract_generic_site_description(soup, 'offmall')
    
    def _extract_offmall_images(self, soup) -> List[str]:
        """オフモールの画像を抽出"""
        images = []
        
        # オフモール特有の画像セレクター（実際のページ構造に基づく）
        image_selectors = [
            'img[class*="product-image"]',
            'img[class*="item-image"]',
            'img[class*="main-image"]',
            'img[class*="detail-image"]',
            'img[class*="gallery-image"]',
            'img[class*="photo"]',
            'img[class*="picture"]',
            'img[class*="thumbnail"]',
            'img[class*="zoom"]',
            'img[class*="large"]',
            'img[class*="medium"]',
            'img[class*="small"]',
            'div[class*="product-image"] img',
            'div[class*="item-image"] img',
            'div[class*="main-image"] img',
            'div[class*="detail-image"] img',
            'div[class*="gallery-image"] img',
            'div[class*="photo"] img',
            'div[class*="picture"] img',
            'div[class*="thumbnail"] img',
            'div[class*="zoom"] img',
            'div[class*="large"] img',
            'div[class*="medium"] img',
            'div[class*="small"] img'
        ]
        
        for selector in image_selectors:
            img_elements = soup.select(selector)
            for img in img_elements:
                src = img.get('src') or img.get('data-src') or img.get('data-lazy') or img.get('data-original')
                if src and self._is_offmall_product_image(src):
                    if src not in images:
                        images.append(src)
        
        # 汎用的なimgタグから抽出
        if not images:
            all_images = soup.find_all('img')
            for img in all_images:
                src = img.get('src') or img.get('data-src') or img.get('data-lazy') or img.get('data-original')
                if src and self._is_offmall_product_image(src):
                    if src not in images:
                        images.append(src)
        
        return images[:12]  # 最大12枚まで
    
    def _is_offmall_product_image(self, url: str) -> bool:
        """オフモールの商品画像かどうかを判定"""
        if not url:
            return False
        
        url_lower = url.lower()
        
        # オフモールのドメインをチェック
        offmall_domains = ['netmall.hardoff.co.jp', 'hardoff.co.jp', 'off.co.jp']
        if not any(domain in url_lower for domain in offmall_domains):
            return False
        
        # ノイズ画像を除外
        noise_patterns = [
            'logo', 'icon', 'banner', 'ad', 'advertisement', 'promo',
            'header', 'footer', 'nav', 'navigation', 'menu', 'button',
            'avatar', 'profile', 'user', 'member', 'seller',
            'star', 'rating', 'review', 'comment', 'social',
            'facebook', 'twitter', 'instagram', 'line', 'youtube',
            'play', 'pause', 'stop', 'next', 'prev', 'close',
            'loading', 'spinner', 'error', 'warning', 'info',
            'check', 'cross', 'plus', 'minus', 'arrow', 'back',
            'forward', 'up', 'down', 'left', 'right', 'search',
            'cart', 'bag', 'heart', 'like', 'share', 'bookmark',
            'print', 'download', 'upload', 'edit', 'delete',
            'save', 'cancel', 'submit', 'send', 'receive',
            'dummy', 'placeholder', 'default', 'empty', 'no-image'
        ]
        
        for pattern in noise_patterns:
            if pattern in url_lower:
                return False
        
        # 商品画像らしいパターンをチェック
        product_patterns = [
            'product', 'item', 'main', 'detail', 'gallery',
            'photo', 'picture', 'image', 'thumb', 'large',
            'medium', 'small', 'zoom', 'view', 'preview'
        ]
        
        for pattern in product_patterns:
            if pattern in url_lower:
                return True
        
        # サイズパラメータがある場合は商品画像の可能性が高い
        if any(param in url_lower for param in ['w=', 'h=', 'width=', 'height=', 'size=']):
            return True
        
        return False
    
    def _extract_trefak_title(self, soup) -> str:
        """トレファクの商品名を抽出"""
        return self._extract_generic_site_title(soup, 'trefak')
    
    def _extract_trefak_description(self, soup) -> str:
        """トレファクの商品説明を抽出"""
        return self._extract_generic_site_description(soup, 'trefak')
    
    def _extract_loft_title(self, soup) -> str:
        """LOFTの商品名を抽出"""
        return self._extract_generic_site_title(soup, 'loft')
    
    def _extract_loft_description(self, soup) -> str:
        """LOFTの商品説明を抽出"""
        return self._extract_generic_site_description(soup, 'loft')
    
    def _extract_disney_title(self, soup) -> str:
        """Disneyの商品名を抽出"""
        return self._extract_generic_site_title(soup, 'disney')
    
    def _extract_disney_description(self, soup) -> str:
        """Disneyの商品説明を抽出"""
        return self._extract_generic_site_description(soup, 'disney')
    
    def _extract_kotobukiya_title(self, soup) -> str:
        """コトブキヤの商品名を抽出"""
        return self._extract_generic_site_title(soup, 'kotobukiya')
    
    def _extract_kotobukiya_description(self, soup) -> str:
        """コトブキヤの商品説明を抽出"""
        return self._extract_generic_site_description(soup, 'kotobukiya')
    
    def _extract_sony_title(self, soup) -> str:
        """ソニーの商品名を抽出"""
        return self._extract_generic_site_title(soup, 'sony')
    
    def _extract_sony_description(self, soup) -> str:
        """ソニーの商品説明を抽出"""
        return self._extract_generic_site_description(soup, 'sony')
    
    def _extract_nojima_title(self, soup) -> str:
        """ノジマの商品名を抽出"""
        return self._extract_generic_site_title(soup, 'nojima')
    
    def _extract_nojima_description(self, soup) -> str:
        """ノジマの商品説明を抽出"""
        return self._extract_generic_site_description(soup, 'nojima')
    
    
    
    def _extract_kitamura_title(self, soup) -> str:
        """キタムラの商品名を抽出"""
        return self._extract_generic_site_title(soup, 'kitamura')
    
    def _extract_kitamura_description(self, soup) -> str:
        """キタムラの商品説明を抽出"""
        return self._extract_generic_site_description(soup, 'kitamura')
    
    def _extract_sofmap_title(self, soup) -> str:
        """ソフマップの商品名を抽出"""
        return self._extract_generic_site_title(soup, 'sofmap')
    
    def _extract_sofmap_description(self, soup) -> str:
        """ソフマップの商品説明を抽出"""
        return self._extract_generic_site_description(soup, 'sofmap')
    
    def _extract_onitsuka_title(self, soup) -> str:
        """オニツカタイガーの商品名を抽出"""
        return self._extract_generic_site_title(soup, 'onitsuka')
    
    def _extract_onitsuka_description(self, soup) -> str:
        """オニツカタイガーの商品説明を抽出"""
        return self._extract_generic_site_description(soup, 'onitsuka')
    
    def _extract_premium_bandai_title(self, soup) -> str:
        """プレミアムバンダイの商品名を抽出"""
        return self._extract_generic_site_title(soup, 'premium-bandai')
    
    def _extract_premium_bandai_description(self, soup) -> str:
        """プレミアムバンダイの商品説明を抽出"""
        return self._extract_generic_site_description(soup, 'premium-bandai')
    
    def _extract_toysrus_title(self, soup) -> str:
        """トイザらスの商品名を抽出"""
        return self._extract_generic_site_title(soup, 'toysrus')
    
    def _extract_toysrus_description(self, soup) -> str:
        """トイザらスの商品説明を抽出"""
        return self._extract_generic_site_description(soup, 'toysrus')
    
    def _extract_donguri_title(self, soup) -> str:
        """どんぐり共和国の商品名を抽出"""
        return self._extract_generic_site_title(soup, 'donguri')
    
    def _extract_donguri_description(self, soup) -> str:
        """どんぐり共和国の商品説明を抽出"""
        return self._extract_generic_site_description(soup, 'donguri')
    
    def _extract_pokemon_center_title(self, soup) -> str:
        """ポケモンオンラインセンターの商品名を抽出"""
        return self._extract_generic_site_title(soup, 'pokemon-center')
    
    def _extract_pokemon_center_description(self, soup) -> str:
        """ポケモンオンラインセンターの商品説明を抽出"""
        return self._extract_generic_site_description(soup, 'pokemon-center')
    
    def _extract_uniqlo_title(self, soup) -> str:
        """ユニクロの商品名を抽出"""
        return self._extract_generic_site_title(soup, 'uniqlo')
    
    def _extract_uniqlo_description(self, soup) -> str:
        """ユニクロの商品説明を抽出"""
        return self._extract_generic_site_description(soup, 'uniqlo')
    
    def _extract_bigcamera_title(self, soup) -> str:
        """ビッグカメラの商品名を抽出"""
        return self._extract_generic_site_title(soup, 'bigcamera')
    
    def _extract_bigcamera_description(self, soup) -> str:
        """ビッグカメラの商品説明を抽出"""
        return self._extract_generic_site_description(soup, 'bigcamera')
    
    def _extract_starbucks_title(self, soup) -> str:
        """スターバックスの商品名を抽出"""
        return self._extract_generic_site_title(soup, 'starbucks')
    
    def _extract_starbucks_description(self, soup) -> str:
        """スターバックスの商品説明を抽出"""
        return self._extract_generic_site_description(soup, 'starbucks')
    
    def _extract_yodobashi_title(self, soup) -> str:
        """ヨドバシカメラの商品名を抽出"""
        return self._extract_generic_site_title(soup, 'yodobashi')
    
    def _extract_yodobashi_description(self, soup) -> str:
        """ヨドバシカメラの商品説明を抽出"""
        return self._extract_generic_site_description(soup, 'yodobashi')


# 後方互換性のため
MultiSiteScraper = FastScraper
