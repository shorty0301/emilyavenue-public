#!/usr/bin/env python3
"""
AWSサーバーのデータ状況確認スクリプト
"""

import requests
import json
import sys

def check_aws_server_data(aws_url):
    """AWSサーバーのデータ状況を確認"""
    print(f"🔍 AWSサーバーのデータ状況を確認中...")
    print(f"🌐 サーバーURL: {aws_url}")
    
    try:
        # 1. サーバーの基本接続確認
        print("\n📡 サーバー接続確認中...")
        response = requests.get(aws_url, timeout=10)
        if response.status_code == 200:
            print("✅ サーバー接続: 成功")
        else:
            print(f"❌ サーバー接続: 失敗 (ステータス: {response.status_code})")
            return False
        
        # 2. トレカカードAPIの確認
        print("\n📋 トレカカードAPI確認中...")
        api_url = f"{aws_url}/api/treka-cards/get"
        response = requests.get(api_url, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            print("✅ トレカカードAPI: 成功")
            print(f"   レスポンス: {json.dumps(data, indent=2, ensure_ascii=False)}")
            
            if data.get('success') and data.get('cards'):
                print(f"📊 登録カード数: {len(data['cards'])}枚")
                for i, card in enumerate(data['cards'], 1):
                    print(f"   {i}. {card.get('card_name', 'N/A')} ({card.get('card_number', 'N/A')})")
            else:
                print("📊 登録カード数: 0枚")
        else:
            print(f"❌ トレカカードAPI: 失敗 (ステータス: {response.status_code})")
            print(f"   レスポンス: {response.text}")
            return False
        
        # 3. カード追加テスト
        print("\n🧪 カード追加テスト中...")
        test_card = {
            "card_name": "AWSテストカード",
            "card_number": "ST01-001",
            "character": "テストキャラ",
            "series": "受け継がれる意志",
            "rarity": "SEC",
            "image_url": "https://via.placeholder.com/200x280/FFD700/000000?text=AWS+Test",
            "quantity": 1
        }
        
        add_url = f"{aws_url}/api/treka-cards/add"
        response = requests.post(
            add_url,
            json=test_card,
            headers={'Content-Type': 'application/json'},
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            print("✅ カード追加テスト: 成功")
            print(f"   レスポンス: {json.dumps(data, indent=2, ensure_ascii=False)}")
        else:
            print(f"❌ カード追加テスト: 失敗 (ステータス: {response.status_code})")
            print(f"   レスポンス: {response.text}")
            return False
        
        return True
        
    except requests.exceptions.RequestException as e:
        print(f"❌ 接続エラー: {e}")
        return False
    except Exception as e:
        print(f"❌ 予期しないエラー: {e}")
        return False

def main():
    """メイン処理"""
    print("🚀 AWSサーバーデータ確認開始...")
    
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
    
    print(f"🌐 確認対象: {aws_url}")
    
    # データ状況確認
    if check_aws_server_data(aws_url):
        print("\n✅ AWSサーバーのデータ確認完了")
    else:
        print("\n❌ AWSサーバーのデータ確認に失敗しました")
        print("\n🔧 修正手順:")
        print("1. AWSサーバーに接続: ssh -i your-key.pem ubuntu@your-aws-ip")
        print("2. アプリケーションディレクトリに移動: cd /home/ubuntu/ebay-app")
        print("3. データベース初期化: python3 init_aws_treka_db.py")
        print("4. アプリケーション再起動: sudo systemctl restart ebay-app")

if __name__ == "__main__":
    main()
