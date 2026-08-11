#!/usr/bin/env python3
"""
AWSサーバーでのトレカカードデータベース初期化スクリプト
"""

import os
import sys
from treka_cards_manager import TrekaCardsManager

def init_treka_database():
    """トレカカードデータベースを初期化"""
    print("🔧 トレカカードデータベースを初期化中...")
    
    try:
        # TrekaCardsManagerを初期化（データベースとテーブルが自動作成される）
        manager = TrekaCardsManager()
        print("✅ データベース初期化完了")
        
        # データベースファイルの存在確認
        db_path = 'treka_cards.db'
        if os.path.exists(db_path):
            print(f"✅ データベースファイルが存在します: {db_path}")
            file_size = os.path.getsize(db_path)
            print(f"   ファイルサイズ: {file_size} bytes")
        else:
            print(f"❌ データベースファイルが見つかりません: {db_path}")
            return False
        
        # テーブル構造の確認
        print("📋 テーブル構造を確認中...")
        result = manager.get_all_cards()
        if result['success']:
            print(f"✅ テーブル構造: 正常")
            print(f"   現在のカード数: {len(result['data'])}")
        else:
            print(f"❌ テーブル構造エラー: {result['error']}")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ データベース初期化エラー: {e}")
        return False

def test_card_operations():
    """カード操作のテスト"""
    print("🧪 カード操作をテスト中...")
    
    try:
        manager = TrekaCardsManager()
        
        # テストカードの追加
        test_card = {
            'card_name': 'AWSテストカード',
            'card_number': 'ST01-001',
            'character': 'テストキャラクター',
            'series': '受け継がれる意志',
            'rarity': 'SEC',
            'image_url': 'https://via.placeholder.com/200x280/FFD700/000000?text=AWS+Test',
            'quantity': 1
        }
        
        result = manager.add_card(test_card)
        if result['success']:
            print("✅ テストカード追加: 成功")
            card_id = result['card_id']
            print(f"   カードID: {card_id}")
            
            # 追加したカードの確認
            all_cards = manager.get_all_cards()
            if all_cards['success']:
                print(f"✅ 全カード取得: 成功 ({len(all_cards['data'])}枚)")
                
                # テストカードの削除
                delete_result = manager.delete_card(card_id)
                if delete_result['success']:
                    print("✅ テストカード削除: 成功")
                else:
                    print(f"❌ テストカード削除: 失敗 - {delete_result['error']}")
            else:
                print(f"❌ 全カード取得: 失敗 - {all_cards['error']}")
        else:
            print(f"❌ テストカード追加: 失敗 - {result['error']}")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ カード操作テストエラー: {e}")
        return False

def main():
    """メイン処理"""
    print("🚀 AWSサーバーでのトレカカードデータベース初期化開始...")
    
    # 現在のディレクトリを確認
    current_dir = os.getcwd()
    print(f"📁 現在のディレクトリ: {current_dir}")
    
    # 必要なファイルの存在確認
    required_files = ['treka_cards_manager.py', 'web_app.py']
    for file in required_files:
        if os.path.exists(file):
            print(f"✅ {file}: 存在")
        else:
            print(f"❌ {file}: 見つかりません")
            return False
    
    # 1. データベース初期化
    if not init_treka_database():
        print("❌ データベース初期化に失敗しました")
        return False
    
    # 2. カード操作テスト
    if not test_card_operations():
        print("❌ カード操作テストに失敗しました")
        return False
    
    print("\n✅ AWSサーバーでのトレカカードデータベース初期化完了！")
    print("🌐 アプリケーションを再起動してください")

if __name__ == "__main__":
    main()
