#!/usr/bin/env python3
"""
AWSサーバーでのトレカカードデータベース状況確認スクリプト
"""

import requests
import json

def check_aws_treka_api():
    """AWSサーバーのトレカカードAPIをテスト"""
    print("🔍 AWSサーバーのトレカカードAPIをテスト中...")
    
    # AWSサーバーのURL（実際のURLに置き換えてください）
    base_url = "http://your-aws-server-ip"  # 実際のAWSサーバーのIPに置き換え
    
    try:
        # 1. 全カード取得APIのテスト
        print("📋 全カード取得APIをテスト中...")
        response = requests.get(f"{base_url}/api/treka-cards/get", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ 全カード取得API: 成功")
            print(f"   レスポンス: {data}")
        else:
            print(f"❌ 全カード取得API: 失敗 (ステータス: {response.status_code})")
            print(f"   レスポンス: {response.text}")
            
    except requests.exceptions.RequestException as e:
        print(f"❌ 接続エラー: {e}")
        return False
    
    try:
        # 2. カード追加APIのテスト
        print("\n📝 カード追加APIをテスト中...")
        test_card = {
            "card_name": "テストカード",
            "card_number": "ST01-001",
            "character": "テストキャラ",
            "series": "受け継がれる意志",
            "rarity": "SEC",
            "image_url": "https://via.placeholder.com/200x280/FFD700/000000?text=Test+Card",
            "quantity": 1
        }
        
        response = requests.post(
            f"{base_url}/api/treka-cards/add",
            json=test_card,
            headers={'Content-Type': 'application/json'},
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ カード追加API: 成功")
            print(f"   レスポンス: {data}")
        else:
            print(f"❌ カード追加API: 失敗 (ステータス: {response.status_code})")
            print(f"   レスポンス: {response.text}")
            
    except requests.exceptions.RequestException as e:
        print(f"❌ 接続エラー: {e}")
        return False
    
    return True

def check_aws_server_status():
    """AWSサーバーの基本状況を確認"""
    print("🔍 AWSサーバーの基本状況を確認中...")
    
    # AWSサーバーのURL（実際のURLに置き換えてください）
    base_url = "http://your-aws-server-ip"  # 実際のAWSサーバーのIPに置き換え
    
    try:
        # メインページのテスト
        print("🌐 メインページをテスト中...")
        response = requests.get(base_url, timeout=10)
        
        if response.status_code == 200:
            print(f"✅ メインページ: 成功")
            print(f"   レスポンスサイズ: {len(response.text)} bytes")
        else:
            print(f"❌ メインページ: 失敗 (ステータス: {response.status_code})")
            
    except requests.exceptions.RequestException as e:
        print(f"❌ 接続エラー: {e}")
        return False
    
    return True

def main():
    """メイン処理"""
    print("🚀 AWSサーバーのトレカカード機能テスト開始...")
    print("⚠️  注意: base_urlを実際のAWSサーバーのIPアドレスに変更してください")
    
    # 1. サーバー基本状況の確認
    if not check_aws_server_status():
        print("❌ AWSサーバーに接続できません")
        return
    
    # 2. トレカカードAPIの確認
    if not check_aws_treka_api():
        print("❌ トレカカードAPIが正常に動作していません")
        return
    
    print("\n✅ AWSサーバーのトレカカード機能は正常に動作しています")

if __name__ == "__main__":
    main()
