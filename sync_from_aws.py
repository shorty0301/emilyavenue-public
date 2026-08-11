#!/usr/bin/env python3
"""
AWSサーバーからデータを取得してローカルに同期するスクリプト
"""

import requests
import json
import sys
import os
import shutil
from treka_cards_manager import TrekaCardsManager

def backup_local_database():
    """ローカルのデータベースをバックアップ"""
    print("💾 ローカルデータベースをバックアップ中...")
    
    db_path = 'treka_cards.db'
    backup_path = f'treka_cards_backup_{int(__import__("time").time())}.db'
    
    if os.path.exists(db_path):
        shutil.copy2(db_path, backup_path)
        print(f"✅ バックアップ完了: {backup_path}")
        return backup_path
    else:
        print("⚠️ ローカルデータベースが見つかりません")
        return None

def get_aws_cards(aws_url):
    """AWSサーバーからカードデータを取得"""
    print(f"📋 AWSサーバーからカードデータを取得中...")
    print(f"🌐 サーバーURL: {aws_url}")
    
    try:
        response = requests.get(f"{aws_url}/api/treka-cards/get", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            if data.get('success') and data.get('cards'):
                cards = data['cards']
                print(f"✅ AWSカード取得成功: {len(cards)}枚")
                for i, card in enumerate(cards, 1):
                    print(f"   {i}. {card.get('card_name', 'N/A')} ({card.get('card_number', 'N/A')})")
                return cards
            else:
                print("📊 AWSサーバーにカードがありません")
                return []
        else:
            print(f"❌ AWSカード取得失敗: {response.status_code}")
            print(f"   レスポンス: {response.text}")
            return None
            
    except requests.exceptions.RequestException as e:
        print(f"❌ 接続エラー: {e}")
        return None
    except Exception as e:
        print(f"❌ 予期しないエラー: {e}")
        return None

def clear_local_database():
    """ローカルのデータベースをクリア"""
    print("🗑️ ローカルデータベースをクリア中...")
    
    try:
        # データベースファイルを削除
        db_path = 'treka_cards.db'
        if os.path.exists(db_path):
            os.remove(db_path)
            print("✅ ローカルデータベースを削除しました")
        
        # 新しいデータベースを初期化
        manager = TrekaCardsManager()
        print("✅ 新しいデータベースを初期化しました")
        return True
    except Exception as e:
        print(f"❌ データベースクリアエラー: {e}")
        return False

def sync_aws_cards_to_local(cards):
    """AWSのカードデータをローカルに同期"""
    print(f"\n🔄 AWSのカードデータをローカルに同期中...")
    
    if not cards:
        print("📊 同期するカードがありません")
        return True
    
    try:
        manager = TrekaCardsManager()
        success_count = 0
        error_count = 0
        
        for i, card in enumerate(cards, 1):
            print(f"\n📝 カード {i}/{len(cards)} を同期中: {card.get('card_name', 'N/A')}")
            
            # カードデータを準備
            card_data = {
                'card_name': card.get('card_name', ''),
                'card_number': card.get('card_number', ''),
                'character': card.get('character', ''),
                'series': card.get('series', ''),
                'rarity': card.get('rarity', ''),
                'image_url': card.get('image_url', ''),
                'quantity': card.get('quantity', 1)
            }
            
            # ローカルデータベースにカードを追加
            result = manager.add_card(card_data)
            if result['success']:
                print(f"   ✅ 同期成功")
                success_count += 1
            else:
                print(f"   ❌ 同期失敗: {result['error']}")
                error_count += 1
        
        print(f"\n📊 同期結果:")
        print(f"   ✅ 成功: {success_count}枚")
        print(f"   ❌ 失敗: {error_count}枚")
        
        return error_count == 0
        
    except Exception as e:
        print(f"❌ 同期エラー: {e}")
        return False

def verify_local_sync():
    """ローカルの同期結果を確認"""
    print(f"\n🔍 ローカルの同期結果を確認中...")
    
    try:
        manager = TrekaCardsManager()
        result = manager.get_all_cards()
        
        if result['success']:
            cards = result['data']
            print(f"✅ ローカル確認成功: {len(cards)}枚のカード")
            for i, card in enumerate(cards, 1):
                print(f"   {i}. {card.get('card_name', 'N/A')} ({card.get('card_number', 'N/A')})")
            return True
        else:
            print(f"❌ ローカル確認失敗: {result['error']}")
            return False
            
    except Exception as e:
        print(f"❌ ローカル確認エラー: {e}")
        return False

def main():
    """メイン処理"""
    print("🚀 AWSサーバーからローカルにデータを同期開始...")
    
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
    
    print(f"🌐 同期元: {aws_url}")
    
    # 1. ローカルデータベースをバックアップ
    backup_path = backup_local_database()
    
    # 2. AWSサーバーからカードデータを取得
    aws_cards = get_aws_cards(aws_url)
    if aws_cards is None:
        print("❌ AWSサーバーからデータを取得できませんでした")
        return
    
    # 3. ローカルデータベースをクリア
    if not clear_local_database():
        print("❌ ローカルデータベースのクリアに失敗しました")
        return
    
    # 4. AWSのカードデータをローカルに同期
    if not sync_aws_cards_to_local(aws_cards):
        print("❌ AWSデータの同期に失敗しました")
        if backup_path:
            print(f"🔄 バックアップから復元: {backup_path}")
            shutil.copy2(backup_path, 'treka_cards.db')
        return
    
    # 5. ローカルの同期結果を確認
    if verify_local_sync():
        print("\n✅ 同期完了！ローカルデータベースがAWSサーバーのデータで更新されました")
        if backup_path:
            print(f"💾 バックアップファイル: {backup_path}")
    else:
        print("\n❌ 同期に問題があります")
        if backup_path:
            print(f"🔄 バックアップから復元: {backup_path}")
            shutil.copy2(backup_path, 'treka_cards.db')

if __name__ == "__main__":
    main()
