#!/usr/bin/env python3
"""
eBay出品機能 - 新しいInventory API対応
"""

import requests
import json
import os
import re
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
        self.refresh_token = os.getenv('EBAY_REFRESH_TOKEN')
        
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
            }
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
