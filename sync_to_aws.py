#!/usr/bin/env python3
"""
ローカルのデータベースをAWSサーバーに同期するスクリプト
"""

import requests
import json
import sys
from treka_cards_manager import TrekaCardsManager

def get_local_cards():
    """ローカルのカードデータを取得"""
    print("📋 ローカルのカードデータを取得中...")
    
    try:
        manager = TrekaCardsManager()
        result = manager.get_all_cards()
        
        if result['success']:
            cards = result['data']
            print(f"✅ ローカルカード取得成功: {len(cards)}枚")
            for i, card in enumerate(cards, 1):
                print(f"   {i}. {card.get('card_name', 'N/A')} ({card.get('card_number', 'N/A')})")
            return cards
        else:
            print(f"❌ ローカルカード取得失敗: {result['error']}")
            return []
    except Exception as e:
        print(f"❌ ローカルデータ取得エラー: {e}")
        return []

def sync_cards_to_aws(cards, aws_url):
    """カードデータをAWSサーバーに同期"""
    print(f"\n🔄 AWSサーバーにカードを同期中...")
    print(f"🌐 サーバーURL: {aws_url}")
    
    success_count = 0
    error_count = 0
    
    for i, card in enumerate(cards, 1):
        print(f"\n📝 カード {i}/{len(cards)} を同期中: {card.get('card_name', 'N/A')}")
        
        # カードデータを準備
        card_data = {
            "card_name": card.get('card_name', ''),
            "card_number": card.get('card_number', ''),
            "character": card.get('character', ''),
            "series": card.get('series', ''),
            "rarity": card.get('rarity', ''),
            "image_url": card.get('image_url', ''),
            "quantity": card.get('quantity', 1)
        }
        
        try:
            # AWSサーバーにカードを追加
            response = requests.post(
                f"{aws_url}/api/treka-cards/add",
                json=card_data,
                headers={'Content-Type': 'application/json'},
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success'):
                    print(f"   ✅ 同期成功")
                    success_count += 1
                else:
                    print(f"   ❌ 同期失敗: {data.get('error', 'Unknown error')}")
                    error_count += 1
            else:
                print(f"   ❌ HTTP エラー: {response.status_code}")
                print(f"   レスポンス: {response.text}")
                error_count += 1
                
        except requests.exceptions.RequestException as e:
            print(f"   ❌ 接続エラー: {e}")
            error_count += 1
        except Exception as e:
            print(f"   ❌ 予期しないエラー: {e}")
            error_count += 1
    
    return success_count, error_count

def verify_aws_sync(aws_url):
    """AWSサーバーの同期結果を確認"""
    print(f"\n🔍 AWSサーバーの同期結果を確認中...")
    
    try:
        response = requests.get(f"{aws_url}/api/treka-cards/get", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            if data.get('success') and data.get('cards'):
                cards = data['cards']
                print(f"✅ AWSサーバー確認成功: {len(cards)}枚のカード")
                for i, card in enumerate(cards, 1):
                    print(f"   {i}. {card.get('card_name', 'N/A')} ({card.get('card_number', 'N/A')})")
                return True
            else:
                print("❌ AWSサーバーにカードが見つかりません")
                return False
        else:
            print(f"❌ AWSサーバー確認失敗: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ AWSサーバー確認エラー: {e}")
        return False

def main():
    """メイン処理"""
    print("🚀 ローカルデータベースをAWSサーバーに同期開始...")
    
    # AWSサーバーのURLを入力
    if len(sys.argv) > 1:
        aws_url = sys.argv[1]
    else:
        aws_url = input("AWSサーバーのURLを入力してください (例: http://your-aws-ip): ").strip()
    
    if not aws_url:
        print("❌ URLが入力されていません")
        return
    
    if not aws_url.startswith('http'):
        aws_url = f"http://{aws_url}"
    
    print(f"🌐 同期先: {aws_url}")
    
    # 1. ローカルのカードデータを取得
    local_cards = get_local_cards()
    if not local_cards:
        print("❌ ローカルにカードデータがありません")
        return
    
    # 2. AWSサーバーに同期
    success_count, error_count = sync_cards_to_aws(local_cards, aws_url)
    
    # 3. 同期結果を確認
    print(f"\n📊 同期結果:")
    print(f"   ✅ 成功: {success_count}枚")
    print(f"   ❌ 失敗: {error_count}枚")
    
    # 4. AWSサーバーの最終確認
    if verify_aws_sync(aws_url):
        print("\n✅ 同期完了！AWSサーバーにデータが反映されました")
    else:
        print("\n❌ 同期に問題があります。AWSサーバーの設定を確認してください")

if __name__ == "__main__":
    main()
