#!/usr/bin/env python3
"""
eBay API設定とAspects取得機能
"""

import requests
import json
import os
from typing import Dict, List, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed
import time
from dotenv import load_dotenv

# .envファイルを読み込み
load_dotenv()

class EbayAspectsManager:
    def __init__(self):
        # eBay API のベースURL
        self.finding_api_url = "https://svcs.ebay.com/services/search/FindingService/v1"
        self.trading_api_url = "https://api.ebay.com/ws/api.dll"
        self.catalog_api_url = "https://api.ebay.com/commerce/catalog/v1_beta"
        
        # アプリID（環境変数から取得）
        self.app_id = os.getenv('EBAY_CLIENT_ID')
        
        # カテゴリー別のAspectsキャッシュ
        self.aspects_cache = {}
        
        # カテゴリーIDのリスト
        self.all_category_ids = []
        
        # カテゴリー情報のファイルパス
        self.categories_file = "categories.json"
        self.aspects_cache_file = "aspects_cache.json"
        
        # 環境設定
        self.ebay_env = os.getenv('EBAY_ENV', 'SANDBOX')
        self.client_id = os.getenv('EBAY_CLIENT_ID')
        self.client_secret = os.getenv('EBAY_CLIENT_SECRET')
        self.refresh_token = os.getenv('EBAY_REFRESH_TOKEN')
        
        # アクセストークン
        self.access_token = None
        self.token_expires_at = 0
        
        # キャッシュを読み込み
        self.load_aspects_cache()
    
    def set_app_id(self, app_id: str):
        """eBayアプリIDを設定"""
        self.app_id = app_id
    
    def _get_access_token(self) -> Optional[str]:
        """OAuth2.0アクセストークンを取得・更新"""
        current_time = time.time()
        
        # トークンが有効な場合は既存のものを返す
        if self.access_token and current_time < self.token_expires_at:
            return self.access_token
        
        if not all([self.client_id, self.client_secret, self.refresh_token]):
            print("⚠️ eBay API認証情報が設定されていません")
            print("環境変数 EBAY_CLIENT_ID, EBAY_CLIENT_SECRET, EBAY_REFRESH_TOKEN を設定してください")
            return None
        
        try:
            # 環境に応じたトークンエンドポイント
            if self.ebay_env == 'PRODUCTION':
                token_url = "https://api.ebay.com/identity/v1/oauth2/token"
            else:
                token_url = "https://api.sandbox.ebay.com/identity/v1/oauth2/token"
            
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
                'scope': 'https://api.ebay.com/oauth/api_scope'
            }
            
            print(f"🔑 eBayアクセストークンを取得中... (環境: {self.ebay_env})")
            
            response = requests.post(token_url, headers=headers, data=data, timeout=15)
            
            if response.status_code == 200:
                token_data = response.json()
                self.access_token = token_data['access_token']
                self.token_expires_at = current_time + token_data['expires_in'] - 300  # 5分前に期限切れとする
                
                print("✅ eBayアクセストークンを取得しました")
                return self.access_token
            else:
                print(f"❌ アクセストークン取得エラー: {response.status_code}")
                print(f"エラー詳細: {response.text[:200]}")
                return None
                
        except Exception as e:
            print(f"❌ アクセストークン取得エラー: {e}")
            return None
    
    def load_all_category_ids(self) -> List[str]:
        """categories.jsonからすべてのカテゴリIDを読み込み"""
        if not os.path.exists(self.categories_file):
            print(f"⚠️ カテゴリファイル {self.categories_file} が見つかりません")
            return []
        
        try:
            with open(self.categories_file, 'r', encoding='utf-8') as f:
                categories_data = json.load(f)
            
            category_ids = [str(cat['id']) for cat in categories_data if 'id' in cat]
            print(f"✅ {len(category_ids)}個のカテゴリIDを読み込みました")
            self.all_category_ids = category_ids
            return category_ids
            
        except Exception as e:
            print(f"❌ カテゴリファイル読み込みエラー: {e}")
            return []
    
    def get_all_category_aspects_batch(self, batch_size: int = 100, max_categories: int = None) -> Dict[str, Dict]:
        """バッチ処理で複数のカテゴリからASPECTを取得"""
        if not self.all_category_ids:
            self.load_all_category_ids()
        
        if not self.all_category_ids:
            print("❌ カテゴリIDが読み込めませんでした")
            return {}
        
        # 最大カテゴリ数を制限
        target_categories = self.all_category_ids[:max_categories] if max_categories else self.all_category_ids
        total_categories = len(target_categories)
        
        print(f"🚀 {total_categories}個のカテゴリからASPECTを取得開始...")
        
        all_aspects = {}
        processed = 0
        start_time = time.time()
        
        # バッチ処理
        for i in range(0, total_categories, batch_size):
            batch = target_categories[i:i + batch_size]
            print(f"📦 バッチ {i//batch_size + 1}/{(total_categories + batch_size - 1)//batch_size}: {len(batch)}個のカテゴリを処理中...")
            
            # 並列処理でASPECTを取得
            with ThreadPoolExecutor(max_workers=10) as executor:
                future_to_category = {
                    executor.submit(self.get_category_aspects, cat_id): cat_id 
                    for cat_id in batch
                }
                
                for future in as_completed(future_to_category):
                    category_id = future_to_category[future]
                    try:
                        aspects = future.result()
                        if aspects:
                            all_aspects[category_id] = aspects
                        processed += 1
                        
                        # 進捗表示
                        if processed % 50 == 0:
                            elapsed = time.time() - start_time
                            rate = processed / elapsed if elapsed > 0 else 0
                            eta = (total_categories - processed) / rate if rate > 0 else 0
                            print(f"📊 進捗: {processed}/{total_categories} ({processed/total_categories*100:.1f}%) - 速度: {rate:.1f} カテゴリ/秒 - 残り時間: {eta/60:.1f}分")
                            
                    except Exception as e:
                        print(f"❌ カテゴリ {category_id} のASPECT取得エラー: {e}")
                        processed += 1
            
            # バッチごとにキャッシュを保存
            self.save_aspects_cache(all_aspects)
            
            # API制限を避けるための待機
            time.sleep(1)
        
        elapsed = time.time() - start_time
        print(f"✅ 完了！ {len(all_aspects)}個のカテゴリからASPECTを取得しました（所要時間: {elapsed/60:.1f}分）")
        
        return all_aspects
    
    def save_aspects_cache(self, aspects_data: Dict[str, Dict]):
        """ASPECTデータをファイルに保存"""
        try:
            with open(self.aspects_cache_file, 'w', encoding='utf-8') as f:
                json.dump(aspects_data, f, ensure_ascii=False, indent=2)
            print(f"💾 ASPECTキャッシュを {self.aspects_cache_file} に保存しました")
        except Exception as e:
            print(f"❌ ASPECTキャッシュ保存エラー: {e}")
    
    def load_aspects_cache(self) -> Dict[str, Dict]:
        """保存されたASPECTキャッシュを読み込み（無効化）"""
        # 新しい動的取得システムを使用するため、キャッシュ読み込みを無効化
        print(f"🚫 ASPECTキャッシュ読み込みを無効化しました（新しい動的取得システムを使用）")
        return {}
    
    def _load_cached_aspects_for_category(self, category_id: str) -> Optional[Dict]:
        """既存のキャッシュファイルから特定のカテゴリのデータを読み込み（無効化）"""
        # 新しい動的取得システムを使用するため、キャッシュ読み込みを無効化
        return None
    
    def get_category_aspects(self, category_id: str) -> Optional[Dict]:
        """カテゴリーIDからAspectsを取得（新しい動的取得システムにリダイレクト）"""
        print(f"🔄 新しい動的取得システムにリダイレクト: カテゴリ {category_id}")
        
        # 新しいebay_publisher.pyのEbayPublisherクラスを使用
        try:
            from ebay_publisher import EbayPublisher
            publisher = EbayPublisher()
            result = publisher.get_category_aspects(category_id)
            
            if result.get('success'):
                print(f"✅ 新しいシステムからAspects取得成功: {category_id}")
                return {
                    'category_id': category_id,
                    'category_name': result.get('category_name', f'カテゴリー {category_id}'),
                    'aspects': result.get('aspects', []),
                    'source': result.get('source', 'dynamic_api')
                }
            else:
                print(f"❌ 新しいシステムからAspects取得失敗: {category_id}")
                return None
                
        except Exception as e:
            print(f"❌ 新しいシステムへのリダイレクトエラー: {str(e)}")
            return None
    
    def _call_trading_api(self, category_id: str, access_token: str) -> Optional[Dict]:
        """eBay Trading APIを呼び出してItem Specificsを取得"""
        try:
            # GetCategorySpecifics APIを使用
            # 正しい認証ヘッダーを使用
            headers = {
                'X-EBAY-API-CALL-NAME': 'GetCategorySpecifics',
                'X-EBAY-API-COMPATIBILITY-LEVEL': '967',
                'X-EBAY-API-SITEID': '0',
                'Content-Type': 'text/xml; charset=utf-8'
            }
            
            # パラメータからAccess Tokenを取得
            if not access_token:
                print("⚠️ アクセストークンが設定されていません")
                return None
            
            # XMLリクエストを作成（正しい形式）
            xml_request = f"""<?xml version="1.0" encoding="utf-8"?>
<GetCategorySpecificsRequest xmlns="urn:ebay:apis:eBLBaseComponents">
    <RequesterCredentials>
        <eBayAuthToken>{access_token}</eBayAuthToken>
    </RequesterCredentials>
    <CategoryID>{category_id}</CategoryID>
    <IncludeSelector>ValidationRules</IncludeSelector>
</GetCategorySpecificsRequest>"""
            
            print(f"🔍 eBay Trading API呼び出し中... カテゴリ: {category_id}")
            
            response = requests.post(
                self.trading_api_url,
                headers=headers,
                data=xml_request,
                timeout=15
            )
            
            print(f"📡 Trading API レスポンス: {response.status_code}")
            
            if response.status_code == 200:
                # XMLレスポンスを解析
                return self._extract_item_specifics_from_xml(response.text, category_id)
            elif response.status_code == 503:
                print(f"❌ eBay Trading API サービス利用不可 (503)")
                print("Trading APIが一時的に利用できません")
                return None
            else:
                print(f"❌ eBay Trading API エラー: {response.status_code}")
                print(f"📄 エラーレスポンス: {response.text[:500]}")
                return None
                
        except Exception as e:
            print(f"❌ Trading API呼び出しエラー: {e}")
            print(f"🔄 Finding APIにフォールバックします...")
            return None
    
    def _call_finding_api(self, category_id: str, access_token: str) -> Optional[Dict]:
        """eBay Finding APIを呼び出し"""
        try:
            print(f"🔍 eBay Finding API呼び出し中... カテゴリ: {category_id}")
            
            # より詳細なAspects情報を取得するためのパラメータ
            if not self.app_id:
                print("❌ eBayアプリIDが設定されていません")
                return None
            
            # レート制限を避けるための待機
            time.sleep(1)
                
            params = {
                'OPERATION-NAME': 'findItemsAdvanced',
                'SERVICE-VERSION': '1.0.0',
                'SECURITY-APPNAME': self.app_id,
                'RESPONSE-DATA-FORMAT': 'JSON',
                'categoryId': category_id,
                'paginationInput.entriesPerPage': '5',  # レート制限を避けるため数を減らす
                'outputSelector': 'ItemSpecifics',  # Item Specificsを明示的に要求
                'sortOrder': 'EndTimeSoonest'  # 最新のアイテムを取得
            }
            
            print(f"📡 Finding API URL: {self.finding_api_url}")
            print(f"📋 パラメータ: {params}")
            
            response = requests.get(self.finding_api_url, params=params, timeout=15)
            
            print(f"📡 Finding API レスポンス: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Finding API成功 - データ取得完了")
                print(f"📊 レスポンスサイズ: {len(str(data))} 文字")
                
                # レスポンスからAspects情報を抽出
                aspects_data = self._extract_aspects_from_response(data)
                if aspects_data:
                    return aspects_data
                else:
                    print(f"⚠️ Finding APIからAspects情報を抽出できませんでした")
                    return None
            elif response.status_code == 500:
                # エラーレスポンスを解析
                try:
                    error_data = response.json()
                    if 'errorMessage' in error_data:
                        for error_msg in error_data['errorMessage']:
                            if 'error' in error_msg:
                                for error in error_msg['error']:
                                    if error.get('errorId') == ['10001']:  # レート制限エラー
                                        print(f"⚠️ Finding API レート制限に達しました")
                                        print("しばらく待ってから再試行してください")
                                        return None
                except:
                    pass
                
                print(f"❌ eBay Finding API エラー: {response.status_code}")
                print(f"📄 エラーレスポンス: {response.text[:500]}")
                return None
            else:
                print(f"❌ eBay Finding API エラー: {response.status_code}")
                print(f"📄 エラーレスポンス: {response.text[:500]}")
                return None
                
        except Exception as e:
            print(f"❌ Finding API呼び出しエラー: {e}")
            return None
    
    def _extract_item_specifics_from_xml(self, xml_response: str, category_id: str) -> Optional[Dict]:
        """XMLレスポンスからItem Specifics情報を抽出"""
        try:
            import xml.etree.ElementTree as ET
            
            # XMLを解析
            root = ET.fromstring(xml_response)
            
            # 名前空間を定義
            namespaces = {
                'ns': 'urn:ebay:apis:eBLBaseComponents'
            }
            
            # ItemSpecifics要素を検索
            item_specifics = root.find('.//ns:ItemSpecifics', namespaces)
            
            if item_specifics is None:
                print(f"⚠️ カテゴリ {category_id} のItem Specificsが見つかりません")
                return None
            
            aspects = []
            
            # 各Specificを処理
            for specific in item_specifics.findall('.//ns:NameValueList', namespaces):
                name_elem = specific.find('ns:Name', namespaces)
                values_elem = specific.findall('.//ns:Value', namespaces)
                validation_elem = specific.find('.//ns:ValidationRules', namespaces)
                
                if name_elem is not None:
                    aspect_name = name_elem.text
                    aspect_values = [val.text for val in values_elem if val.text]
                    
                    # 必須・推奨の判定
                    is_required = False
                    is_recommended = False
                    
                    if validation_elem is not None:
                        min_values = validation_elem.find('ns:MinValues', namespaces)
                        if min_values is not None and min_values.text:
                            is_required = int(min_values.text) > 0
                        
                        # 推奨の判定（MaxValuesが設定されている場合）
                        max_values = validation_elem.find('ns:MaxValues', namespaces)
                        if max_values is not None and max_values.text:
                            is_recommended = True
                    
                    aspects.append({
                        "name": aspect_name,
                        "required": is_required,
                        "recommended": is_recommended,
                        "values": aspect_values
                    })
            
            if aspects:
                return {
                    "category_id": category_id,
                    "category_name": f"Category {category_id}",
                    "aspects": aspects,
                    "source": "eBay Trading API"
                }
            else:
                print(f"⚠️ カテゴリ {category_id} のItem Specificsが空です")
                return None
                
        except Exception as e:
            print(f"XML解析エラー: {e}")
            return None
    
    def _extract_aspects_from_response(self, response_data: Dict) -> Optional[Dict]:
        """APIレスポンスからAspects情報を抽出"""
        try:
            print(f"🔍 Finding APIレスポンス解析中...")
            
            # Finding APIのレスポンス構造を確認
            if 'findItemsAdvancedResponse' in response_data:
                search_result = response_data['findItemsAdvancedResponse'][0]
                if 'searchResult' in search_result and 'item' in search_result['searchResult'][0]:
                    items = search_result['searchResult'][0]['item']
                    if items:
                        # 最初のアイテムからItem Specificsを抽出
                        first_item = items[0]
                        if 'itemSpecifics' in first_item:
                            item_specifics = first_item['itemSpecifics'][0]
                            aspects = []
                            
                            # NameValueListを処理
                            if 'nameValueList' in item_specifics:
                                for nv in item_specifics['nameValueList']:
                                    if 'name' in nv and 'value' in nv:
                                        aspect_name = nv['name']
                                        aspect_values = nv['value'] if isinstance(nv['value'], list) else [nv['value']]
                                        
                                        aspects.append({
                                            "name": aspect_name,
                                            "required": False,  # Finding APIでは必須情報が不明
                                            "recommended": True,
                                            "values": aspect_values
                                        })
                            
                            if aspects:
                                return {
                                    "category_id": first_item.get('primaryCategory', [{}])[0].get('categoryId', 'unknown'),
                                    "category_name": first_item.get('primaryCategory', [{}])[0].get('categoryName', 'Unknown'),
                                    "aspects": aspects,
                                    "source": "eBay Finding API"
                                }
            
            # デフォルトのAspectsを返す
            print(f"⚠️ Finding APIからAspects情報を抽出できませんでした。デフォルト値を返します。")
            return {
                "category_id": "default",
                "category_name": "Default Category",
                "aspects": [
                    {
                        "name": "Condition",
                        "required": True,
                        "recommended": False,
                        "values": ["New", "Used", "Refurbished"]
                    },
                    {
                        "name": "Brand",
                        "required": False,
                        "recommended": True,
                        "values": ["Branded", "Unbranded", "Other"]
                    }
                ],
                "source": "eBay Finding API (Default)"
            }
            
        except Exception as e:
            print(f"❌ Aspects抽出エラー: {e}")
            return None
    
    def get_mock_aspects(self, category_id: str) -> Dict:
        """モックAspectsデータを返す（APIが利用できない場合）"""
        # カテゴリー別の一般的なAspects
        mock_aspects = {
            "20081": {  # Antiques
                "category_id": category_id,
                "category_name": "Antiques",
                "aspects": [
                    {"name": "Condition", "required": True, "values": ["Excellent", "Good", "Fair", "Poor"]},
                    {"name": "Age", "required": False, "values": ["Pre-1900", "1900-1949", "1950-1999", "2000+"]},
                    {"name": "Material", "required": False, "values": ["Wood", "Metal", "Glass", "Ceramic", "Other"]}
                ]
            },
            "293": {  # Computers/Electronics
                "category_id": category_id,
                "category_name": "Computers & Electronics",
                "aspects": [
                    {"name": "Brand", "required": True, "values": ["Apple", "Dell", "HP", "Lenovo", "Samsung", "Other"]},
                    {"name": "Condition", "required": True, "values": ["New", "Used", "Refurbished"]},
                    {"name": "Model", "required": False, "values": []},
                    {"name": "Processor", "required": False, "values": ["Intel", "AMD", "Other"]}
                ]
            },
            "11450": {  # Clothing
                "category_id": category_id,
                "category_name": "Clothing",
                "aspects": [
                    {"name": "Size", "required": True, "values": ["XS", "S", "M", "L", "XL", "XXL", "Other"]},
                    {"name": "Color", "required": True, "values": ["Black", "White", "Blue", "Red", "Green", "Other"]},
                    {"name": "Material", "required": False, "values": ["Cotton", "Polyester", "Wool", "Silk", "Other"]},
                    {"name": "Style", "required": False, "values": ["Casual", "Formal", "Sport", "Vintage", "Other"]}
                ]
            },
            "888": {  # Sporting Goods
                "category_id": category_id,
                "category_name": "Sporting Goods",
                "aspects": [
                    {"name": "Brand", "required": True, "values": ["Nike", "Adidas", "Under Armour", "Other"]},
                    {"name": "Condition", "required": True, "values": ["New", "Used", "Refurbished"]},
                    {"name": "Size", "required": False, "values": ["Small", "Medium", "Large", "Other"]},
                    {"name": "Sport", "required": False, "values": ["Basketball", "Soccer", "Tennis", "Golf", "Other"]}
                ]
            },
            "143": {  # Collectibles
                "category_id": category_id,
                "category_name": "Collectibles",
                "aspects": [
                    {"name": "Condition", "required": True, "values": ["Mint", "Near Mint", "Excellent", "Good", "Fair"]},
                    {"name": "Year", "required": False, "values": ["2020s", "2010s", "2000s", "1990s", "1980s", "1970s", "1960s", "1950s", "Pre-1950"]},
                    {"name": "Brand", "required": False, "values": ["Disney", "Marvel", "DC Comics", "Star Wars", "Other"]},
                    {"name": "Type", "required": False, "values": ["Pin", "Patch", "Figure", "Card", "Other"]}
                ]
            },
            "28109": {  # Disney Pins & Patches
                "category_id": category_id,
                "category_name": "Disney Pins & Patches",
                "aspects": [
                    {"name": "Condition", "required": True, "values": ["Mint", "Near Mint", "Excellent", "Good", "Fair"]},
                    {"name": "Brand", "required": True, "values": ["Disney", "Disney Parks", "Disney Store", "Other"]},
                    {"name": "Type", "required": False, "values": ["Pin", "Patch", "Set", "Limited Edition", "Other"]},
                    {"name": "Character", "required": False, "values": ["Mickey Mouse", "Minnie Mouse", "Donald Duck", "Goofy", "Other"]},
                    {"name": "Year", "required": False, "values": ["2024", "2023", "2022", "2021", "2020", "2019", "2018", "2017", "2016", "2015", "2014", "2013", "2012", "2011", "2010", "2009", "2008", "2007", "2006", "2005", "2004", "2003", "2002", "2001", "2000", "1999", "1998", "1997", "1996", "1995", "1994", "1993", "1992", "1991", "1990", "1989", "1988", "1987", "1986", "1985", "1984", "1983", "1982", "1981", "1980", "1979", "1978", "1977", "1976", "1975", "1974", "1973", "1972", "1971", "1970", "1969", "1968", "1967", "1966", "1965", "1964", "1963", "1962", "1961", "1960", "1959", "1958", "1957", "1956", "1955", "1954", "1953", "1952", "1951", "1950", "Pre-1950"]}
                ]
            }
        }
        
        # カテゴリーIDに基づいて適切なAspectsを返す
        if category_id in mock_aspects:
            print(f"✅ カテゴリ {category_id} の専用モックデータを使用")
            return mock_aspects[category_id]
        else:
            # デフォルトのAspects
            print(f"⚠️ カテゴリ {category_id} の専用データがないため、汎用データを使用")
            return {
                "category_id": category_id,
                "category_name": "General",
                "aspects": [
                    {"name": "Condition", "required": True, "values": ["New", "Used", "Refurbished"]},
                    {"name": "Brand", "required": False, "values": ["Branded", "Unbranded", "Other"]}
                ]
            }
    
    def get_required_aspects(self, category_id: str) -> List[Dict]:
        """必須Aspectsのみを取得"""
        aspects_data = self.get_category_aspects(category_id)
        if aspects_data and "aspects" in aspects_data:
            return [aspect for aspect in aspects_data["aspects"] if aspect.get("required", False)]
        return []
    
    def get_all_aspects(self, category_id: str) -> List[Dict]:
        """全Aspectsを取得"""
        aspects_data = self.get_category_aspects(category_id)
        if aspects_data and "aspects" in aspects_data:
            return aspects_data["aspects"]
        return []
    
    def validate_aspects(self, category_id: str, provided_aspects: Dict) -> Dict:
        """提供されたAspectsを検証"""
        required_aspects = self.get_required_aspects(category_id)
        missing_aspects = []
        invalid_values = {}
        
        for aspect in required_aspects:
            aspect_name = aspect["name"]
            if aspect_name not in provided_aspects:
                missing_aspects.append(aspect_name)
            else:
                # 値の検証
                provided_value = provided_aspects[aspect_name]
                valid_values = aspect.get("values", [])
                if valid_values and provided_value not in valid_values:
                    if aspect_name not in invalid_values:
                        invalid_values[aspect_name] = []
                    invalid_values[aspect_name].append(provided_value)
        
        return {
            "valid": len(missing_aspects) == 0 and len(invalid_values) == 0,
            "missing_aspects": missing_aspects,
            "invalid_values": invalid_values
        }

# グローバルインスタンス
ebay_aspects_manager = EbayAspectsManager()
