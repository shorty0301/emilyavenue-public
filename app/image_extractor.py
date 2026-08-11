#!/usr/bin/env python3
"""
画像URL抽出モジュール
GASコードの画像取得ロジックをPythonに移植
"""

import re
import requests
from typing import List, Optional
from urllib.parse import urlparse, urljoin
import json

class ImageExtractor:
    """画像URL抽出クラス"""
    
    def __init__(self):
        self.max_images = 12
        self.force_square = True
        self.square_size = 1200
        
    def extract_images_from_url(self, url: str) -> List[str]:
        """URLから画像を抽出"""
        try:
            # HTML取得
            html = self._fetch_html(url)
            if not html:
                return []
            
            # 画像URL抽出
            image_urls = self._extract_image_urls(url, html)
            
            # 重複除去と正規化（改善版）
            # まず正規化してから重複除去
            normalized_urls = [self._normalize_image_url(url, img_url) for img_url in image_urls]
            # より厳密な重複除去
            unique_urls = []
            seen_urls = set()
            for img_url in normalized_urls:
                # URLのベース部分で重複チェック（パラメータを無視）
                base_url = self._get_base_image_url(img_url)
                if base_url not in seen_urls:
                    seen_urls.add(base_url)
                    unique_urls.append(img_url)
            
            # ドメインフィルタ適用
            filtered_urls = self._apply_domain_filter(url, unique_urls)
            
            # 追加のノイズフィルタリング
            final_filtered_urls = []
            for img_url in filtered_urls:
                if not self._is_noise_image(img_url):
                    final_filtered_urls.append(img_url)
            
            # 正方形化オプション
            if self.force_square:
                final_urls = [self._squareize_image_url(img_url) for img_url in final_filtered_urls]
            else:
                final_urls = final_filtered_urls
            
            return final_urls[:self.max_images]
            
        except Exception as e:
            print(f"画像抽出エラー: {e}")
            return []
    
    def _fetch_html(self, url: str) -> Optional[str]:
        """HTML取得"""
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/*,*/*;q=0.8',
                'Accept-Language': 'ja,en-US;q=0.9,en;q=0.8',
                'Referer': 'https://www.google.com/'
            }
            
            response = requests.get(url, headers=headers, timeout=12)
            if response.status_code == 200:
                return response.text
            return None
            
        except Exception as e:
            print(f"HTML取得エラー: {e}")
            return None
    
    def _get_base_image_url(self, url: str) -> str:
        """画像URLのベース部分を取得（パラメータを除去）"""
        if not url:
            return url
        
        # URLパラメータを除去
        if '?' in url:
            url = url.split('?')[0]
        if '#' in url:
            url = url.split('#')[0]
        
        # サイズパラメータを除去
        import re
        # 一般的なサイズパラメータパターンを除去
        size_patterns = [
            r'[_\-\/](\d{1,4})x(\d{1,4})[_\-\/]',  # _100x100_
            r'[_\-\/](\d{1,4})[_\-\/]',  # _100_
            r'[_\-\/]w(\d{1,4})[_\-\/]',  # _w100_
            r'[_\-\/]h(\d{1,4})[_\-\/]',  # _h100_
        ]
        
        for pattern in size_patterns:
            url = re.sub(pattern, '', url)
        
        return url
    
    def _is_noise_image(self, url: str) -> bool:
        """ノイズ画像かどうかを判定（改善版）"""
        if not url:
            return True
            
        url_lower = url.lower()
        
        # ノイズ画像のパターン（拡張版）
        noise_patterns = [
            # UI要素
            'logo', 'icon', 'banner', 'ad', 'advertisement', 'promo', 'sprite', 'button',
            'arrow', 'star', 'heart', 'check', 'close', 'menu', 'nav', 'navigation',
            'header', 'footer', 'sidebar', 'widget', 'avatar', 'profile', 'user',
            'rating', 'review', 'comment', 'social', 'facebook', 'twitter', 'instagram',
            'line', 'youtube', 'play', 'pause', 'stop', 'next', 'prev', 'loading',
            'spinner', 'error', 'warning', 'info', 'cross', 'plus', 'minus', 'back',
            'forward', 'up', 'down', 'left', 'right', 'search', 'cart', 'bag', 'like',
            'share', 'bookmark', 'print', 'download', 'upload', 'edit', 'delete',
            'save', 'cancel', 'submit', 'send', 'receive', 'refresh', 'reload',
            
            # システム関連
            'system', 'admin', 'cms', 'api', 'ajax', 'json', 'xml', 'rss', 'feed',
            'tracking', 'analytics', 'pixel', 'beacon', 'counter', 'stat',
            
            # 広告・マーケティング
            'affiliate', 'partner', 'sponsor', 'campaign', 'promotion', 'offer',
            'discount', 'sale', 'deal', 'coupon', 'voucher', 'gift', 'reward',
            
            # その他の不要な画像
            'placeholder', 'default', 'empty', 'blank', 'transparent', 'clear',
            'watermark', 'copyright', 'trademark', 'brand', 'company', 'corp',
            'organization', 'institution', 'government', 'official', 'public',
            
            # サイズが小さい画像（通常は商品画像ではない）
            'thumb', 'thumbnail', 'small', 'mini', 'tiny', 'micro', 'pixel',
            '16x16', '24x24', '32x32', '48x48', '64x64', '96x96', '128x128'
        ]
        
        # ノイズパターンをチェック
        for pattern in noise_patterns:
            if pattern in url_lower:
                return True
        
        # ファイルサイズが小さい画像を除外（URLにサイズ情報がある場合）
        size_patterns = [
            r'[_\-\/](\d{1,3})x(\d{1,3})[_\-\/]',  # _100x100_ のようなパターン
            r'[_\-\/](\d{1,3})[_\-\/]',  # _100_ のようなパターン
        ]
        
        for pattern in size_patterns:
            match = re.search(pattern, url_lower)
            if match:
                if len(match.groups()) >= 2:
                    width, height = int(match.group(1)), int(match.group(2))
                    if width < 200 or height < 200:  # 200px未満は除外
                        return True
                else:
                    size = int(match.group(1))
                    if size < 200:  # 200px未満は除外
                        return True
        
        return False
    
    def _extract_image_urls(self, page_url: str, html: str) -> List[str]:
        """画像URL抽出（ドメイン別）"""
        host = urlparse(page_url).netloc.lower()
        image_urls = []
        
        # ドメイン別抽出
        if 'amazon.' in host:
            image_urls.extend(self._extract_amazon_images(html))
        elif 'rakuten.co.jp' in host or 'r10s.jp' in host:
            image_urls.extend(self._extract_rakuten_images(html))
        elif 'books.rakuten.co.jp' in host:
            image_urls.extend(self._extract_rakuten_books_images(html))
        elif 'shopping.yahoo.co.jp' in host or 'paypaymall.yahoo.co.jp' in host:
            image_urls.extend(self._extract_yahoo_shopping_images(page_url, html))
        elif 'auctions.yahoo.co.jp' in host:
            image_urls.extend(self._extract_yahoo_auction_images(html))
        elif 'paypayfleamarket.yahoo.co.jp' in host:
            image_urls.extend(self._extract_paypay_images_safe(html))
        elif 'fril.jp' in host or 'rakuma' in host:
            image_urls.extend(self._extract_rakuma_images(html))
        elif 'mercari' in host:
            image_urls.extend(self._extract_mercari_images(page_url, html))
        elif 'geo-online.co.jp' in host:
            image_urls.extend(self._extract_geo_images(html))
        elif 'suruga-ya.jp' in host:
            image_urls.extend(self._extract_suruga_images(html))
        elif 'offmall.jp' in host:
            image_urls.extend(self._extract_offmall_images(html))
        elif 'trefak.com' in host:
            image_urls.extend(self._extract_trefak_images(html))
        elif 'loft.co.jp' in host:
            image_urls.extend(self._extract_loft_images(html))
        elif 'disney.co.jp' in host:
            image_urls.extend(self._extract_disney_images(html))
        elif 'kotobukiya.co.jp' in host:
            image_urls.extend(self._extract_kotobukiya_images(html))
        elif 'sony.co.jp' in host:
            image_urls.extend(self._extract_sony_images(html))
        elif 'nojima.co.jp' in host:
            image_urls.extend(self._extract_nojima_images(html))
        elif '2ndstreet.jp' in host:
            image_urls.extend(self._extract_2nd_street_images(html))
        elif 'digimart.net' in host:
            image_urls.extend(self._extract_digimart_images(html))
        elif 'kitamura.co.jp' in host:
            image_urls.extend(self._extract_kitamura_images(html))
        elif 'sofmap.com' in host:
            image_urls.extend(self._extract_sofmap_images(html))
        elif 'onitsukatiger.com' in host:
            image_urls.extend(self._extract_onitsuka_images(html))
        elif 'p-bandai.jp' in host:
            image_urls.extend(self._extract_premium_bandai_images(html))
        elif 'toysrus.co.jp' in host:
            image_urls.extend(self._extract_toysrus_images(html))
        elif 'donguri-sora.jp' in host:
            image_urls.extend(self._extract_donguri_images(html))
        elif 'pokemoncenter-online.com' in host:
            image_urls.extend(self._extract_pokemon_center_images(html))
        elif 'uniqlo.com' in host:
            image_urls.extend(self._extract_uniqlo_images(html))
        elif 'bigcamera.jp' in host:
            image_urls.extend(self._extract_bigcamera_images(html))
        elif 'starbucks.co.jp' in host:
            image_urls.extend(self._extract_starbucks_images(html))
        elif 'yodobashi.com' in host:
            image_urls.extend(self._extract_yodobashi_images(html))
        else:
            # 汎用抽出
            image_urls.extend(self._extract_generic_images(html))
        
        return image_urls
    
    def _extract_amazon_images(self, html: str) -> List[str]:
        """Amazon画像抽出（強化版）"""
        urls = []
        
        # 1. JSON-LD から抽出
        json_blocks = self._get_json_ld_blocks(html)
        for block in json_blocks:
            if isinstance(block, dict):
                # colorImages
                if 'colorImages' in block and 'initial' in block['colorImages']:
                    for img in block['colorImages']['initial']:
                        for key in ['mainUrl', 'hiRes', 'large', 'thumb']:
                            if key in img:
                                urls.append(img[key])
                
                # imageGalleryData
                if 'imageGalleryData' in block:
                    for img in block['imageGalleryData']:
                        for key in ['mainUrl', 'hiRes', 'large']:
                            if key in img:
                                urls.append(img[key])
                
                # その他の画像フィールド
                if 'image' in block:
                    if isinstance(block['image'], list):
                        for img in block['image']:
                            if isinstance(img, str):
                                urls.append(img)
                            elif isinstance(img, dict) and 'url' in img:
                                urls.append(img['url'])
                    elif isinstance(block['image'], str):
                        urls.append(block['image'])
                    elif isinstance(block['image'], dict) and 'url' in block['image']:
                        urls.append(block['image']['url'])
        
        # 2. data-a-dynamic-image
        dynamic_pattern = r'data-a-dynamic-image=["\'](\{.*?\})["\']'
        for match in re.finditer(dynamic_pattern, html, re.IGNORECASE):
            try:
                data = json.loads(match.group(1))
                urls.extend(data.keys())
            except:
                pass
        
        # 3. スクリプトタグ内の画像データを抽出
        urls.extend(self._extract_amazon_script_images(html))
        
        # 4. 直接リンク（既存のパターン）
        img_pattern = r'https?://[^"\s]+\.(?:jpg|jpeg|png|webp)'
        for match in re.finditer(img_pattern, html, re.IGNORECASE):
            url = match.group(0)
            if '/images/I/' in url and 'amazon.com' in url:
                urls.append(url)
        
        # 5. 新しい画像URLパターン
        new_patterns = [
            r'https?://[^"\s]+\.amazonaws\.com[^"\s]*\.(?:jpg|jpeg|png|webp)',
            r'https?://[^"\s]+\.ssl-images-amazon\.com[^"\s]*\.(?:jpg|jpeg|png|webp)',
            r'https?://[^"\s]+\.media-amazon\.com[^"\s]*\.(?:jpg|jpeg|png|webp)',
        ]
        
        for pattern in new_patterns:
            for match in re.finditer(pattern, html, re.IGNORECASE):
                urls.append(match.group(0))
        
        # 6. メタタグから画像を抽出
        urls.extend(self._extract_amazon_meta_images(html))
        
        # 7. 画像ギャラリー要素から抽出
        urls.extend(self._extract_amazon_gallery_images(html))
        
        # 8. フォールバック: 一般的な画像パターン
        if not urls:
            urls.extend(self._extract_amazon_fallback_images(html))
        
        # 9. 商品画像の優先度付けとフィルタリング
        urls = self._prioritize_amazon_product_images(urls)
        
        return urls
    
    def _prioritize_amazon_product_images(self, urls: List[str]) -> List[str]:
        """アマゾンの商品画像を優先度付けしてフィルタリング"""
        if not urls:
            return urls
        
        # 画像を優先度別に分類
        high_priority = []  # 高優先度（メイン商品画像）
        medium_priority = []  # 中優先度（ギャラリー画像）
        low_priority = []  # 低優先度（その他）
        
        for url in urls:
            priority = self._get_amazon_image_priority(url)
            if priority == 'high':
                high_priority.append(url)
            elif priority == 'medium':
                medium_priority.append(url)
            else:
                low_priority.append(url)
        
        # 優先度順に結合（最大12枚まで）
        result = []
        result.extend(high_priority[:8])  # 高優先度から最大8枚
        result.extend(medium_priority[:4])  # 中優先度から最大4枚
        result.extend(low_priority[:4])  # 低優先度から最大4枚
        
        return result[:self.max_images]
    
    def _get_amazon_image_priority(self, url: str) -> str:
        """アマゾンの画像の優先度を判定"""
        url_lower = url.lower()
        
        # 高優先度：メイン商品画像
        high_priority_patterns = [
            '/images/I/',  # メイン商品画像
            '/images/M/',  # メイン画像
            '/images/P/',  # プロダクト画像
            '/images/A/',  # 追加画像
            '/images/B/',  # バック画像
            '/images/C/',  # カラー画像
            '/images/D/',  # 詳細画像
            '/images/E/',  # 拡張画像
            '/images/F/',  # フロント画像
            '/images/J/',  # ジャケット画像
            '/images/K/',  # キービジュアル
            '/images/V/',  # バリエーション画像
            '/images/W/',  # ワイド画像
            '/images/X/',  # エクストラ画像
            '/images/Y/',  # イエロー画像
            '/images/Z/'   # ズーム画像
        ]
        
        if any(pattern in url_lower for pattern in high_priority_patterns):
            return 'high'
        
        # 中優先度：ギャラリー画像
        medium_priority_patterns = [
            '/images/G/',  # ギャラリー画像
            '/images/S/',  # サムネイル画像
            '/images/H/',  # ヘッダー画像
            '/images/N/',  # ナビゲーション画像
            '/images/O/',  # オプション画像
            '/images/Q/',  # クイック画像
            '/images/R/',  # リサイズ画像
            '/images/T/',  # タイトル画像
            '/images/U/'   # ユニーク画像
        ]
        
        if any(pattern in url_lower for pattern in medium_priority_patterns):
            return 'medium'
        
        # 低優先度：その他
        return 'low'
    
    def _extract_amazon_gallery_images(self, html: str) -> List[str]:
        """アマゾンの画像ギャラリー要素から抽出（itemNo対応）"""
        urls = []
        
        # BeautifulSoupを使用してHTMLを解析
        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, 'html.parser')
            
            # 1. image itemクラスの要素を抽出（itemNo1, itemNo2など）
            image_items = soup.select('li.image.item')
            
            # itemNoクラスを持つ要素を探す
            itemno_elements = soup.select('[class*="itemNo"]')
            
            for item in image_items:
                # 画像要素を探す
                img_elements = item.select('img')
                for img in img_elements:
                    src = img.get('src') or img.get('data-old-hires') or img.get('data-src') or img.get('data-a-dynamic-image')
                    if src and self._is_amazon_product_image(src):
                        urls.append(src)
            
            # itemNoクラスを持つ要素も処理
            for item in itemno_elements:
                img_elements = item.select('img')
                for img in img_elements:
                    src = img.get('src') or img.get('data-old-hires') or img.get('data-src') or img.get('data-a-dynamic-image')
                    if src and self._is_amazon_product_image(src):
                        if src not in urls:  # 重複を避ける
                            urls.append(src)
            
            # 2. 従来のセレクタも試す
            gallery_selectors = [
                'img[data-a-dynamic-image]',
                'img[data-old-hires]',
                'img[class*="a-dynamic-image"]',
                'img[class*="gallery-image"]',
                'img[class*="thumbnail-image"]',
                'img[class*="image-stretch-vertical"]',
                'img[id="landingImage"]',
                'img[id="main-image"]',
                'img[class*="main-image"]',
                'img[class*="landing-image"]'
            ]
            
            for selector in gallery_selectors:
                img_elements = soup.select(selector)
                for img in img_elements:
                    src = img.get('src') or img.get('data-old-hires') or img.get('data-src')
                    if src and self._is_amazon_product_image(src):
                        if src not in urls:  # 重複を避ける
                            urls.append(src)
                        
        except ImportError:
            pass
        except Exception as e:
            pass
        
        return urls
    
    def _extract_amazon_fallback_images(self, html: str) -> List[str]:
        """アマゾンのフォールバック画像抽出"""
        urls = []
        
        # 一般的な画像パターン
        img_pattern = r'<img[^>]+src=["\']([^"\']+)["\'][^>]*>'
        for match in re.finditer(img_pattern, html, re.IGNORECASE):
            url = match.group(1)
            if self._is_amazon_product_image(url):
                urls.append(url)
        
        return urls
    
    def _is_amazon_product_image(self, url: str) -> bool:
        """アマゾンの商品画像かどうかを判定"""
        url_lower = url.lower()
        
        # アマゾンの商品画像ドメインチェック
        if not any(domain in url_lower for domain in ['amazon.com', 'amazonaws.com', 'ssl-images-amazon.com', 'media-amazon.com']):
            return False
        
        # 基本的なノイズ除去（強化版）
        noise_patterns = [
            'sprite', 'icon', 'logo', 'banner', 'ads', 'tracking',
            'button', 'arrow', 'star', 'heart', 'check', 'close',
            'menu', 'nav', 'header', 'footer', 'sidebar',
            'thumb', 'small', 'mini', 'tiny', 'profile', 'avatar',
            'background', 'pattern', 'texture', 'border', 'shadow',
            'gradient', 'overlay', 'mask', 'placeholder', 'loading',
            'error', '404', 'no-image', 'default', 'fallback',
            'digital_video', 'svod', 'primevideo', 'gateway', 'csw',
            'tri-down', 'gno', 'javascript', 'popover', 'flyout',
            'timeline', 'omaha', 'yoda', 'communities', 'social',
            'snwicons', 'yourprime', 'client-fallback',
            # 追加の除外パターン
            'silhouette', 'character', 'anime', 'illustration',
            'generic', 'template', 'ui-element', 'widget',
            'badge', 'certificate', 'award', 'rating',
            'delivery', 'shipping', 'return', 'warranty',
            'social', 'share', 'facebook', 'twitter', 'instagram',
            'app-store', 'google-play', 'download',
            'help', 'support', 'contact', 'feedback',
            'security', 'privacy', 'terms', 'conditions'
        ]
        
        if any(noise in url_lower for noise in noise_patterns):
            return False
        
        # 商品画像のパスパターン
        product_path_patterns = [
            '/images/I/', '/images/G/', '/images/S/', '/images/A/', '/images/B/', 
            '/images/C/', '/images/D/', '/images/E/', '/images/F/', '/images/H/', 
            '/images/J/', '/images/K/', '/images/M/', '/images/N/', '/images/O/', 
            '/images/P/', '/images/Q/', '/images/R/', '/images/T/', '/images/U/', 
            '/images/V/', '/images/W/', '/images/X/', '/images/Y/', '/images/Z/'
        ]
        
        # 従来パターンの商品画像
        if any(pattern in url_lower for pattern in product_path_patterns):
            # ロゴ画像は除外
            if '/images/L/' in url_lower:
                return False
            return True
        
        # 新しいパターン：サイズパラメータがある画像（より厳密）
        size_patterns = [
            r'_AC_SX\d+', r'_AC_SY\d+', r'_AC_UL\d+', r'_AC_SR\d+',
            r'_SL\d+', r'_SX\d+', r'_SY\d+',
            r'__AC_SX\d+', r'__AC_SY\d+',  # ダブルアンダースコアパターン
            r'_QL\d+', r'_ML\d+',  # 品質パラメータ
            r'_AC_UL\d+_SR\d+,\d+',  # UL+SRパターン
            r'__AC_SX\d+_SY\d+_QL\d+_ML\d+',  # 複合パターン
            r'_AC_QL\d+_SX\d+_SY\d+_FM\w+_',  # QL+SX+SY+FMパターン
            r'_AC_UL\d+_SR\d+,\d+_'  # UL+SRパターン（アンダースコア付き）
        ]
        
        has_size_param = any(re.search(pattern, url_lower) for pattern in size_patterns)
        
        
        # ASINパターンがある画像（より柔軟に）
        has_asin = re.search(r'[A-Z0-9]{8,}', url_lower)
        
        # 商品画像として判定する条件（より厳密）
        if has_size_param and has_asin:
            return True
        
        # サイズパラメータがある場合でも、小さすぎる画像は除外
        if has_size_param:
            # 極端に小さすぎる画像のみ除外
            if any(small_size in url_lower for small_size in ['_SR38,50_']):
                return False
            return True
        
        # ASINパターンがある場合でも、明らかに商品でないものは除外
        if has_asin:
            # 商品らしくないパターンを除外
            if any(non_product in url_lower for non_product in ['silhouette', 'character', 'anime', 'illustration', 'generic', 'template']):
                return False
            return True
        
        # アマゾンの商品画像パスがある場合（より柔軟に）
        if '/images/I/' in url_lower:
            return True
        
        return False
    
    def _extract_rakuten_images(self, html: str) -> List[str]:
        """楽天画像抽出（改善版）"""
        urls = []
        
        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, 'html.parser')
            
            # 1. 商品画像のセレクタ
            product_selectors = [
                'img[class*="product-image"]',
                'img[class*="main-image"]',
                'img[class*="item-image"]',
                'img[class*="thumbnail"]',
                'img[id*="product"]',
                'img[id*="main"]',
                'img[id*="item"]'
            ]
            
            for selector in product_selectors:
                img_elements = soup.select(selector)
                for img in img_elements:
                    src = img.get('src') or img.get('data-src') or img.get('data-original')
                    if src and self._is_rakuten_product_image(src):
                        urls.append(src)
            
            # 2. 楽天CDNパターン
            cdn_patterns = [
                r'https?://[^"\s]*(?:r10s\.jp|image\.rakuten\.co\.jp|thumbnail\.image\.rakuten\.co\.jp)[^"\s]*\.(?:jpg|jpeg|png|webp)',
                r'<img[^>]+src=["\']([^"\']*(?:r10s\.jp|image\.rakuten\.co\.jp|thumbnail\.image\.rakuten\.co\.jp)[^"\']*\.(?:jpg|jpeg|png|webp))["\'][^>]*>'
            ]
            
            for pattern in cdn_patterns:
                for match in re.finditer(pattern, html, re.IGNORECASE):
                    url = match.group(1) if len(match.groups()) > 0 else match.group(0)
                    if self._is_rakuten_product_image(url):
                        urls.append(url)
            
            # 3. 汎用imgタグから楽天画像を抽出
            img_elements = soup.select('img')
            for img in img_elements:
                src = img.get('src') or img.get('data-src') or img.get('data-original')
                if src and self._is_rakuten_product_image(src):
                    if src not in urls:  # 重複を避ける
                        urls.append(src)
                        
        except ImportError:
            # BeautifulSoupが利用できない場合は正規表現のみ
            cdn_patterns = [
                r'https?://[^"\s]*(?:r10s\.jp|image\.rakuten\.co\.jp|thumbnail\.image\.rakuten\.co\.jp)[^"\s]*\.(?:jpg|jpeg|png|webp)',
                r'<img[^>]+src=["\']([^"\']*(?:r10s\.jp|image\.rakuten\.co\.jp|thumbnail\.image\.rakuten\.co\.jp)[^"\']*\.(?:jpg|jpeg|png|webp))["\'][^>]*>'
            ]
            
            for pattern in cdn_patterns:
                for match in re.finditer(pattern, html, re.IGNORECASE):
                    url = match.group(1) if len(match.groups()) > 0 else match.group(0)
                    if self._is_rakuten_product_image(url):
                        urls.append(url)
        except Exception as e:
            pass
        
        return urls
    
    def _is_rakuten_product_image(self, url: str) -> bool:
        """楽天の商品画像かどうかを判定"""
        url_lower = url.lower()
        
        # 楽天のドメインチェック
        if not any(domain in url_lower for domain in ['r10s.jp', 'image.rakuten.co.jp', 'thumbnail.image.rakuten.co.jp']):
            return False
        
        # ノイズ除去
        noise_patterns = [
            'logo', 'icon', 'banner', 'ad', 'sprite', 'button',
            'arrow', 'star', 'heart', 'check', 'close', 'menu',
            'header', 'footer', 'nav', 'sidebar', 'widget'
        ]
        
        if any(noise in url_lower for noise in noise_patterns):
            return False
        
        # 商品画像らしいパターン
        product_patterns = [
            'product', 'item', 'main', 'detail', 'gallery',
            'thumbnail', 'image', 'photo', 'pic'
        ]
        
        # 商品画像らしいパターンがあるか、または明らかに除外されていない
        if any(pattern in url_lower for pattern in product_patterns):
            return True
        
        # サイズパラメータがある場合（商品画像の可能性が高い）
        if any(size_param in url_lower for size_param in ['_s_', '_m_', '_l_', '_xl_', 'width=', 'height=']):
            return True
        
        # デフォルトで許可（楽天の画像は基本的に商品画像）
        return True
    
    def _extract_yahoo_shopping_images(self, page_url: str, html: str) -> List[str]:
        """Yahoo!ショッピング画像抽出（改善版）"""
        urls = []
        
        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, 'html.parser')
            
            # 1. 商品画像のセレクタ
            product_selectors = [
                'img[class*="product-image"]',
                'img[class*="main-image"]',
                'img[class*="item-image"]',
                'img[class*="thumbnail"]',
                'img[id*="product"]',
                'img[id*="main"]',
                'img[id*="item"]',
                'img[class*="shopping-image"]'
            ]
            
            for selector in product_selectors:
                img_elements = soup.select(selector)
                for img in img_elements:
                    src = img.get('src') or img.get('data-src') or img.get('data-original')
                    if src and self._is_yahoo_shopping_product_image(src):
                        urls.append(src)
            
            # 2. Yahoo!ショッピングの画像パターン
            yimg_patterns = [
                r'https?://item-shopping\.c\.yimg\.jp/[^"\s]+\.(?:jpg|jpeg|png|webp)',
                r'https?://shopping\.c\.yimg\.jp/[^"\s]+\.(?:jpg|jpeg|png|webp)',
                r'<img[^>]+src=["\']([^"\']*(?:item-shopping\.c\.yimg\.jp|shopping\.c\.yimg\.jp)[^"\']*\.(?:jpg|jpeg|png|webp))["\'][^>]*>'
            ]
            
            for pattern in yimg_patterns:
                for match in re.finditer(pattern, html, re.IGNORECASE):
                    url = match.group(1) if len(match.groups()) > 0 else match.group(0)
                    if self._is_yahoo_shopping_product_image(url):
                        urls.append(url)
            
            # 3. 汎用imgタグからYahoo!ショッピング画像を抽出
            img_elements = soup.select('img')
            for img in img_elements:
                src = img.get('src') or img.get('data-src') or img.get('data-original')
                if src and self._is_yahoo_shopping_product_image(src):
                    if src not in urls:  # 重複を避ける
                        urls.append(src)
                        
        except ImportError:
            # BeautifulSoupが利用できない場合は正規表現のみ
            yimg_pattern = r'https?://item-shopping\.c\.yimg\.jp/[^"\s]+\.(?:jpg|jpeg|png|webp)'
            for match in re.finditer(yimg_pattern, html, re.IGNORECASE):
                url = match.group(0)
                if self._is_yahoo_shopping_product_image(url):
                    urls.append(url)
        except Exception as e:
            pass
        
        return urls
    
    def _is_yahoo_shopping_product_image(self, url: str) -> bool:
        """Yahoo!ショッピングの商品画像かどうかを判定"""
        url_lower = url.lower()
        
        # Yahoo!ショッピングのドメインチェック
        if not any(domain in url_lower for domain in ['item-shopping.c.yimg.jp', 'shopping.c.yimg.jp']):
            return False
        
        # ノイズ除去
        noise_patterns = [
            'logo', 'icon', 'banner', 'ad', 'sprite', 'button',
            'arrow', 'star', 'heart', 'check', 'close', 'menu',
            'header', 'footer', 'nav', 'sidebar', 'widget'
        ]
        
        if any(noise in url_lower for noise in noise_patterns):
            return False
        
        # 商品画像らしいパターン
        product_patterns = [
            '/i/o/', '/i/n/', '/i/c/', '/i/s/',  # Yahoo!ショッピングの画像パス
            'product', 'item', 'main', 'detail', 'gallery',
            'thumbnail', 'image', 'photo', 'pic'
        ]
        
        # 商品画像らしいパターンがあるか、または明らかに除外されていない
        if any(pattern in url_lower for pattern in product_patterns):
            return True
        
        # サイズパラメータがある場合（商品画像の可能性が高い）
        if any(size_param in url_lower for size_param in ['_s_', '_m_', '_l_', '_xl_', 'width=', 'height=']):
            return True
        
        # デフォルトで許可（Yahoo!ショッピングの画像は基本的に商品画像）
        return True
    
    def _extract_yahoo_auction_images(self, html: str) -> List[str]:
        """Yahoo!オークション画像抽出（改善版）"""
        urls = []
        
        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, 'html.parser')
            
            # 1. 商品画像のセレクタ
            product_selectors = [
                'img[class*="product-image"]',
                'img[class*="main-image"]',
                'img[class*="item-image"]',
                'img[class*="thumbnail"]',
                'img[id*="product"]',
                'img[id*="main"]',
                'img[id*="item"]',
                'img[class*="auction-image"]'
            ]
            
            for selector in product_selectors:
                img_elements = soup.select(selector)
                for img in img_elements:
                    src = img.get('src') or img.get('data-src') or img.get('data-original')
                    if src and self._is_yahoo_auction_product_image(src):
                        urls.append(src)
            
            # 2. Yahoo!オークションの画像パターン
            auction_patterns = [
                r'https?://auctions\.c\.yimg\.jp/images\.auctions\.yahoo\.co\.jp/image/[^"\s]+\.(?:jpg|jpeg|png|webp)',
                r'https?://auctions\.c\.yimg\.jp/[^"\s]+\.(?:jpg|jpeg|png|webp)',
                r'<img[^>]+src=["\']([^"\']*(?:auctions\.c\.yimg\.jp)[^"\']*\.(?:jpg|jpeg|png|webp))["\'][^>]*>'
            ]
            
            for pattern in auction_patterns:
                for match in re.finditer(pattern, html, re.IGNORECASE):
                    url = match.group(1) if len(match.groups()) > 0 else match.group(0)
                    if self._is_yahoo_auction_product_image(url):
                        urls.append(url)
            
            # 3. 汎用imgタグからYahoo!オークション画像を抽出
            img_elements = soup.select('img')
            for img in img_elements:
                src = img.get('src') or img.get('data-src') or img.get('data-original')
                if src and self._is_yahoo_auction_product_image(src):
                    if src not in urls:  # 重複を避ける
                        urls.append(src)
                        
        except ImportError:
            # BeautifulSoupが利用できない場合は正規表現のみ
            auction_pattern = r'https?://auctions\.c\.yimg\.jp/images\.auctions\.yahoo\.co\.jp/image/[^"\s]+\.(?:jpg|jpeg|png|webp)'
            for match in re.finditer(auction_pattern, html, re.IGNORECASE):
                url = match.group(0)
                if self._is_yahoo_auction_product_image(url):
                    urls.append(url)
        except Exception as e:
            pass
        
        return urls
    
    def _is_yahoo_auction_product_image(self, url: str) -> bool:
        """Yahoo!オークションの商品画像かどうかを判定"""
        url_lower = url.lower()
        
        # Yahoo!オークションのドメインチェック
        if not any(domain in url_lower for domain in ['auctions.c.yimg.jp']):
            return False
        
        # ノイズ除去
        noise_patterns = [
            'logo', 'icon', 'banner', 'ad', 'sprite', 'button',
            'arrow', 'star', 'heart', 'check', 'close', 'menu',
            'header', 'footer', 'nav', 'sidebar', 'widget'
        ]
        
        if any(noise in url_lower for noise in noise_patterns):
            return False
        
        # 商品画像らしいパターン
        product_patterns = [
            'product', 'item', 'main', 'detail', 'gallery',
            'thumbnail', 'image', 'photo', 'pic', 'auction'
        ]
        
        # 商品画像らしいパターンがあるか、または明らかに除外されていない
        if any(pattern in url_lower for pattern in product_patterns):
            return True
        
        # サイズパラメータがある場合（商品画像の可能性が高い）
        if any(size_param in url_lower for size_param in ['_s_', '_m_', '_l_', '_xl_', 'width=', 'height=']):
            return True
        
        # デフォルトで許可（Yahoo!オークションの画像は基本的に商品画像）
        return True
    
    def _extract_rakuma_images(self, html: str) -> List[str]:
        """ラクマ画像抽出（完全書き直し版）"""
        urls = []
        
        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, 'html.parser')
            
            print(f"🔍 ラクマ画像抽出開始 - HTML長: {len(html)}")
            
            # 1. まず全てのimgタグを取得してデバッグ
            all_imgs = soup.find_all('img')
            print(f"📸 全imgタグ数: {len(all_imgs)}")
            
            # 2. ラクマ特有の画像URLパターンを直接検索（拡張版）
            import re
            rakuma_patterns = [
                r'https://img\.fril\.jp/[^"\s]+\.(jpg|jpeg|png|webp)',
                r'https://[^"\s]*rakuma[^"\s]*\.(jpg|jpeg|png|webp)',
                r'https://[^"\s]*fril[^"\s]*\.(jpg|jpeg|png|webp)',
                r'https://[^"\s]*\.fril\.jp[^"\s]*\.(jpg|jpeg|png|webp)',
                r'https://[^"\s]*rakuma\.jp[^"\s]*\.(jpg|jpeg|png|webp)',
                r'https://[^"\s]*\.rakuma\.jp[^"\s]*\.(jpg|jpeg|png|webp)',
                r'https://[^"\s]*\.rakuma[^"\s]*\.(jpg|jpeg|png|webp)',
                r'https://[^"\s]*\.fril[^"\s]*\.(jpg|jpeg|png|webp)',
                r'https://[^"\s]*rakuma[^"\s]*img[^"\s]*\.(jpg|jpeg|png|webp)',
                r'https://[^"\s]*fril[^"\s]*img[^"\s]*\.(jpg|jpeg|png|webp)'
            ]
            
            for pattern in rakuma_patterns:
                matches = re.findall(pattern, html, re.IGNORECASE)
                for match in matches:
                    if isinstance(match, tuple):
                        url = match[0] if match[0].startswith('http') else f"https://img.fril.jp/{match[0]}"
                    else:
                        url = match
                    if url and url not in urls:
                        urls.append(url)
                        print(f"🎯 パターンマッチ: {url}")
            
            # 3. メイン商品画像エリアを特定（厳格版 - 関連商品を除外）
            main_selectors = [
                # メイン商品画像エリア（関連商品エリアを除外）
                'div[class*="item-image"]:not([class*="related"]):not([class*="recommend"]):not([class*="similar"]):not([class*="other"]):not([class*="more"]) img',
                'div[class*="product-image"]:not([class*="related"]):not([class*="recommend"]):not([class*="similar"]):not([class*="other"]):not([class*="more"]) img', 
                'div[class*="main-image"]:not([class*="related"]):not([class*="recommend"]):not([class*="similar"]):not([class*="other"]):not([class*="more"]) img',
                'div[class*="item-photo"]:not([class*="related"]):not([class*="recommend"]):not([class*="similar"]):not([class*="other"]):not([class*="more"]) img',
                'div[class*="product-photo"]:not([class*="related"]):not([class*="recommend"]):not([class*="similar"]):not([class*="other"]):not([class*="more"]) img',
                'div[class*="item-gallery"]:not([class*="related"]):not([class*="recommend"]):not([class*="similar"]):not([class*="other"]):not([class*="more"]) img',
                'div[class*="product-gallery"]:not([class*="related"]):not([class*="recommend"]):not([class*="similar"]):not([class*="other"]):not([class*="more"]) img',
                'div[class*="item-slider"]:not([class*="related"]):not([class*="recommend"]):not([class*="similar"]):not([class*="other"]):not([class*="more"]) img',
                'div[class*="product-slider"]:not([class*="related"]):not([class*="recommend"]):not([class*="similar"]):not([class*="other"]):not([class*="more"]) img',
                'div[class*="item-carousel"]:not([class*="related"]):not([class*="recommend"]):not([class*="similar"]):not([class*="other"]):not([class*="more"]) img',
                'div[class*="product-carousel"]:not([class*="related"]):not([class*="recommend"]):not([class*="similar"]):not([class*="other"]):not([class*="more"]) img',
                'div[class*="item-swiper"]:not([class*="related"]):not([class*="recommend"]):not([class*="similar"]):not([class*="other"]):not([class*="more"]) img',
                'div[class*="product-swiper"]:not([class*="related"]):not([class*="recommend"]):not([class*="similar"]):not([class*="other"]):not([class*="more"]) img',
                
                # メイン商品画像の直接セレクタ（関連商品を除外）
                'img[class*="item-image"]:not([class*="related"]):not([class*="recommend"]):not([class*="similar"]):not([class*="other"]):not([class*="more"])',
                'img[class*="product-image"]:not([class*="related"]):not([class*="recommend"]):not([class*="similar"]):not([class*="other"]):not([class*="more"])',
                'img[class*="main-image"]:not([class*="related"]):not([class*="recommend"]):not([class*="similar"]):not([class*="other"]):not([class*="more"])',
                'img[class*="item-photo"]:not([class*="related"]):not([class*="recommend"]):not([class*="similar"]):not([class*="other"]):not([class*="more"])',
                'img[class*="product-photo"]:not([class*="related"]):not([class*="recommend"]):not([class*="similar"]):not([class*="other"]):not([class*="more"])',
                'img[class*="item-gallery"]:not([class*="related"]):not([class*="recommend"]):not([class*="similar"]):not([class*="other"]):not([class*="more"])',
                'img[class*="product-gallery"]:not([class*="related"]):not([class*="recommend"]):not([class*="similar"]):not([class*="other"]):not([class*="more"])',
                'img[class*="item-slider"]:not([class*="related"]):not([class*="recommend"]):not([class*="similar"]):not([class*="other"]):not([class*="more"])',
                'img[class*="product-slider"]:not([class*="related"]):not([class*="recommend"]):not([class*="similar"]):not([class*="other"]):not([class*="more"])',
                'img[class*="item-carousel"]:not([class*="related"]):not([class*="recommend"]):not([class*="similar"]):not([class*="other"]):not([class*="more"])',
                'img[class*="product-carousel"]:not([class*="related"]):not([class*="recommend"]):not([class*="similar"]):not([class*="other"]):not([class*="more"])',
                'img[class*="item-swiper"]:not([class*="related"]):not([class*="recommend"]):not([class*="similar"]):not([class*="other"]):not([class*="more"])',
                'img[class*="product-swiper"]:not([class*="related"]):not([class*="recommend"]):not([class*="similar"]):not([class*="other"]):not([class*="more"])'
            ]
            
            for selector in main_selectors:
                img_elements = soup.select(selector)
                print(f"🔍 セレクタ '{selector}' で {len(img_elements)} 個の画像を発見")
                for img in img_elements:
                    src = img.get('src') or img.get('data-src') or img.get('data-original') or img.get('data-lazy')
                    if src and not self._is_noise_image(src) and self._is_rakuma_product_image(src):
                        if src not in urls:  # 重複を避ける
                            urls.append(src)
                            print(f"✅ 画像追加: {src}")
            
            # 4. 関連商品エリアを除外して、残りのimgタグから抽出（厳格版）
            related_sections = soup.select('div[class*="related"], div[class*="recommend"], div[class*="similar"], div[class*="other"], div[class*="more"], div[class*="suggest"], div[class*="recommendation"], div[class*="also"], div[class*="bought"], div[class*="viewed"]')
            related_img_elements = []
            for section in related_sections:
                related_img_elements.extend(section.select('img'))
            
            print(f"🚫 関連商品エリアの画像数: {len(related_img_elements)}")
            
            # 全てのimgタグから関連商品以外を抽出（より厳格に）
            all_img_elements = soup.select('img')
            for img in all_img_elements:
                # 関連商品エリアの画像は除外
                if img in related_img_elements:
                    continue
                
                # 親要素が関連商品エリアかチェック
                parent = img.parent
                is_related = False
                while parent and parent.name != 'body':
                    if any(keyword in str(parent.get('class', [])).lower() for keyword in ['related', 'recommend', 'similar', 'other', 'more', 'suggest', 'recommendation', 'also', 'bought', 'viewed']):
                        is_related = True
                        break
                    parent = parent.parent
                
                if is_related:
                    continue
                    
                # より多くの属性から画像URLを取得
                src = (img.get('src') or 
                       img.get('data-src') or 
                       img.get('data-original') or 
                       img.get('data-lazy') or
                       img.get('data-srcset') or
                       img.get('data-zoom') or
                       img.get('data-large') or
                       img.get('data-medium') or
                       img.get('data-small') or
                       img.get('data-thumbnail') or
                       img.get('data-preview'))
                
                if src and not self._is_noise_image(src) and self._is_rakuma_product_image(src):
                    if src not in urls:  # 重複を避ける
                        urls.append(src)
                        print(f"✅ 追加画像: {src}")
            
            # 5. JavaScript内の画像URLをより積極的に抽出
            js_patterns = [
                r'["\']https?://[^"\']*fril\.jp[^"\']*\.(?:jpg|jpeg|png|webp)["\']',
                r'["\']https?://img\.fril\.jp[^"\']*\.(?:jpg|jpeg|png|webp)["\']',
                r'["\']https?://[^"\']*rakuma[^"\']*\.(?:jpg|jpeg|png|webp)["\']',
                r'["\']https?://[^"\']*\.fril\.jp[^"\']*\.(?:jpg|jpeg|png|webp)["\']',
                r'["\']https?://[^"\']*\.rakuma\.jp[^"\']*\.(?:jpg|jpeg|png|webp)["\']',
                r'["\']https?://[^"\']*\.rakuma[^"\']*\.(?:jpg|jpeg|png|webp)["\']',
                r'["\']https?://[^"\']*\.fril[^"\']*\.(?:jpg|jpeg|png|webp)["\']',
                r'["\']https?://[^"\']*rakuma[^"\']*img[^"\']*\.(?:jpg|jpeg|png|webp)["\']',
                r'["\']https?://[^"\']*fril[^"\']*img[^"\']*\.(?:jpg|jpeg|png|webp)["\']'
            ]
            
            for pattern in js_patterns:
                for match in re.finditer(pattern, html, re.IGNORECASE):
                    url = match.group(0).strip('"\'')
                    if not self._is_noise_image(url) and self._is_rakuma_product_image(url):
                        if url not in urls:  # 重複を避ける
                            urls.append(url)
                            print(f"🎯 JS画像: {url}")
            
            print(f"🎯 抽出完了 - 合計 {len(urls)} 枚の画像")
                        
        except ImportError:
            # BeautifulSoupが利用できない場合は正規表現のみ
            fril_pattern = r'https?://img\.fril\.jp/img/[^"\s]+\.(?:jpg|jpeg|png|webp)'
            for match in re.finditer(fril_pattern, html, re.IGNORECASE):
                url = match.group(0)
                if self._is_rakuma_product_image(url):
                    urls.append(url)
        except Exception as e:
            print(f"❌ エラー: {e}")
        
        # 重複除去（より厳密に）
        unique_urls = []
        seen_bases = set()
        for url in urls:
            base_url = self._get_base_image_url(url)
            if base_url not in seen_bases:
                seen_bases.add(base_url)
                unique_urls.append(url)
        
        print(f"🔄 重複除去後: {len(unique_urls)} 枚の画像")
        
        # メイン商品画像を優先的に選択
        prioritized_urls = self._prioritize_rakuma_images(unique_urls)
        
        print(f"🎯 最終結果: {len(prioritized_urls)} 枚の画像")
        return prioritized_urls
    
    def _prioritize_rakuma_images(self, urls: List[str]) -> List[str]:
        """ラクマの画像を優先度付けしてフィルタリング"""
        if not urls:
            return urls
        
        # 画像を優先度別に分類
        high_priority = []  # 高優先度（メイン商品画像）
        medium_priority = []  # 中優先度（ギャラリー画像）
        low_priority = []  # 低優先度（その他）
        
        for url in urls:
            priority = self._get_rakuma_image_priority(url)
            if priority == 'high':
                high_priority.append(url)
            elif priority == 'medium':
                medium_priority.append(url)
            else:
                low_priority.append(url)
        
        # 優先度順に結合（最大8枚まで）
        result = []
        result.extend(high_priority[:8])  # 高優先度から最大8枚（ラクマ対応）
        result.extend(medium_priority[:2])  # 中優先度から最大2枚
        result.extend(low_priority[:2])  # 低優先度から最大2枚
        
        print(f"📊 優先度別: 高{len(high_priority)}枚, 中{len(medium_priority)}枚, 低{len(low_priority)}枚")
        print(f"🎯 最終選択: {len(result)}枚")
        
        return result[:8]
    
    def _get_rakuma_image_priority(self, url: str) -> str:
        """ラクマの画像の優先度を判定（修正版）"""
        url_lower = url.lower()
        
        # 高優先度：メイン商品画像（ラクマ特有のパターン）
        high_priority_patterns = [
            'main', 'primary', 'hero', 'featured', 'cover',
            'item-image', 'product-image', 'item-photo', 'product-photo',
            'img.fril.jp', 'asset.fril.jp',  # ラクマの画像ドメイン
            'large', 'medium', 'zoom', 'detail'  # サイズや詳細画像
        ]
        
        if any(pattern in url_lower for pattern in high_priority_patterns):
            return 'high'
        
        # 中優先度：ギャラリー画像
        medium_priority_patterns = [
            'gallery', 'slider', 'carousel', 'swiper',
            'preview', 'thumbnail'
        ]
        
        if any(pattern in url_lower for pattern in medium_priority_patterns):
            return 'medium'
        
        # 低優先度：その他（でも商品画像として有効）
        return 'low'
    
    def _is_rakuma_product_image(self, url: str) -> bool:
        """ラクマの商品画像かどうかを判定（改善版）"""
        if not url:
            return False
            
        url_lower = url.lower()
        
        # ラクマのドメインチェック（拡張版）
        rakuma_domains = ['img.fril.jp', 'fril.jp', 'rakuma.jp']
        if not any(domain in url_lower for domain in rakuma_domains):
            return False
        
        # ノイズ除去（拡張版）
        noise_patterns = [
            'logo', 'icon', 'banner', 'ad', 'advertisement', 'promo', 'sprite', 'button',
            'arrow', 'star', 'heart', 'check', 'close', 'menu', 'nav', 'navigation',
            'header', 'footer', 'sidebar', 'widget', 'avatar', 'profile', 'user',
            'rating', 'review', 'comment', 'social', 'facebook', 'twitter', 'instagram',
            'line', 'youtube', 'play', 'pause', 'stop', 'next', 'prev', 'loading',
            'spinner', 'error', 'warning', 'info', 'cross', 'plus', 'minus', 'back',
            'forward', 'up', 'down', 'left', 'right', 'search', 'cart', 'bag', 'like',
            'share', 'bookmark', 'print', 'download', 'upload', 'edit', 'delete',
            'save', 'cancel', 'submit', 'send', 'receive'
        ]
        
        if any(noise in url_lower for noise in noise_patterns):
            return False
        
        # 商品画像らしいパターン（拡張版）
        product_patterns = [
            'product', 'item', 'main', 'detail', 'gallery', 'thumbnail', 'image',
            'photo', 'pic', 'fril', 'picture', 'slider', 'carousel', 'swiper',
            'zoom', 'preview', 'large', 'medium', 'small', 'original'
        ]
        
        # 商品画像らしいパターンがあるかチェック
        if any(pattern in url_lower for pattern in product_patterns):
            return True
        
        # サイズパラメータがある場合（商品画像の可能性が高い）
        size_params = ['_s_', '_m_', '_l_', '_xl_', 'width=', 'height=', 'w=', 'h=', 'size=']
        if any(size_param in url_lower for size_param in size_params):
            return True
        
        # 画像ファイル拡張子がある場合
        image_extensions = ['.jpg', '.jpeg', '.png', '.webp', '.gif']
        if any(ext in url_lower for ext in image_extensions):
            return True
        
        # デフォルトで許可（ラクマの画像は基本的に商品画像）
        return True
    
    def _extract_mercari_images(self, page_url: str, html: str) -> List[str]:
        """メルカリ画像抽出（改善版）"""
        urls = []
        
        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, 'html.parser')
            
            # 1. 商品画像のセレクタ
            product_selectors = [
                'img[class*="product-image"]',
                'img[class*="main-image"]',
                'img[class*="item-image"]',
                'img[class*="thumbnail"]',
                'img[id*="product"]',
                'img[id*="main"]',
                'img[id*="item"]',
                'img[class*="mercari-image"]'
            ]
            
            for selector in product_selectors:
                img_elements = soup.select(selector)
                for img in img_elements:
                    src = img.get('src') or img.get('data-src') or img.get('data-original')
                    if src and self._is_mercari_product_image(src):
                        urls.append(src)
            
            # 2. NEXT_DATA から抽出
            next_data_pattern = r'<script[^>]+id=["\']__NEXT_DATA__["\'][^>]*>([\s\S]*?)</script>'
            for match in re.finditer(next_data_pattern, html, re.IGNORECASE):
                try:
                    import json
                    data = json.loads(match.group(1))
                    found_urls = self._deep_find_urls(data)
                    for url in found_urls:
                        if self._is_mercari_product_image(url):
                            urls.append(url)
                except:
                    pass
        
            # 3. メルカリの画像パターン
            mercari_patterns = [
                r'https?://(?:static|mpstatic)\.mercdn\.net/[^"\s]+\.(?:jpg|jpeg|png|webp)',
                r'https?://images\.mercari-media\.[^"\s]+\.(?:jpg|jpeg|png|webp)',
                r'<img[^>]+src=["\']([^"\']*(?:mercdn\.net|mercari-media)[^"\']*\.(?:jpg|jpeg|png|webp))["\'][^>]*>'
            ]
            
            for pattern in mercari_patterns:
                for match in re.finditer(pattern, html, re.IGNORECASE):
                    url = match.group(1) if len(match.groups()) > 0 else match.group(0)
                    if self._is_mercari_product_image(url):
                        urls.append(url)
            
            # 4. 汎用imgタグからメルカリ画像を抽出
            img_elements = soup.select('img')
            for img in img_elements:
                src = img.get('src') or img.get('data-src') or img.get('data-original')
                if src and self._is_mercari_product_image(src):
                    if src not in urls:  # 重複を避ける
                        urls.append(src)
                        
        except ImportError:
            # BeautifulSoupが利用できない場合は正規表現のみ
            mercari_patterns = [
                r'https?://(?:static|mpstatic)\.mercdn\.net/[^"\s]+\.(?:jpg|jpeg|png|webp)',
                r'https?://images\.mercari-media\.[^"\s]+\.(?:jpg|jpeg|png|webp)'
            ]
            
            for pattern in mercari_patterns:
                for match in re.finditer(pattern, html, re.IGNORECASE):
                    url = match.group(0)
                    if self._is_mercari_product_image(url):
                        urls.append(url)
        except Exception as e:
            pass
        
        return urls
    
    def _is_mercari_product_image(self, url: str) -> bool:
        """メルカリの商品画像かどうかを判定"""
        url_lower = url.lower()
        
        # メルカリのドメインチェック
        if not any(domain in url_lower for domain in ['mercdn.net', 'mercari-media']):
            return False
        
        # ノイズ除去
        noise_patterns = [
            'logo', 'icon', 'banner', 'ad', 'sprite', 'button',
            'arrow', 'star', 'heart', 'check', 'close', 'menu',
            'header', 'footer', 'nav', 'sidebar', 'widget'
        ]
        
        if any(noise in url_lower for noise in noise_patterns):
            return False
        
        # 商品画像らしいパターン
        product_patterns = [
            'product', 'item', 'main', 'detail', 'gallery',
            'thumbnail', 'image', 'photo', 'pic', 'mercari'
        ]
        
        # 商品画像らしいパターンがあるか、または明らかに除外されていない
        if any(pattern in url_lower for pattern in product_patterns):
            return True
        
        # サイズパラメータがある場合（商品画像の可能性が高い）
        if any(size_param in url_lower for size_param in ['_s_', '_m_', '_l_', '_xl_', 'width=', 'height=']):
            return True
        
        # デフォルトで許可（メルカリの画像は基本的に商品画像）
        return True
    
    def _extract_generic_images(self, html: str) -> List[str]:
        """汎用画像抽出"""
        urls = []
        
        # og:image
        og_pattern = r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']'
        for match in re.finditer(og_pattern, html, re.IGNORECASE):
            urls.append(match.group(1))
        
        # img タグ
        img_pattern = r'<img[^>]+src=["\']([^"\']+\.(?:jpg|jpeg|png|webp)[^"\']*)["\'][^>]*>'
        for match in re.finditer(img_pattern, html, re.IGNORECASE):
            urls.append(match.group(1))
        
        # data-src
        data_src_pattern = r'<img[^>]+data-(?:src|original|image)=["\']([^"\']+\.(?:jpg|jpeg|png|webp)[^"\']*)["\'][^>]*>'
        for match in re.finditer(data_src_pattern, html, re.IGNORECASE):
            urls.append(match.group(1))
        
        return urls
    
    def _get_json_ld_blocks(self, html: str) -> List[dict]:
        """JSON-LDブロックを取得"""
        blocks = []
        pattern = r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>([\s\S]*?)</script>'
        
        for match in re.finditer(pattern, html, re.IGNORECASE):
            try:
                data = json.loads(match.group(1))
                if isinstance(data, list):
                    blocks.extend(data)
                else:
                    blocks.append(data)
            except:
                pass
        
        return blocks
    
    def _deep_find_urls(self, obj, urls=None) -> List[str]:
        """オブジェクトから画像URLを深く検索"""
        if urls is None:
            urls = []
        
        if isinstance(obj, str):
            if re.search(r'\.(jpg|jpeg|png|webp)(\?|#|$)', obj, re.IGNORECASE):
                urls.append(obj)
        elif isinstance(obj, list):
            for item in obj:
                self._deep_find_urls(item, urls)
        elif isinstance(obj, dict):
            for value in obj.values():
                self._deep_find_urls(value, urls)
        
        return urls
    
    def _normalize_image_url(self, page_url: str, image_url: str) -> str:
        """画像URL正規化"""
        if image_url.startswith('//'):
            image_url = 'https:' + image_url
        elif image_url.startswith('/'):
            parsed = urlparse(page_url)
            image_url = f"{parsed.scheme}://{parsed.netloc}{image_url}"
        
        return image_url
    
    def _apply_domain_filter(self, page_url: str, urls: List[str]) -> List[str]:
        """ドメインフィルタ適用"""
        host = urlparse(page_url).netloc.lower()
        filtered = []
        
        for url in urls:
            url_lower = url.lower()
            
            # 強化されたノイズ除去
            noise_patterns = [
                'sprite', 'icon', 'logo', 'banner', 'ads', 'tracking', 'pixel',
                'beacon', 'counter', 'analytics', 'affiliate', 'partner',
                'sponsor', 'campaign', 'promotion', 'offer', 'discount',
                'sale', 'deal', 'coupon', 'voucher', 'gift', 'reward',
                'placeholder', 'default', 'empty', 'blank', 'transparent',
                'watermark', 'copyright', 'trademark', 'brand', 'company',
                'corp', 'organization', 'institution', 'government', 'official',
                'public', 'system', 'admin', 'cms', 'api', 'ajax', 'json',
                'xml', 'rss', 'feed', 'thumb', 'thumbnail', 'small', 'mini',
                'tiny', 'micro', 'pixel', '16x16', '24x24', '32x32', '48x48',
                '64x64', '96x96', '128x128', 'avatar', 'profile', 'user',
                'member', 'seller', 'rating', 'review', 'comment', 'social',
                'facebook', 'twitter', 'instagram', 'line', 'youtube'
            ]
            
            if any(noise in url_lower for noise in noise_patterns):
                continue
            
            # ドメイン別フィルタ（強化版）
            if 'amazon.' in host:
                if '/images/I/' in url and 'amazon.com' in url:
                    filtered.append(url)
            elif 'rakuten.co.jp' in host or 'r10s.jp' in host:
                if any(cdn in url for cdn in ['r10s.jp', 'image.rakuten.co.jp', 'thumbnail.image.rakuten.co.jp']):
                    filtered.append(url)
            elif 'shopping.yahoo.co.jp' in host:
                if 'item-shopping.c.yimg.jp' in url and '/i/(o|n|c|s)/' in url:
                    filtered.append(url)
            elif 'fril.jp' in host or 'rakuma' in host:
                # ラクマの厳格なフィルタリング
                if 'img.fril.jp' in url and '/img/' in url:
                    # 商品画像らしいパターンのみ許可
                    if any(pattern in url_lower for pattern in ['product', 'item', 'main', 'detail', 'gallery', 'photo', 'picture']):
                        filtered.append(url)
                    # サイズパラメータがある場合は許可
                    elif any(size_param in url_lower for size_param in ['_s_', '_m_', '_l_', '_xl_', 'width=', 'height=', 'w=', 'h=', 'size=']):
                        filtered.append(url)
                    # 画像ファイル拡張子がある場合は許可
                    elif any(ext in url_lower for ext in ['.jpg', '.jpeg', '.png', '.webp', '.gif']):
                        filtered.append(url)
            else:
                filtered.append(url)
        
        return filtered
    
    def _squareize_image_url(self, url: str) -> str:
        """画像URLを正方形化"""
        if not self.force_square:
            return url
        
        size = f"{self.square_size}x{self.square_size}"
        
        # Yahoo!ショッピング
        if 'item-shopping.c.yimg.jp' in url:
            url = re.sub(r'([?&])(?:_ex|_os|_src|_rw|_yc)=[^&#]*', r'\1', url)
            url = re.sub(r'[?&]$', '', url)
            return url + ('&' if '?' in url else '?') + f'_ex={size}'
        
        # 楽天
        if 'rakuten.co.jp' in url or 'r10s.jp' in url:
            url = re.sub(r'([?&])_ex=[^&#]*', r'\1', url)
            url = re.sub(r'[?&]$', '', url)
            return url + ('&' if '?' in url else '?') + f'_ex={size}'
        
        return url

    def _extract_paypay_images_safe(self, html: str) -> List[str]:
        """PayPayフリマ専用の安全な画像抽出（他のサイトに影響しない）"""
        urls = []
        
        # BeautifulSoupオブジェクトを作成
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, 'html.parser')
        
        # PayPayフリマの商品画像セレクタ（より厳密）
        paypay_selectors = [
            # 商品画像のメインセクション
            '[data-testid="item-images"] img',
            '[data-testid="item-image"] img',
            '.item-images img',
            '.product-images img',
            '.item-image img',
            '.product-image img',
            
            # メイン画像
            '.main-image img',
            '.primary-image img',
            '.hero-image img',
            '.featured-image img',
            
            # 商品詳細画像
            '.item-detail img',
            '.item-photo img',
            '.item-picture img',
            '.item-img img'
        ]
        
        # セレクタベースの抽出
        for selector in paypay_selectors:
            img_elems = soup.select(selector)
            if img_elems:
                print(f"PayPay: セレクタ '{selector}' で {len(img_elems)}個の要素を発見")
                for img in img_elems:
                    src = img.get('src') or img.get('data-src') or img.get('data-original')
                    if src and src.startswith('http') and self._is_paypay_product_image(src):
                        urls.append(src)
                        print(f"PayPay: 商品画像発見: {src}")
                break  # 最初に見つかったセレクタで十分
        
        # セレクタで画像が見つからない場合は、正規表現で補完
        if not urls:
            print("PayPay: セレクタで画像が見つからないため、正規表現で補完")
            paypay_patterns = [
                r'https?://auctions\.c\.yimg\.jp/images\.auctions\.yahoo\.co\.jp/image/[^"\s]+\.(?:jpg|jpeg|png|webp)',
                r'https?://item-shopping\.c\.yimg\.jp/[^"\s]+\.(?:jpg|jpeg|png|webp)'
            ]
            
            for pattern in paypay_patterns:
                matches = list(re.finditer(pattern, html, re.IGNORECASE))
                print(f"PayPay: パターン '{pattern}' で {len(matches)}個のマッチ")
                for match in matches:
                    url = match.group(0)
                    if self._is_paypay_product_image(url):
                        urls.append(url)
                        print(f"PayPay: 正規表現で商品画像発見: {url}")
        
        print(f"PayPay: 最終抽出結果 - {len(urls)}枚")
        return urls

    def _is_paypay_product_image(self, url: str) -> bool:
        """PayPayフリマの商品画像かどうかを判定（厳密）"""
        url_lower = url.lower()
        
        # 明らかに商品画像でないものを除外
        exclude_patterns = [
            'sprite', 'icon', 'logo', 'banner', 'ads', 'tracking',
            'button', 'arrow', 'star', 'heart', 'check', 'close',
            'menu', 'nav', 'header', 'footer', 'sidebar',
            'thumb', 'small', 'mini', 'tiny', 'profile', 'avatar',
            'background', 'pattern', 'texture', 'border', 'shadow',
            'gradient', 'overlay', 'mask', 'placeholder', 'loading',
            'error', '404', 'no-image', 'default', 'fallback'
        ]
        
        for pattern in exclude_patterns:
            if pattern in url_lower:
                return False
        
        # PayPayフリマの商品画像に特化したパターン
        paypay_product_patterns = [
            'auctions.c.yimg.jp/images.auctions.yahoo.co.jp/image',
            'item-shopping.c.yimg.jp'
        ]
        
        # 重要なパターンが含まれているかチェック
        has_critical_pattern = any(pattern in url_lower for pattern in paypay_product_patterns)
        
        return has_critical_pattern

    def _extract_amazon_script_images(self, html: str) -> List[str]:
        """Amazonのスクリプトタグ内の画像データを抽出"""
        urls = []
        
        # スクリプトタグ内の画像データパターン
        script_patterns = [
            # ImageBlock.data
            r'window\.amazon\.ImageBlock\.data\s*=\s*(\{.*?\});',
            # P.when内のImageBlock.data
            r'P\.when\(.*?\)\.execute\(function\(\)\s*\{\s*.*?window\.amazon\.ImageBlock\.data\s*=\s*(\{.*?\});',
            # colorImages
            r'colorImages\s*:\s*(\{.*?\})',
            # imageGalleryData
            r'imageGalleryData\s*:\s*(\{.*?\})',
            # その他の画像データ
            r'imageData\s*:\s*(\{.*?\})',
            r'imageUrls\s*:\s*(\[.*?\])',
        ]
        
        for pattern in script_patterns:
            for match in re.finditer(pattern, html, re.DOTALL):
                try:
                    data_str = match.group(1)
                    # JSONとして解析を試行
                    if data_str.startswith('{'):
                        data = json.loads(data_str)
                        urls.extend(self._extract_urls_from_dict(data))
                    elif data_str.startswith('['):
                        data = json.loads(data_str)
                        urls.extend(self._extract_urls_from_list(data))
                except:
                    # JSON解析に失敗した場合は、URLパターンを直接検索
                    url_pattern = r'https?://[^"\s]+\.(?:jpg|jpeg|png|webp)'
                    for url_match in re.finditer(url_pattern, data_str, re.IGNORECASE):
                        url = url_match.group(0)
                        if 'amazon.com' in url or 'amazonaws.com' in url:
                            urls.append(url)
        
        return urls
    
    def _extract_amazon_meta_images(self, html: str) -> List[str]:
        """Amazonのメタタグから画像を抽出"""
        urls = []
        
        # og:image
        og_pattern = r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']'
        for match in re.finditer(og_pattern, html, re.IGNORECASE):
            url = match.group(1)
            if 'amazon.com' in url or 'amazonaws.com' in url:
                urls.append(url)
        
        # twitter:image
        twitter_pattern = r'<meta[^>]+name=["\']twitter:image["\'][^>]+content=["\']([^"\']+)["\']'
        for match in re.finditer(twitter_pattern, html, re.IGNORECASE):
            url = match.group(1)
            if 'amazon.com' in url or 'amazonaws.com' in url:
                urls.append(url)
        
        return urls
    
    def _extract_urls_from_dict(self, data: dict) -> List[str]:
        """辞書から画像URLを抽出"""
        urls = []
        
        for key, value in data.items():
            if isinstance(value, str):
                if value.startswith('http') and any(ext in value.lower() for ext in ['.jpg', '.jpeg', '.png', '.webp']):
                    urls.append(value)
            elif isinstance(value, dict):
                urls.extend(self._extract_urls_from_dict(value))
            elif isinstance(value, list):
                urls.extend(self._extract_urls_from_list(value))
        
        return urls
    
    def _extract_urls_from_list(self, data: list) -> List[str]:
        """リストから画像URLを抽出"""
        urls = []
        
        for item in data:
            if isinstance(item, str):
                if item.startswith('http') and any(ext in item.lower() for ext in ['.jpg', '.jpeg', '.png', '.webp']):
                    urls.append(item)
            elif isinstance(item, dict):
                urls.extend(self._extract_urls_from_dict(item))
            elif isinstance(item, list):
                urls.extend(self._extract_urls_from_list(item))
        
        return urls

    # ===== 新しいサイトの画像抽出機能 =====
    
    def _extract_rakuten_books_images(self, html: str) -> List[str]:
        """楽天ブックス画像抽出"""
        return self._extract_generic_site_images(html, 'rakuten-books')
    
    def _extract_geo_images(self, html: str) -> List[str]:
        """GEO画像抽出"""
        return self._extract_generic_site_images(html, 'geo')
    
    def _extract_suruga_images(self, html: str) -> List[str]:
        """駿河屋画像抽出"""
        return self._extract_generic_site_images(html, 'suruga')
    
    def _extract_offmall_images(self, html: str) -> List[str]:
        """オフモール画像抽出"""
        return self._extract_generic_site_images(html, 'offmall')
    
    def _extract_trefak_images(self, html: str) -> List[str]:
        """トレファク画像抽出"""
        return self._extract_generic_site_images(html, 'trefak')
    
    def _extract_loft_images(self, html: str) -> List[str]:
        """LOFT画像抽出"""
        return self._extract_generic_site_images(html, 'loft')
    
    def _extract_disney_images(self, html: str) -> List[str]:
        """Disney画像抽出"""
        return self._extract_generic_site_images(html, 'disney')
    
    def _extract_kotobukiya_images(self, html: str) -> List[str]:
        """コトブキヤ画像抽出"""
        return self._extract_generic_site_images(html, 'kotobukiya')
    
    def _extract_sony_images(self, html: str) -> List[str]:
        """ソニー画像抽出"""
        return self._extract_generic_site_images(html, 'sony')
    
    def _extract_nojima_images(self, html: str) -> List[str]:
        """ノジマ画像抽出"""
        return self._extract_generic_site_images(html, 'nojima')
    
    def _extract_2nd_street_images(self, html: str) -> List[str]:
        """2nd STREET画像抽出"""
        return self._extract_generic_site_images(html, '2nd-street')
    
    def _extract_digimart_images(self, html: str) -> List[str]:
        """デジマート画像抽出"""
        return self._extract_generic_site_images(html, 'digimart')
    
    def _extract_kitamura_images(self, html: str) -> List[str]:
        """キタムラ画像抽出"""
        return self._extract_generic_site_images(html, 'kitamura')
    
    def _extract_sofmap_images(self, html: str) -> List[str]:
        """ソフマップ画像抽出"""
        return self._extract_generic_site_images(html, 'sofmap')
    
    def _extract_onitsuka_images(self, html: str) -> List[str]:
        """オニツカタイガー画像抽出"""
        return self._extract_generic_site_images(html, 'onitsuka')
    
    def _extract_premium_bandai_images(self, html: str) -> List[str]:
        """プレミアムバンダイ画像抽出"""
        return self._extract_generic_site_images(html, 'premium-bandai')
    
    def _extract_toysrus_images(self, html: str) -> List[str]:
        """トイザらス画像抽出"""
        return self._extract_generic_site_images(html, 'toysrus')
    
    def _extract_donguri_images(self, html: str) -> List[str]:
        """どんぐり共和国画像抽出"""
        return self._extract_generic_site_images(html, 'donguri')
    
    def _extract_pokemon_center_images(self, html: str) -> List[str]:
        """ポケモンオンラインセンター画像抽出"""
        return self._extract_generic_site_images(html, 'pokemon-center')
    
    def _extract_uniqlo_images(self, html: str) -> List[str]:
        """ユニクロ画像抽出"""
        return self._extract_generic_site_images(html, 'uniqlo')
    
    def _extract_bigcamera_images(self, html: str) -> List[str]:
        """ビッグカメラ画像抽出"""
        return self._extract_generic_site_images(html, 'bigcamera')
    
    def _extract_starbucks_images(self, html: str) -> List[str]:
        """スターバックス画像抽出"""
        return self._extract_generic_site_images(html, 'starbucks')
    
    def _extract_yodobashi_images(self, html: str) -> List[str]:
        """ヨドバシカメラ画像抽出"""
        return self._extract_generic_site_images(html, 'yodobashi')
    
    def _extract_generic_site_images(self, html: str, site_name: str) -> List[str]:
        """汎用サイト画像抽出（改善版）"""
        urls = []
        
        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, 'html.parser')
            
            # 1. 商品画像のセレクタ
            product_selectors = [
                'img[class*="product-image"]',
                'img[class*="main-image"]',
                'img[class*="item-image"]',
                'img[class*="thumbnail"]',
                'img[id*="product"]',
                'img[id*="main"]',
                'img[id*="item"]',
                'img[class*="gallery-image"]',
                'img[class*="detail-image"]'
            ]
            
            for selector in product_selectors:
                img_elements = soup.select(selector)
                for img in img_elements:
                    src = img.get('src') or img.get('data-src') or img.get('data-original')
                    if src and self._is_generic_product_image(src, site_name):
                        urls.append(src)
            
            # 2. 汎用imgタグから商品画像を抽出
            img_elements = soup.select('img')
            for img in img_elements:
                src = img.get('src') or img.get('data-src') or img.get('data-original')
                if src and self._is_generic_product_image(src, site_name):
                    if src not in urls:  # 重複を避ける
                        urls.append(src)
                        
        except ImportError:
            # BeautifulSoupが利用できない場合は正規表現のみ
            img_pattern = r'<img[^>]+src=["\']([^"\']+\.(?:jpg|jpeg|png|webp))["\'][^>]*>'
            for match in re.finditer(img_pattern, html, re.IGNORECASE):
                url = match.group(1)
                if self._is_generic_product_image(url, site_name):
                    urls.append(url)
        except Exception as e:
            pass
        
        return urls
    
    def _is_generic_product_image(self, url: str, site_name: str) -> bool:
        """汎用サイトの商品画像かどうかを判定"""
        url_lower = url.lower()
        
        # ノイズ除去
        noise_patterns = [
            'logo', 'icon', 'banner', 'ad', 'sprite', 'button',
            'arrow', 'star', 'heart', 'check', 'close', 'menu',
            'header', 'footer', 'nav', 'sidebar', 'widget',
            'thumb', 'small', 'mini', 'tiny', 'profile', 'avatar',
            'background', 'pattern', 'texture', 'border', 'shadow',
            'gradient', 'overlay', 'mask', 'placeholder', 'loading',
            'error', '404', 'no-image', 'default', 'fallback'
        ]
        
        if any(noise in url_lower for noise in noise_patterns):
            return False
        
        # 商品画像らしいパターン
        product_patterns = [
            'product', 'item', 'main', 'detail', 'gallery',
            'thumbnail', 'image', 'photo', 'pic'
        ]
        
        # 商品画像らしいパターンがあるか、または明らかに除外されていない
        if any(pattern in url_lower for pattern in product_patterns):
            return True
        
        # サイズパラメータがある場合（商品画像の可能性が高い）
        if any(size_param in url_lower for size_param in ['_s_', '_m_', '_l_', '_xl_', 'width=', 'height=']):
            return True
        
        # デフォルトで許可（基本的に商品画像として扱う）
        return True


