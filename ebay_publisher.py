#!/usr/bin/env python3
"""
eBay出品機能 - 新しいInventory API対応
"""

import requests
import json
import os
import re
import time
from typing import Dict, Any, Optional
from dotenv import load_dotenv
import logging

# .envファイルを読み込み
load_dotenv()

class EbayPublisher:
    """eBay出品クラス - 新しいInventory API対応"""
    
    def __init__(self):
        # 環境設定
        self.ebay_env = os.getenv('EBAY_ENV', 'SANDBOX')
        self.client_id = os.getenv('EBAY_CLIENT_ID')
        self.client_secret = os.getenv('EBAY_CLIENT_SECRET')
        # リフレッシュトークンをURLデコード
        import urllib.parse
        raw_token = os.getenv('EBAY_REFRESH_TOKEN')
        self.refresh_token = urllib.parse.unquote(raw_token) if raw_token else None
        
        # テストモードの設定
        self.test_mode = os.getenv('EBAY_TEST_MODE', 'false').lower() == 'true'
        
        # 除外するAspectsのリスト（現在は無効化）
        self.excluded_aspects = [
            # 'California Prop 65 Warning',
            # 'Prop 65 Warning',
            # 'California Proposition 65',
            # 'CA Prop 65',
            # 'California Warning'
        ]
        
        # eBay API ベースURL
        if self.ebay_env == 'PRODUCTION':
            self.base_url = 'https://api.ebay.com'
        else:
            self.base_url = 'https://api.sandbox.ebay.com'
        
        # merchantLocationKey（発送元ロケーション）
        # 実際のeBayセラーセンターで作成されたロケーションキーを使用してください
        self.merchant_location_key = os.getenv('EBAY_MERCHANT_LOCATION_KEY', 'emilyaveus')
        
        # ポリシーID設定（プルダウンから動的に取得するため、環境変数は不要）
        
        # 配送ポリシーマッピング（プルダウン値 → 実際のポリシーID）
        self.fulfillment_policy_mapping = {
            '0.1Kg_No_Stock': '380459365022',
            '3.51-5Kg_in_Stock': '380656201022',
            '6.01-8Kg_in_Stock': '380657388022',
            '5.01-6Kg_in_Stock': '380657980022',
            '0.1Kg_in_Stock': '380658085022',
            '0.2Kg_No_stock': '380658245022',
            '0.3Kg_No_Stock': '380658267022',
            '0.4Kg_No_Stock': '380658286022',
            '0.5Kg_No_Stock': '380658301022',
            '0.6Kg_No_Stock': '380658345022',
            '0.7Kg_No_Stock': '380658418022',
            '0.71-1.5Kg_No_Stock': '380658678022',
            '1.51-1.8Kg_No_Stock': '380658693022',
            '1.81-2Kg_No_Stock': '380658712022',
            '2.01-3.5Kg_No_Stock': '380658717022',
            '3.51-5Kg_No_Stock': '380658722022',
            '5.01-6Kg_No_Stock': '380658728022',
            '6.01-8Kg_No_Stock': '380658730022',
            '8.01-10Kg_No_Stock': '380659182022',
            '8.01-10Kg_in_stock': '380659184022',
            '0.2Kg_in_Stock': '380628185022',
            '0.3Kg_in_Stock': '380628210022',
            '0.4Kg_in_Stock': '380628231022',
            '0.5Kg_in_Stock': '380650241022',
            '0.6Kg_in_Stock': '380650278022',
            '0.7Kg_in_Stock': '380650754022',
            '0.71-1.5Kg_in_Stock': '380651424022',
            '1.51-1.8Kg_in_Stock': '380653011022',
            '1.81-2Kg_in_Stock': '380653354022',
            '2.01-3.5Kg_in_Stock': '380653957022'
        }
        
        # 支払いポリシーマッピング（プルダウン値 → 実際のポリシーID）
        self.payment_policy_mapping = {
            'buyitnow': '380107556022',
            'auction': '380107529022'
        }
        
        # 返品ポリシーID（固定値）
        self.return_policy_id = '380107595022'
        
        # カテゴリ別Aspects手動マッピング（フォールバック用）
        self.category_aspects_mapping = {
            "293": {  # Computers & Tablets
                "aspects": [
                    {"name": "Brand", "required": True, "recommended": False, "additional": False, "values": ["Apple", "Dell", "HP", "Lenovo", "Samsung", "ASUS", "Acer", "Microsoft", "Other"]},
                    {"name": "Condition", "required": True, "recommended": False, "additional": False, "values": ["New", "Used", "Refurbished"]},
                    {"name": "Model", "required": False, "recommended": True, "additional": False, "values": []},
                    {"name": "Screen Size", "required": False, "recommended": True, "additional": False, "values": ["11 inch", "12 inch", "13 inch", "14 inch", "15 inch", "16 inch", "17 inch", "Other"]},
                    {"name": "Operating System", "required": False, "recommended": True, "additional": False, "values": ["Windows", "macOS", "Linux", "Chrome OS", "Other"]},
                    {"name": "Processor", "required": False, "recommended": True, "additional": False, "values": ["Intel", "AMD", "Apple M1", "Apple M2", "Other"]},
                    {"name": "Memory", "required": False, "recommended": True, "additional": False, "values": ["4GB", "8GB", "16GB", "32GB", "64GB", "Other"]},
                    {"name": "Storage", "required": False, "recommended": True, "additional": False, "values": ["128GB", "256GB", "512GB", "1TB", "2TB", "Other"]}
                ]
            },
            "11450": {  # Clothing, Shoes & Accessories
                "aspects": [
                    {"name": "Size", "required": True, "recommended": False, "additional": False, "values": ["XS", "S", "M", "L", "XL", "XXL", "XXXL", "Other"]},
                    {"name": "Color", "required": True, "recommended": False, "additional": False, "values": ["Black", "White", "Blue", "Red", "Green", "Yellow", "Pink", "Purple", "Brown", "Gray", "Other"]},
                    {"name": "Material", "required": False, "recommended": True, "additional": False, "values": ["Cotton", "Polyester", "Wool", "Silk", "Leather", "Denim", "Other"]},
                    {"name": "Style", "required": False, "recommended": True, "additional": False, "values": ["Casual", "Formal", "Sport", "Vintage", "Modern", "Other"]},
                    {"name": "Brand", "required": False, "recommended": True, "additional": False, "values": []},
                    {"name": "Condition", "required": True, "recommended": False, "additional": False, "values": ["New", "Used", "Refurbished"]}
                ]
            },
            "888": {  # Sporting Goods
                "aspects": [
                    {"name": "Brand", "required": True, "recommended": False, "additional": False, "values": ["Nike", "Adidas", "Under Armour", "Puma", "Reebok", "New Balance", "Other"]},
                    {"name": "Condition", "required": True, "recommended": False, "additional": False, "values": ["New", "Used", "Refurbished"]},
                    {"name": "Size", "required": False, "recommended": True, "additional": False, "values": ["Small", "Medium", "Large", "X-Large", "XX-Large", "Other"]},
                    {"name": "Sport", "required": False, "recommended": True, "additional": False, "values": ["Basketball", "Soccer", "Tennis", "Golf", "Running", "Football", "Baseball", "Other"]},
                    {"name": "Color", "required": False, "recommended": True, "additional": False, "values": ["Black", "White", "Blue", "Red", "Green", "Yellow", "Orange", "Other"]},
                    {"name": "Gender", "required": False, "recommended": True, "additional": False, "values": ["Men's", "Women's", "Unisex", "Youth", "Kids"]}
                ]
            },
            "143": {  # Collectibles
                "aspects": [
                    {"name": "Condition", "required": True, "recommended": False, "additional": False, "values": ["Mint", "Near Mint", "Excellent", "Good", "Fair", "Poor"]},
                    {"name": "Year", "required": False, "recommended": True, "additional": False, "values": ["2020s", "2010s", "2000s", "1990s", "1980s", "1970s", "1960s", "1950s", "Pre-1950"]},
                    {"name": "Brand", "required": False, "recommended": True, "additional": False, "values": ["Disney", "Marvel", "DC Comics", "Star Wars", "Pokemon", "Other"]},
                    {"name": "Type", "required": False, "recommended": True, "additional": False, "values": ["Pin", "Patch", "Figure", "Card", "Poster", "Other"]},
                    {"name": "Character", "required": False, "recommended": True, "additional": False, "values": []},
                    {"name": "Series", "required": False, "recommended": True, "additional": False, "values": []}
                ]
            },
            "20081": {  # Antiques
                "aspects": [
                    {"name": "Condition", "required": True, "recommended": False, "additional": False, "values": ["Excellent", "Good", "Fair", "Poor"]},
                    {"name": "Age", "required": False, "recommended": True, "additional": False, "values": ["Pre-1900", "1900-1949", "1950-1999", "2000+"]},
                    {"name": "Material", "required": False, "recommended": True, "additional": False, "values": ["Wood", "Metal", "Glass", "Ceramic", "Porcelain", "Other"]},
                    {"name": "Style", "required": False, "recommended": True, "additional": False, "values": ["Victorian", "Art Deco", "Mid-Century", "Traditional", "Other"]},
                    {"name": "Origin", "required": False, "recommended": True, "additional": False, "values": ["American", "European", "Asian", "Other"]},
                    {"name": "Type", "required": False, "recommended": True, "additional": False, "values": ["Furniture", "Jewelry", "Art", "Books", "Other"]}
                ]
            },
            "28109": {  # Disney Pins & Patches
                "aspects": [
                    {"name": "Condition", "required": True, "recommended": False, "additional": False, "values": ["Mint", "Near Mint", "Excellent", "Good", "Fair"]},
                    {"name": "Brand", "required": True, "recommended": False, "additional": False, "values": ["Disney", "Disney Parks", "Disney Store", "Other"]},
                    {"name": "Type", "required": False, "recommended": True, "additional": False, "values": ["Pin", "Patch", "Set", "Limited Edition", "Other"]},
                    {"name": "Character", "required": False, "recommended": True, "additional": False, "values": ["Mickey Mouse", "Minnie Mouse", "Donald Duck", "Goofy", "Pluto", "Other"]},
                    {"name": "Year", "required": False, "recommended": True, "additional": False, "values": ["2024", "2023", "2022", "2021", "2020", "2019", "2018", "2017", "2016", "2015", "2014", "2013", "2012", "2011", "2010", "2009", "2008", "2007", "2006", "2005", "2004", "2003", "2002", "2001", "2000", "1999", "1998", "1997", "1996", "1995", "1994", "1993", "1992", "1991", "1990", "1989", "1988", "1987", "1986", "1985", "1984", "1983", "1982", "1981", "1980", "1979", "1978", "1977", "1976", "1975", "1974", "1973", "1972", "1971", "1970", "1969", "1968", "1967", "1966", "1965", "1964", "1963", "1962", "1961", "1960", "1959", "1958", "1957", "1956", "1955", "1954", "1953", "1952", "1951", "1950", "Pre-1950"]},
                    {"name": "Park", "required": False, "recommended": True, "additional": False, "values": ["Disneyland", "Walt Disney World", "Disneyland Paris", "Tokyo Disney", "Hong Kong Disney", "Shanghai Disney", "Other"]}
                ]
            },
            "183455": {  # Trading Cards
                "aspects": [
                    {"name": "Condition", "required": True, "recommended": False, "additional": False, "values": ["Mint", "Near Mint", "Excellent", "Very Good", "Good", "Fair", "Poor"]},
                    {"name": "Grading", "required": False, "recommended": True, "additional": False, "values": ["PSA", "BGS", "SGC", "CGC", "Ungraded", "Other"]},
                    {"name": "Grade", "required": False, "recommended": True, "additional": False, "values": ["10", "9.5", "9", "8.5", "8", "7.5", "7", "6.5", "6", "5.5", "5", "4.5", "4", "3.5", "3", "2.5", "2", "1.5", "1", "0.5"]},
                    {"name": "Card Type", "required": False, "recommended": True, "additional": False, "values": ["Base Card", "Rookie Card", "Insert", "Parallel", "Autograph", "Relic", "Patch", "Other"]},
                    {"name": "Set", "required": False, "recommended": True, "additional": False, "values": []},
                    {"name": "Player", "required": False, "recommended": True, "additional": False, "values": []},
                    {"name": "Team", "required": False, "recommended": True, "additional": False, "values": []},
                    {"name": "Year", "required": False, "recommended": True, "additional": False, "values": ["2024", "2023", "2022", "2021", "2020", "2019", "2018", "2017", "2016", "2015", "2014", "2013", "2012", "2011", "2010", "2009", "2008", "2007", "2006", "2005", "2004", "2003", "2002", "2001", "2000", "1999", "1998", "1997", "1996", "1995", "1994", "1993", "1992", "1991", "1990", "1989", "1988", "1987", "1986", "1985", "1984", "1983", "1982", "1981", "1980", "1979", "1978", "1977", "1976", "1975", "1974", "1973", "1972", "1971", "1970", "1969", "1968", "1967", "1966", "1965", "1964", "1963", "1962", "1961", "1960", "1959", "1958", "1957", "1956", "1955", "1954", "1953", "1952", "1951", "1950", "Pre-1950"]},
                    {"name": "Sport", "required": False, "recommended": True, "additional": False, "values": ["Baseball", "Football", "Basketball", "Hockey", "Soccer", "Tennis", "Golf", "Other"]}
                ]
            },
            "183454": {  # Collectible Card Game Individual Cards
                "aspects": [
                    {"name": "Condition", "required": True, "recommended": False, "additional": False, "values": ["Mint", "Near Mint", "Excellent", "Very Good", "Good", "Fair", "Poor"]},
                    {"name": "Grading", "required": False, "recommended": True, "additional": False, "values": ["PSA", "BGS", "SGC", "CGC", "Ungraded", "Other"]},
                    {"name": "Grade", "required": False, "recommended": True, "additional": False, "values": ["10", "9.5", "9", "8.5", "8", "7.5", "7", "6.5", "6", "5.5", "5", "4.5", "4", "3.5", "3", "2.5", "2", "1.5", "1", "0.5"]},
                    {"name": "Card Type", "required": False, "recommended": True, "additional": False, "values": ["Base Card", "Rookie Card", "Insert", "Parallel", "Autograph", "Relic", "Patch", "Other"]},
                    {"name": "Set", "required": False, "recommended": True, "additional": False, "values": []},
                    {"name": "Character", "required": False, "recommended": True, "additional": False, "values": []},
                    {"name": "Game", "required": False, "recommended": True, "additional": False, "values": ["Pokemon", "Yu-Gi-Oh!", "Magic: The Gathering", "Dragon Ball", "Naruto", "One Piece", "Other"]},
                    {"name": "Rarity", "required": False, "recommended": True, "additional": False, "values": ["Common", "Uncommon", "Rare", "Super Rare", "Ultra Rare", "Secret Rare", "Other"]},
                    {"name": "Year", "required": False, "recommended": True, "additional": False, "values": ["2024", "2023", "2022", "2021", "2020", "2019", "2018", "2017", "2016", "2015", "2014", "2013", "2012", "2011", "2010", "2009", "2008", "2007", "2006", "2005", "2004", "2003", "2002", "2001", "2000", "1999", "1998", "1997", "1996", "1995", "1994", "1993", "1992", "1991", "1990", "1989", "1988", "1987", "1986", "1985", "1984", "1983", "1982", "1981", "1980", "1979", "1978", "1977", "1976", "1975", "1974", "1973", "1972", "1971", "1970", "1969", "1968", "1967", "1966", "1965", "1964", "1963", "1962", "1961", "1960", "1959", "1958", "1957", "1956", "1955", "1954", "1953", "1952", "1951", "1950", "Pre-1950"]}
                ]
            },
        }
        
        if self.test_mode:
            self.logger = logging.getLogger(__name__)
            self.logger.info("🧪 テストモードが有効です - 実際のeBay APIは呼び出されません")
        
        # 新しいeBay Inventory APIエンドポイント
        if self.ebay_env == 'PRODUCTION':
            self.inventory_api_url = "https://api.ebay.com/sell/inventory/v1/inventory_item"
            self.offer_api_url = "https://api.ebay.com/sell/inventory/v1/offer"
            self.token_url = "https://api.ebay.com/identity/v1/oauth2/token"
        else:
            self.inventory_api_url = "https://api.sandbox.ebay.com/sell/inventory/v1/inventory_item"
            self.offer_api_url = "https://api.sandbox.ebay.com/sell/inventory/v1/offer"
            self.token_url = "https://api.sandbox.ebay.com/identity/v1/oauth2/token"
        
        # アクセストークン
        self.access_token = None
        self.token_expires_at = 0
        
        # ログ設定
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
    
    def _filter_excluded_aspects(self, aspects: list) -> list:
        """除外リストに含まれるAspectsをフィルタリング（現在は無効化）"""
        # 除外リストが空なので、すべてのAspectsをそのまま返す
        if not self.excluded_aspects:
            return aspects
        
        filtered_aspects = []
        excluded_count = 0
        
        for aspect in aspects:
            aspect_name = aspect.get('name', '')
            
            # 除外リストに含まれているかチェック
            is_excluded = False
            for excluded_name in self.excluded_aspects:
                if excluded_name.lower() in aspect_name.lower():
                    is_excluded = True
                    excluded_count += 1
                    break
            
            if not is_excluded:
                filtered_aspects.append(aspect)
        
        if excluded_count > 0:
            self.logger.info(f"🚫 {excluded_count}個のAspectsを除外しました（California Prop 65 Warning等）")
        
        return filtered_aspects
    
    def _get_access_token(self) -> Optional[str]:
        """OAuth2.0アクセストークンを取得・更新"""
        if self.test_mode:
            self.logger.info("🧪 テストモード: アクセストークンの取得をスキップ")
            return "test_access_token"
        
        import time
        current_time = time.time()
        
        # トークンが有効な場合は既存のものを返す
        if self.access_token and current_time < self.token_expires_at:
            return self.access_token
        
        if not all([self.client_id, self.client_secret, self.refresh_token]):
            self.logger.error("eBay API認証情報が設定されていません")
            return None
        
        try:
            # Basic認証用のヘッダー
            import base64
            credentials = f"{self.client_id}:{self.client_secret}"
            encoded_credentials = base64.b64encode(credentials.encode()).decode()
            
            headers = {
                'Authorization': f'Basic {encoded_credentials}',
                'Content-Type': 'application/x-www-form-urlencoded'
            }
            
            data = {
                'grant_type': 'refresh_token',
                'refresh_token': self.refresh_token,
                'scope': 'https://api.ebay.com/oauth/api_scope https://api.ebay.com/oauth/api_scope/sell.inventory'
            }
            
            self.logger.info(f"eBayアクセストークンを取得中... (環境: {self.ebay_env})")
            self.logger.info(f"トークンURL: {self.token_url}")
            self.logger.info(f"Client ID: {self.client_id[:20]}...")
            self.logger.info(f"Refresh Token: {self.refresh_token[:20]}...")
            
            response = requests.post(self.token_url, headers=headers, data=data, timeout=15)
            
            if response.status_code == 200:
                token_data = response.json()
                self.access_token = token_data['access_token']
                self.token_expires_at = current_time + token_data['expires_in'] - 300
                
                self.logger.info("eBayアクセストークンを取得しました")
                self.logger.info(f"アクセストークン: {self.access_token[:20]}...")
                self.logger.info(f"有効期限: {token_data['expires_in']}秒")
                
                # スコープ情報の詳細ログ
                scope_info = token_data.get('scope', 'N/A')
                self.logger.info(f"スコープ: {scope_info}")
                self.logger.info(f"トークンレスポンス全体: {token_data}")
                
                return self.access_token
            else:
                self.logger.error(f"トークン取得失敗: {response.status_code}")
                self.logger.error(f"エラーレスポンス: {response.text}")
                try:
                    error_data = response.json()
                    if 'error' in error_data:
                        self.logger.error(f"エラー詳細: {error_data['error']}")
                    if 'error_description' in error_data:
                        self.logger.error(f"エラー説明: {error_data['error_description']}")
                except:
                    pass
                return None
                
        except Exception as e:
            self.logger.error(f"トークン取得エラー: {str(e)}")
            return None
    
    def get_category_aspects(self, category_id: str) -> Dict[str, Any]:
        """カテゴリIDからAspectsを取得（動的API + 手動マッピングフォールバック）"""
        try:
            # ログ出力を簡素化
            # self.logger.info(f"カテゴリID {category_id} のAspectsを取得中...")
            
            # まずeBay Taxonomy APIから動的に取得を試行
            try:
                print(f"🔍 eBay Taxonomy APIからカテゴリID {category_id} のAspectsを取得を試行中...")
                api_result = self._get_category_aspects_from_api(category_id)
                print(f"📊 API結果: {api_result}")
                if api_result and api_result.get('success'):
                    if api_result.get('aspects'):
                        print(f"✅ eBay Taxonomy APIからカテゴリID {category_id} のAspectsを取得成功")
                        return api_result
                    else:
                        print(f"ℹ️ カテゴリID {category_id} にはAspectsがありません（空の結果）")
                        return api_result  # 空の結果でも成功として返す
                else:
                    print(f"⚠️ eBay Taxonomy APIからAspectsを取得できませんでした")
                    pass
            except Exception as e:
                print(f"⚠️ eBay Taxonomy API呼び出しエラー: {str(e)}")
                # APIエラー時は即座に手動マッピングにフォールバック
                pass
            
            # APIが失敗した場合、手動マッピングをフォールバック
            if category_id in self.category_aspects_mapping:
                aspects_data = self.category_aspects_mapping[category_id]
                all_aspects = aspects_data["aspects"]
                
                # 必須、推奨、追加のAspectsをフィルタリング
                filtered_aspects = []
                for aspect in all_aspects:
                    is_required = aspect.get("required", False)
                    is_recommended = aspect.get("recommended", False)
                    is_additional = aspect.get("additional", False)
                    
                    # 必須、推奨、または追加のAspectsを含める
                    if is_required or is_recommended or is_additional:
                        filtered_aspects.append(aspect)
                
                # 除外リストに基づいてフィルタリング
                final_filtered_aspects = self._filter_excluded_aspects(filtered_aspects)
                
                # ログ出力を簡素化
                # self.logger.info(f"🔄 手動マッピングからカテゴリID {category_id} のAspectsを取得（フォールバック）")
                
                # 詳細な統計情報をログ出力（フィルタリング後のデータを使用）
                required_count = sum(1 for a in final_filtered_aspects if a.get('required', False))
                recommended_count = sum(1 for a in final_filtered_aspects if a.get('recommended', False))
                additional_count = sum(1 for a in final_filtered_aspects if a.get('additional', False))
                
                return {
                    'success': True,
                    'aspects': final_filtered_aspects,
                    'category_id': category_id,
                    'total_aspects': len(all_aspects),
                    'filtered_aspects': len(final_filtered_aspects),
                    'required_aspects': required_count,
                    'recommended_aspects': recommended_count,
                    'additional_aspects': additional_count,
                    'source': 'manual_mapping'
                }
            else:
                # 手動マッピングにもない場合、空の結果を返す（エラーではなく）
                # self.logger.warning(f"⚠️ カテゴリID {category_id} のAspectsが見つかりません（API失敗、手動マッピングなし）")
                # self.logger.info(f"💡 このカテゴリIDは新しいカテゴリの可能性があります。手動でAspectsを設定してください。")
                return {
                    'success': True,  # エラーではなく、空の結果として扱う
                    'aspects': [],
                    'category_id': category_id,
                    'total_aspects': 0,
                    'required_aspects': 0,
                    'recommended_aspects': 0,
                    'additional_aspects': 0,
                    'source': 'none',
                    'message': 'No aspects found for this category ID'
                }
                    
        except Exception as e:
            self.logger.error(f"カテゴリAspects取得エラー: {str(e)}")
            return {'success': False, 'error': f'Aspects取得エラー: {str(e)}'}
    
    def _get_category_aspects_from_api(self, category_id: str) -> Dict[str, Any]:
        """eBay Taxonomy APIからAspectsを取得（フォールバック用）"""
        try:
            # アクセストークンを取得
            print(f"🔑 アクセストークンを取得中...")
            access_token = self._get_access_token()
            if not access_token:
                print(f"❌ アクセストークンの取得に失敗しました")
                return {'success': False, 'error': 'アクセストークンの取得に失敗しました'}
            print(f"✅ アクセストークンを取得しました: {access_token[:20]}...")
            
            # eBay Taxonomy APIを呼び出し（正しいエンドポイント）
            url = f"{self.base_url}/commerce/taxonomy/v1/category_tree/0/get_item_aspects_for_category"
            params = {'category_id': category_id}
            
            headers = {
                'Authorization': f'Bearer {access_token}',
                'Content-Type': 'application/json',
                'X-EBAY-C-MARKETPLACE-ID': 'EBAY-US'
            }
            
            # デバッグ情報を追加
            print(f"=== API呼び出しデバッグ ===")
            print(f"API URL: {url}")
            print(f"Parameters: {params}")
            print(f"Headers: {headers}")
            print(f"Category ID: {category_id}")
            
            response = requests.get(url, headers=headers, params=params)
            
            print(f"Response Status: {response.status_code}")
            print(f"Response Text: {response.text}")
            
            if response.status_code == 200:
                data = response.json()
                aspects = data.get('aspects', [])
                
                # 必須、推奨、追加のAspectsを抽出
                required_aspects = []
                for aspect in aspects:
                    aspect_constraint = aspect.get('aspectConstraint', {})
                    is_required = aspect_constraint.get('aspectRequired', False)
                    is_recommended = aspect_constraint.get('aspectUsage') == 'RECOMMENDED'
                    is_additional = aspect_constraint.get('aspectUsage') == 'OPTIONAL'
                    
                    # 必須、推奨、または追加のAspectsを含める
                    if is_required or is_recommended or is_additional:
                        aspect_data = {
                            'name': aspect.get('localizedAspectName', ''),
                            'required': is_required,
                            'recommended': is_recommended,
                            'additional': is_additional,
                            'values': []
                        }
                        
                        # 選択肢がある場合は追加
                        aspect_values = aspect.get('aspectValues', [])
                        for value in aspect_values:
                            aspect_data['values'].append(value.get('localizedValue', ''))
                        
                        required_aspects.append(aspect_data)
                
                # 除外リストに基づいてフィルタリング
                filtered_aspects = self._filter_excluded_aspects(required_aspects)
                
                self.logger.info(f"Total Aspects: {len(aspects)}")
                self.logger.info(f"Required/Recommended/Additional Aspects: {len(required_aspects)}個")
                self.logger.info(f"フィルタリング後: {len(filtered_aspects)}個")
                
                # 詳細な統計情報をログ出力（フィルタリング後のデータを使用）
                required_count = sum(1 for a in filtered_aspects if a.get('required', False))
                recommended_count = sum(1 for a in filtered_aspects if a.get('recommended', False))
                additional_count = sum(1 for a in filtered_aspects if a.get('additional', False))
                self.logger.info(f"  - 必須Aspects: {required_count}個")
                self.logger.info(f"  - 推奨Aspects: {recommended_count}個")
                self.logger.info(f"  - 追加Aspects: {additional_count}個")
                
                for aspect_data in filtered_aspects:
                    if aspect_data.get('required', False):
                        aspect_type = "必須"
                    elif aspect_data.get('recommended', False):
                        aspect_type = "推奨"
                    elif aspect_data.get('additional', False):
                        aspect_type = "追加"
                    else:
                        aspect_type = "その他"
                    values_count = len(aspect_data.get('values', []))
                    self.logger.info(f"{aspect_type} Aspect: {aspect_data['name']} (値の数: {values_count})")
                
                return {
                    'success': True,
                    'aspects': filtered_aspects,
                    'category_id': category_id,
                    'total_aspects': len(aspects),
                    'filtered_aspects': len(filtered_aspects),
                    'required_aspects': required_count,
                    'recommended_aspects': recommended_count,
                    'additional_aspects': additional_count
                }
            else:
                self.logger.error(f"Taxonomy API エラー: {response.status_code} - {response.text}")
                return {'success': False, 'error': f'Taxonomy API エラー: {response.status_code}'}
                
        except Exception as e:
            self.logger.error(f"API呼び出しエラー: {str(e)}")
            return {'success': False, 'error': f'API呼び出しエラー: {str(e)}'}

    def _normalize_condition(self, condition: str, category_id: str = None) -> str:
        """条件をeBay標準形式に正規化（カテゴリ対応）"""
        # カテゴリ別の利用可能なコンディション
        category_conditions = {
            # 一般的なカテゴリ（衣類、アクセサリーなど）
            '11450': ['NEW', 'USED_EXCELLENT', 'USED_VERY_GOOD', 'USED_GOOD', 'USED_ACCEPTABLE'],
            # コンピューター・タブレット
            '293': ['NEW', 'USED_EXCELLENT', 'USED_VERY_GOOD', 'USED_GOOD', 'USED_ACCEPTABLE', 'REFURBISHED'],
            # スポーツ用品
            '888': ['NEW', 'USED_EXCELLENT', 'USED_VERY_GOOD', 'USED_GOOD', 'USED_ACCEPTABLE'],
            # コレクターズアイテム
            '143': ['NEW', 'USED_EXCELLENT', 'USED_VERY_GOOD', 'USED_GOOD', 'USED_ACCEPTABLE'],
            # トレカカテゴリ（183454, 183455）
            '183454': ['NEW', 'USED_EXCELLENT', 'USED_VERY_GOOD', 'USED_GOOD', 'USED_ACCEPTABLE'],
            '183455': ['NEW', 'USED_EXCELLENT', 'USED_VERY_GOOD', 'USED_GOOD', 'USED_ACCEPTABLE']
        }
        
        # コンディションのマッピング
        condition_mapping = {
            'NEW': 'NEW',                    # Brand New (新品)
            'LIKE_NEW': 'USED_EXCELLENT',    # Like New (ほぼ新品) - より安全なマッピング
            'VERY_GOOD': 'USED_VERY_GOOD',   # Very Good (非常に良い)
            'GOOD': 'USED_GOOD',             # Good (良い)
            'ACCEPTABLE': 'USED_ACCEPTABLE', # Acceptable (可)
            # 旧形式との互換性
            'BRAND_NEW': 'NEW',
            'USED': 'USED_GOOD',
            'REFURBISHED': 'REFURBISHED',
            'FOR_PARTS': 'FOR_PARTS_OR_NOT_WORKING'
        }
        
        # コンディションを正規化
        normalized_condition = condition_mapping.get(condition.upper(), 'USED_GOOD')
        
        # カテゴリが指定されている場合、そのカテゴリで利用可能なコンディションかチェック
        if category_id and category_id in category_conditions:
            available_conditions = category_conditions[category_id]
            if normalized_condition not in available_conditions:
                # 利用可能でない場合は、そのカテゴリで最も一般的なコンディションを使用
                if 'USED_GOOD' in available_conditions:
                    normalized_condition = 'USED_GOOD'
                elif 'NEW' in available_conditions:
                    normalized_condition = 'NEW'
                else:
                    normalized_condition = available_conditions[0]  # 最初の利用可能なコンディション
        
        return normalized_condition

    def _create_inventory_item(self, item_data: Dict[str, Any], access_token: str) -> Dict[str, Any]:
        """4.1 Inventory Item（SKUの"素体"を作る）"""
        try:
            sku = item_data.get('sku', f"SKU_{int(time.time())}")
            
            # 画像URLを取得（最大12枚）
            image_urls = item_data.get('image_urls', [])
            # プレースホルダー画像は使用しない（eBay Gallery pictureエラーの原因）
            # 画像が空の場合は空のリストのままにする
            if not image_urls:
                print("⚠️ 画像URLが空です - 画像なしで出品します")
                image_urls = []
            # 最大12枚に制限
            image_urls = image_urls[:12]
            
            # タイトルを80文字にトリム（英題 or 和題）
            title = item_data.get('title', '')[:80]
            
            # 説明をプレーンテキストとして取得（Inventoryはプレーン説明）
            description = item_data.get('description', '')
            
            # 条件を正規化（カテゴリIDを考慮）
            category_id = item_data.get('category_id', '11450')
            condition = self._normalize_condition(item_data.get('condition', 'USED'), category_id)
            
            # トレカカテゴリの場合はcard_conditionを優先的に使用
            if category_id in ['183454', '183455']:
                card_condition = item_data.get('card_condition', 'Near mint or better')
                condition_type = item_data.get('condition', 'Ungraded')
                self.logger.info(f"4.1 トレカカテゴリ: card_condition = {card_condition}, condition_type = {condition_type}")
                
                # トレカカテゴリでは特別な列挙値を使用
                # 2023年10月以降の新しい仕様
                if condition_type == 'Graded':
                    condition = "LIKE_NEW"  # グレーディング済み
                else:  # Ungraded
                    condition = "USED_VERY_GOOD"  # グレーディングなし
                
                # conditionDescriptorsを追加
                # eBay APIでは、nameとvalueに数値IDを使用
                # Ungradedの場合: name=40001, value=カード状態に応じたID
                # カード状態のマッピング
                card_condition_mapping = {
                    'Near mint or better': '400010',  # Near Mint or Better
                    'Lightly played (Excellent)': '400020',  # Lightly Played
                    'Moderately played (Very good)': '400030',  # Moderately Played
                    'Heavily played (Poor)': '400040'  # Heavily Played
                }
                card_condition_value = card_condition_mapping.get(card_condition, '400010')
                
                condition_descriptors = [
                    {
                        "name": "40001",  # Ungraded用の数値ID
                        "values": [card_condition_value]  # カード状態の数値ID
                    }
                ]
                
                self.logger.info(f"4.1 トレカカテゴリ: 変換後のcondition = {condition}")
                self.logger.info(f"4.1 トレカカテゴリ: conditionDescriptors = {condition_descriptors}")
            
            # aspectsデータを取得（カテゴリ依存の必須アスペクト）
            aspects = item_data.get('aspects', {})
            
            # Brandの自動補完（GAS仕様に合わせる）
            brand_value = aspects.get('Brand', aspects.get('brand', ''))
            if not brand_value or brand_value.strip() == '':
                brand_value = "Unbranded"
            
            # aspectsを正しい形式に変換（値は配列形式で指定）
            formatted_aspects = {}
            for key, value in aspects.items():
                if value and str(value).strip():
                    # 値を配列で囲む（eBay APIの要求形式）
                    formatted_aspects[key] = [str(value).strip()]
            
            # Brandを確実に追加（GAS仕様）
            if brand_value and brand_value.strip() != '':
                formatted_aspects['Brand'] = [brand_value]
            
            # トレカカテゴリの場合はGameフィールドを追加
            if category_id in ['183454', '183455']:
                game_value = aspects.get('Game', aspects.get('game', 'One Piece CCG'))
                if game_value and str(game_value).strip():
                    formatted_aspects['Game'] = [str(game_value).strip()]
                else:
                    formatted_aspects['Game'] = ['One Piece CCG']  # デフォルト値
                
                # トレカカテゴリで必要な追加フィールドを設定（California Prop 65 Warningのみ固定）
                formatted_aspects['California Prop 65 Warning'] = ['No problem']
            
            # 4.1 Inventory Itemのペイロードを作成
            inventory_payload = {
                "product": {
                    "title": title,
                    "description": description,  # プレーンテキスト
                    "brand": brand_value,  # GAS仕様: brand || "Unbranded"
                    "mpn": "Does Not Apply",  # GAS仕様に合わせる
                    "aspects": formatted_aspects,  # { [Aspect名]: [値, ...] } - 値を配列で囲む（ブランドも含む）
                    "imageUrls": image_urls  # 最大12
                },
                "availability": {
                    "shipToLocationAvailability": {
                        "quantity": item_data.get('quantity', 1)
                    }
                }
            }
            
            # トレカカテゴリの場合は特別処理
            if category_id in ['183454', '183455']:
                # トレカカテゴリではconditionとconditionDescriptorsの両方を使用
                inventory_payload["condition"] = condition
                if 'condition_descriptors' in locals():
                    inventory_payload["conditionDescriptors"] = condition_descriptors
                    self.logger.info(f"4.1 トレカカテゴリ: conditionとconditionDescriptorsの両方を使用")
            else:
                # 通常のカテゴリではconditionフィールドのみ
                inventory_payload["condition"] = condition
            
            # store categoryを追加（もし指定されている場合）
            store_category_id = item_data.get('store_category_id')
            if store_category_id:
                inventory_payload["product"]["categoryId"] = store_category_id
            
            self.logger.info(f"4.1 Inventory Itemペイロード: {inventory_payload}")
            
            headers = {
                'Authorization': f'Bearer {access_token}',
                'Content-Type': 'application/json',
                'Content-Language': 'en-US',
                'X-EBAY-C-MARKETPLACE-ID': 'EBAY-US'
            }
            
            url = f"{self.inventory_api_url}/{sku}"
            response = requests.put(url, headers=headers, json=inventory_payload)
            
            if response.status_code in [200, 201, 204]:
                self.logger.info(f"4.1 Inventory Item作成成功: {sku}")
                return {'success': True, 'sku': sku}
            else:
                self.logger.error(f"4.1 Inventory Item作成失敗: {response.status_code} - {response.text}")
                return {'success': False, 'error': f'Inventory Item作成失敗: {response.status_code}'}
                
        except Exception as e:
            self.logger.error(f"4.1 Inventory Item作成エラー: {str(e)}")
            return {'success': False, 'error': f'Inventory Item作成エラー: {str(e)}'}

    def _cleanup_existing_offers(self, sku: str, access_token: str) -> Dict[str, Any]:
        """4.2 既存Offerの掃除（SKU衝突を避ける）"""
        try:
            headers = {
                'Authorization': f'Bearer {access_token}',
                'Content-Type': 'application/json',
                'Content-Language': 'en-US',
                'X-EBAY-C-MARKETPLACE-ID': 'EBAY-US'
            }
            
            # 4.2.1 既存のOfferを取得
            url = f"{self.offer_api_url}?sku={sku}&marketplaceId=EBAY_US"
            response = requests.get(url, headers=headers)
            
            if response.status_code == 200:
                offers_data = response.json()
                offers = offers_data.get('offers', [])
                
                for offer in offers:
                    offer_id = offer.get('offerId')
                    if offer_id:
                        # 4.2.2 Offerを撤回
                        withdraw_url = f"{self.offer_api_url}/{offer_id}/withdraw"
                        withdraw_response = requests.post(withdraw_url, headers=headers)
                        
                        if withdraw_response.status_code in [200, 201, 204]:
                            # 4.2.3 Offerを削除
                            delete_url = f"{self.offer_api_url}/{offer_id}"
                            delete_response = requests.delete(delete_url, headers=headers)
                            
                            if delete_response.status_code in [200, 204]:
                                self.logger.info(f"4.2 既存Offer削除成功: {offer_id}")
                            else:
                                self.logger.warning(f"4.2 既存Offer削除失敗: {offer_id}")
                        else:
                            self.logger.warning(f"4.2 既存Offer撤回失敗: {offer_id}")
                
                return {'success': True, 'message': f'{len(offers)}個の既存Offerを処理しました'}
            else:
                return {'success': True, 'message': '既存Offerなし'}
                
        except Exception as e:
            self.logger.error(f"4.2 既存Offer掃除エラー: {str(e)}")
            return {'success': False, 'error': f'既存Offer掃除エラー: {str(e)}'}

    def _create_offer(self, item_data: Dict[str, Any], sku: str, access_token: str) -> Dict[str, Any]:
        """4.3 Offer作成（価格・カテゴリ・ポリシー・説明HTML）"""
        try:
            # ポリシーIDを取得
            raw_fulfillment_policy = item_data.get('fulfillment_policy', '0.1Kg_No_Stock')
            if isinstance(raw_fulfillment_policy, str) and raw_fulfillment_policy.isdigit():
                fulfillment_policy_id = raw_fulfillment_policy
            else:
                fulfillment_policy_id = self.fulfillment_policy_mapping.get(
                    raw_fulfillment_policy,
                    '380459365022'
                )
            payment_policy_id = self.payment_policy_mapping.get(
                item_data.get('payment_policy', 'buyitnow'), 
                '380107556022'
            )
            
            # HTML説明を取得（OfferはHTML説明）
            # 複数のフィールドからHTML説明を取得を試行
            html_description = (
                item_data.get('html_description') or 
                item_data.get('description_html') or 
                item_data.get('listing_description') or 
                item_data.get('description', '')
            )
            
            # HTML説明が空の場合は、プレーンテキストをHTMLに変換
            if not html_description or html_description == item_data.get('description', ''):
                # プレーンテキストをHTMLに変換（基本的な改行処理）
                plain_text = item_data.get('description', '')
                html_description = plain_text.replace('\n', '<br>').replace('\r', '')
            
            # 4.3 Offerのペイロードを作成（GASコードと同じ形式）
            offer_payload = {
                "sku": sku,
                "marketplaceId": "EBAY_US",
                "format": "FIXED_PRICE",
                "availableQuantity": item_data.get('quantity', 1),
                "pricingSummary": {
                    "price": {
                        "value": str(item_data.get('price', 0)),
                        "currency": "USD"
                    }
                },
                "categoryId": item_data.get('category_id', '11450'),
                "listingPolicies": {
                    "fulfillmentPolicyId": fulfillment_policy_id,
                    "paymentPolicyId": payment_policy_id,
                    "returnPolicyId": self.return_policy_id
                },
                "merchantLocationKey": self.merchant_location_key,
                "listingDescription": html_description  # HTML説明
            }
            
            # トレカカテゴリ（183454, 183455）の場合
            category_id = item_data.get('category_id', '')
            if category_id in ['183454', '183455']:
                # OfferではconditionDescriptorsは含めない（Inventory Itemで設定済み）
                self.logger.info(f"4.3 トレカカテゴリ: conditionDescriptorsはInventory Itemで設定済み")
            
            # GAS仕様: Offer作成時はAspects情報を送信しない
            # Aspects情報は4.1 Inventory Itemで送信済み
            self.logger.info("4.3 Offer作成: Aspects情報は送信しない（GAS仕様）")
            
            # store categoryを追加（もし指定されている場合）
            store_category_id = item_data.get('store_category_id')
            if store_category_id:
                offer_payload["storeCategoryId"] = store_category_id
            
            self.logger.info(f"4.3 Offerペイロード: {offer_payload}")
            
            headers = {
                'Authorization': f'Bearer {access_token}',
                'Content-Type': 'application/json',
                'Content-Language': 'en-US',
                'X-EBAY-C-MARKETPLACE-ID': 'EBAY-US'
            }
            
            url = f"{self.offer_api_url}"
            response = requests.post(url, headers=headers, json=offer_payload)
            
            if response.status_code in [200, 201]:
                response_data = response.json()
                offer_id = response_data.get('offerId', f"OFFER_{int(time.time())}")
                self.logger.info(f"4.3 Offer作成成功: {offer_id}")
                return {'success': True, 'offer_id': offer_id}
            else:
                self.logger.error(f"4.3 Offer作成失敗: {response.status_code} - {response.text}")
                return {'success': False, 'error': f'Offer作成失敗: {response.status_code}'}
                
        except Exception as e:
            self.logger.error(f"4.3 Offer作成エラー: {str(e)}")
            return {'success': False, 'error': f'Offer作成エラー: {str(e)}'}

    def _publish_offer(self, offer_id: str, access_token: str, item_data: Dict[str, Any] = None) -> Dict[str, Any]:
        """4.4 Publish（公開）"""
        try:
            headers = {
                'Authorization': f'Bearer {access_token}',
                'Content-Type': 'application/json',
                'Content-Language': 'en-US',
                'X-EBAY-C-MARKETPLACE-ID': 'EBAY-US'
            }
            
            # トレカカテゴリの場合はCountryフィールドをJapan固定で含むペイロードを作成
            category_id = item_data.get('category_id', '') if item_data else ''
            
            # 4.4 Offerを公開
            url = f"{self.offer_api_url}/{offer_id}/publish"
            
            # トレカカテゴリの場合はペイロードなしで送信（Inventory Itemで設定済み）
            if category_id in ['183454', '183455']:
                self.logger.info(f"4.4 トレカカテゴリ: ペイロードなしで公開（Inventory Itemで設定済み）")
                response = requests.post(url, headers=headers)
            else:
                # 通常のカテゴリは空のペイロードで送信
                response = requests.post(url, headers=headers, json={})
            
            if response.status_code in [200, 201]:
                response_data = response.json()
                listing_id = response_data.get('listingId', f"ITEM_{int(time.time())}")
                self.logger.info(f"4.4 Offer公開成功: listingId {listing_id}")
                return {'success': True, 'listing_id': listing_id}
            else:
                self.logger.error(f"4.4 Offer公開失敗: {response.status_code} - {response.text}")
                return {'success': False, 'error': f'Offer公開失敗: {response.status_code}'}
                
        except Exception as e:
            self.logger.error(f"4.4 Offer公開エラー: {str(e)}")
            return {'success': False, 'error': f'Offer公開エラー: {str(e)}'}

    def publish_item(self, item_data: Dict[str, Any]) -> Dict[str, Any]:
        """eBayに商品を出品する（4ステップAPI実行フロー）"""
        try:
            self.logger.info(f"商品出品開始: {item_data.get('title', 'Unknown')}")
            
            # 基本的なバリデーション
            required_fields = ['title', 'description', 'price', 'category_id']
            for field in required_fields:
                if not item_data.get(field):
                    return {'success': False, 'error': f'必須フィールドが不足しています: {field}'}
            
            # テストモードの場合はモックレスポンスを返す
            if self.test_mode:
                self.logger.info("テストモード: モックレスポンスを返します")
                return {
                    'success': True,
                    'ebay_item_id': f"TEST_{int(time.time())}",
                    'message': 'テストモード: 出品成功（モック）'
                }
            
            # アクセストークンを取得
            access_token = self._get_access_token()
            if not access_token:
                return {'success': False, 'error': 'eBay API認証に失敗しました'}
            
            # 4ステップのeBay API実行フロー
            sku = item_data.get('sku', f"SKU_{int(time.time())}")
            
            # 4.1 Inventory Item（SKUの"素体"を作る）
            self.logger.info("4.1 Inventory Item作成中...")
            inventory_result = self._create_inventory_item(item_data, access_token)
            if not inventory_result.get('success'):
                return inventory_result
            
            sku = inventory_result.get('sku')
            self.logger.info(f"4.1 Inventory Item作成成功: SKU {sku}")
            
            # 4.2 既存Offerの掃除（SKU衝突を避ける）
            self.logger.info("4.2 既存Offer掃除中...")
            cleanup_result = self._cleanup_existing_offers(sku, access_token)
            if not cleanup_result.get('success'):
                self.logger.warning(f"4.2 既存Offer掃除で警告: {cleanup_result.get('error')}")
            
            # 4.3 Offer作成（価格・カテゴリ・ポリシー・説明HTML）
            self.logger.info("4.3 Offer作成中...")
            offer_result = self._create_offer(item_data, sku, access_token)
            if not offer_result.get('success'):
                return offer_result
            
            offer_id = offer_result.get('offer_id')
            self.logger.info(f"4.3 Offer作成成功: Offer ID {offer_id}")
            
            # 4.4 Publish（公開）
            self.logger.info("4.4 Offer公開中...")
            publish_result = self._publish_offer(offer_id, access_token, item_data)
            if not publish_result.get('success'):
                return publish_result
            
            listing_id = publish_result.get('listing_id')
            self.logger.info(f"4.4 出品成功: listingId {listing_id}")
            
            return {
                'success': True,
                'ebay_item_id': listing_id,
                'sku': sku,
                'offer_id': offer_id,
                'message': '4ステップAPI実行フローで出品が正常に完了しました'
            }
            
        except Exception as e:
            self.logger.error(f"商品出品エラー: {str(e)}")
            return {'success': False, 'error': f'出品エラー: {str(e)}'}
    
    def get_my_items(self) -> list:
        """自分の出品商品を取得"""
        try:
            # アクセストークンを取得
            access_token = self._get_access_token()
            if not access_token:
                self.logger.error("アクセストークンの取得に失敗しました")
                return []
            
            self.logger.info("アクセストークンを取得しました")
            
            # eBay APIで自分の出品商品を取得
            headers = {
                'Authorization': f'Bearer {access_token}',
                'Content-Type': 'application/json',
                'X-EBAY-C-MARKETPLACE-ID': 'EBAY_US'
            }
            
            # 自分の出品商品を取得（最大200件）
            url = f"{self.base_url}/sell/inventory/v1/inventory_item"
            params = {
                'limit': 200,
                'offset': 0
            }
            
            self.logger.info(f"eBay APIを呼び出し中: {url}")
            self.logger.info(f"パラメータ: {params}")
            self.logger.info(f"ヘッダー: {headers}")
            
            response = requests.get(url, headers=headers, params=params, timeout=30)
            
            self.logger.info(f"APIレスポンス: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                items = data.get('inventoryItems', [])
                self.logger.info(f"取得した商品数: {len(items)}")
                
                # 各商品の詳細情報を取得
                detailed_items = []
                for item in items:
                    try:
                        sku = item.get('sku', '')
                        if not sku:
                            continue
                            
                        # 商品の詳細情報を取得
                        item_url = f"{self.base_url}/sell/inventory/v1/inventory_item/{sku}"
                        item_response = requests.get(item_url, headers=headers)
                        
                        if item_response.status_code == 200:
                            item_data = item_response.json()
                            
                            # 価格情報を取得
                            current_price = None
                            if 'product' in item_data and 'aspects' in item_data['product']:
                                aspects = item_data['product']['aspects']
                                if 'Price' in aspects:
                                    try:
                                        current_price = float(aspects['Price'])
                                    except (ValueError, TypeError):
                                        current_price = None
                            
                            detailed_items.append({
                                'item_id': sku,
                                'sku': sku,
                                'title': item_data.get('product', {}).get('title', ''),
                                'current_price': current_price,
                                'quantity': item_data.get('availability', {}).get('shipToLocationAvailability', {}).get('quantity', 0),
                                'status': item_data.get('availability', {}).get('shipToLocationAvailability', {}).get('quantity', 0) > 0 and 'Active' or 'Inactive'
                            })
                            
                    except Exception as e:
                        self.logger.error(f"商品詳細取得エラー: {str(e)}")
                        continue
                
                self.logger.info(f"{len(detailed_items)}件の出品商品を取得しました")
                return detailed_items
                
            else:
                self.logger.error(f"出品商品取得エラー: {response.status_code} - {response.text}")
                return []
                
        except Exception as e:
            self.logger.error(f"出品商品取得エラー: {str(e)}")
            return []

# 使用例
if __name__ == "__main__":
    publisher = EbayPublisher()
    
    # テスト用の商品データ（商品一覧カードの情報と同じ形式）
    test_item = {
        'title': 'テスト商品',
        'description': 'テスト用の商品説明',
        'price': 10.0,
        'quantity': 1,
        'category_id': '11450',  # テスト用カテゴリID
        'sku': 'test_sku_001'
    }
    
    # 出品テスト（実際には認証情報が必要）
    result = publisher.get_category_aspects('293')
    print(f"Aspects取得結果: {result}")
