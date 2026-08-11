#!/usr/bin/env python3
"""
eBay売上データ取得API
注文履歴、売上金額、手数料などの取得
"""

import requests
import json
import os
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from dotenv import load_dotenv

# .envファイルを読み込み
load_dotenv()

class EbaySalesAPI:
    def __init__(self):
        # eBay API設定
        self.client_id = os.getenv('EBAY_CLIENT_ID')
        self.client_secret = os.getenv('EBAY_CLIENT_SECRET')
        self.refresh_token = os.getenv('EBAY_REFRESH_TOKEN')
        self.ebay_env = os.getenv('EBAY_ENV', 'PRODUCTION')
        
        # アクセストークン
        self.access_token = None
        self.token_expires_at = 0
        
        # API エンドポイント
        if self.ebay_env == 'PRODUCTION':
            self.base_url = "https://api.ebay.com"
        else:
            self.base_url = "https://api.sandbox.ebay.com"
        
        # Order Management API エンドポイント
        self.fulfillment_url = f"{self.base_url}/sell/fulfillment/v1"
        self.order_url = f"{self.base_url}/sell/fulfillment/v1"
        
    def _get_access_token(self) -> Optional[str]:
        """OAuth2.0アクセストークンを取得・更新"""
        current_time = time.time()
        
        # トークンが有効な場合は既存のものを返す
        if self.access_token and current_time < self.token_expires_at:
            return self.access_token
        
        if not all([self.client_id, self.client_secret, self.refresh_token]):
            print("⚠️ eBay API認証情報が設定されていません")
            return None
        
        try:
            # トークンエンドポイント
            token_url = f"{self.base_url}/identity/v1/oauth2/token"
            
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
                'scope': 'https://api.ebay.com/oauth/api_scope https://api.ebay.com/oauth/api_scope/sell.fulfillment.readonly https://api.ebay.com/oauth/api_scope/sell.account.readonly'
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
    
    def get_orders(self, 
                   created_from: str = None, 
                   created_to: str = None, 
                   limit: int = 100,
                   offset: int = 0) -> Optional[Dict]:
        """注文データを取得"""
        access_token = self._get_access_token()
        if not access_token:
            return None
        
        try:
            # 日付のデフォルト設定（過去30日）
            if not created_from:
                created_from = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%dT%H:%M:%S.000Z')
            if not created_to:
                # 現在時刻から1日以上前を終了日時とする（eBay APIの制限）
                created_to = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%dT%H:%M:%S.000Z')
            
            # リクエストヘッダー
            headers = {
                'Authorization': f'Bearer {access_token}',
                'Content-Type': 'application/json',
                'X-EBAY-C-MARKETPLACE-ID': 'EBAY_US'  # アメリカ市場
            }
            
            # クエリパラメータ
            params = {
                'filter': f'creationdate:[{created_from}..{created_to}]',
                'limit': str(limit),
                'offset': str(offset)
            }
            
            print(f"📦 注文データを取得中... ({created_from} から {created_to})")
            
            response = requests.get(
                f"{self.fulfillment_url}/order",
                headers=headers,
                params=params,
                timeout=30
            )
            
            print(f"📡 レスポンス: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ {len(data.get('orders', []))}件の注文を取得しました")
                return data
            else:
                print(f"❌ 注文取得エラー: {response.status_code}")
                print(f"エラー詳細: {response.text[:500]}")
                return None
                
        except Exception as e:
            print(f"❌ 注文取得エラー: {e}")
            return None
    
    def get_order_details(self, order_id: str) -> Optional[Dict]:
        """特定の注文の詳細を取得"""
        access_token = self._get_access_token()
        if not access_token:
            return None
        
        try:
            headers = {
                'Authorization': f'Bearer {access_token}',
                'Content-Type': 'application/json'
            }
            
            print(f"📋 注文詳細を取得中... Order ID: {order_id}")
            
            response = requests.get(
                f"{self.fulfillment_url}/order/{order_id}",
                headers=headers,
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ 注文詳細を取得しました: {order_id}")
                return data
            else:
                print(f"❌ 注文詳細取得エラー: {response.status_code}")
                return None
                
        except Exception as e:
            print(f"❌ 注文詳細取得エラー: {e}")
            return None
    
    def parse_sales_data(self, orders_data: Dict) -> List[Dict]:
        """注文データを売上データ形式に変換
        eBayから取得する情報: 注文日、商品名、売上金額のみ
        仕入額・送料は未記入（0）で新規反映し、手動入力が必要
        """
        sales_data = []
        
        if not orders_data or 'orders' not in orders_data:
            return sales_data
        
        for order in orders_data['orders']:
            try:
                # 注文の基本情報
                order_id = order.get('orderId', '')
                creation_date = order.get('creationDate', '')
                
                # 日付をフォーマット
                if creation_date:
                    try:
                        # ISO形式の日付をパース
                        dt = datetime.fromisoformat(creation_date.replace('Z', '+00:00'))
                        formatted_date = dt.strftime('%Y-%m-%d')
                    except:
                        formatted_date = creation_date[:10] if len(creation_date) >= 10 else creation_date
                else:
                    formatted_date = datetime.now().strftime('%Y-%m-%d')
                
                # 各商品の売上データを処理
                if 'lineItems' in order:
                    for item in order['lineItems']:
                        # 商品情報
                        product_name = item.get('title', 'Unknown Product')
                        
                        # 価格情報
                        line_item_cost = item.get('lineItemCost', {})
                        unit_price = float(line_item_cost.get('value', 0))
                        quantity = int(item.get('quantity', 1))
                        total_sales = unit_price * quantity
                        
                        # 手数料情報
                        fees = item.get('fees', [])
                        ebay_fee = 0
                        paypal_fee = 0
                        
                        for fee in fees:
                            fee_type = fee.get('feeType', '')
                            fee_amount = float(fee.get('amount', {}).get('value', 0))
                            
                            if 'FINAL_VALUE_FEE' in fee_type:
                                ebay_fee += fee_amount
                            elif 'PAYPAL_FEE' in fee_type:
                                paypal_fee += fee_amount
                        
                        # 送料（未記入 - 手動入力が必要）
                        shipping_cost = 0
                        
                        # 仕入額（未記入 - 手動入力が必要）
                        cost = 0
                        
                        # Payoneer手数料（2%）
                        payoneer_fee = total_sales * 0.02
                        
                        # 利益計算（仕入額と送料が未記入のため、手数料のみを差し引く）
                        total_fees = ebay_fee + payoneer_fee
                        profit = total_sales - cost - shipping_cost - total_fees
                        profit_rate = (profit / total_sales * 100) if total_sales > 0 else 0
                        
                        # ステータス
                        fulfillment_status = item.get('fulfillmentStatus', '')
                        if fulfillment_status == 'FULFILLED':
                            status = '完了'
                        elif fulfillment_status == 'IN_PROGRESS':
                            status = '配送中'
                        else:
                            status = '処理中'
                        
                        sales_data.append({
                            'id': f"{order_id}_{item.get('lineItemId', '')}",
                            'date': formatted_date,
                            'product': product_name,
                            'sales': round(total_sales, 2),
                            'cost': round(cost, 2),  # 未記入（0）
                            'shipping': round(shipping_cost, 2),  # 未記入（0）
                            'ebay_fee': round(ebay_fee, 2),
                            'paypal_fee': round(payoneer_fee, 2),  # Payoneer手数料として保存
                            'profit': round(profit, 2),
                            'profit_rate': round(profit_rate, 1),
                            'status': status,
                            'order_id': order_id,
                            'quantity': quantity
                        })
                        
            except Exception as e:
                print(f"❌ 注文データ解析エラー: {e}")
                continue
        
        return sales_data
    
    def get_sales_summary(self, days: int = 30) -> Dict:
        """売上サマリーを取得"""
        # 日付範囲を設定（eBay APIの制限により現在時刻から1日以上前まで）
        created_to = datetime.now() - timedelta(days=1)
        created_from = created_to - timedelta(days=days)
        
        # 注文データを取得
        orders_data = self.get_orders(
            created_from=created_from.strftime('%Y-%m-%dT%H:%M:%S.000Z'),
            created_to=created_to.strftime('%Y-%m-%dT%H:%M:%S.000Z')
        )
        
        if not orders_data:
            return {
                'total_sales': 0,
                'total_profit': 0,
                'total_orders': 0,
                'avg_order_value': 0,
                'sales_data': []
            }
        
        # 売上データを解析
        sales_data = self.parse_sales_data(orders_data)
        
        # サマリー計算
        total_sales = sum(item['sales'] for item in sales_data)
        total_profit = sum(item['profit'] for item in sales_data)
        total_orders = len(set(item['order_id'] for item in sales_data))
        avg_order_value = total_sales / total_orders if total_orders > 0 else 0
        
        return {
            'total_sales': total_sales,
            'total_profit': total_profit,
            'total_orders': total_orders,
            'avg_order_value': int(avg_order_value),
            'sales_data': sales_data
        }

# グローバルインスタンス
ebay_sales_api = EbaySalesAPI()

# テスト用の関数
def test_ebay_sales():
    """eBay売上データ取得のテスト"""
    print("🧪 eBay売上データ取得テスト開始...")
    
    # 売上サマリーを取得（過去90日）
    summary = ebay_sales_api.get_sales_summary(days=90)
    
    print(f"📊 売上サマリー (過去90日):")
    print(f"  総売上: ${summary['total_sales']:.2f}")
    print(f"  総利益: ${summary['total_profit']:.2f}")
    print(f"  総注文数: {summary['total_orders']}")
    print(f"  平均注文額: ${summary['avg_order_value']:.2f}")
    print(f"  商品数: {len(summary['sales_data'])}")
    
    # 売上データの詳細表示（最初の5件）
    if summary['sales_data']:
        print(f"\n📋 売上データ詳細 (最初の5件):")
        for i, item in enumerate(summary['sales_data'][:5]):
            print(f"  {i+1}. {item['date']} - {item['product']}")
            print(f"     売上: ${item['sales']:.2f} | 利益: ${item['profit']:.2f} | 利益率: {item['profit_rate']}%")
    
    return summary

if __name__ == "__main__":
    test_ebay_sales()
