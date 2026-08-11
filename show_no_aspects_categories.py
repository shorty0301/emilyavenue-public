#!/usr/bin/env python3
"""
AspectsなしのカテゴリIDを表示するスクリプト
"""

import json
import time
from datetime import datetime
from ebay_publisher import EbayPublisher

def find_no_aspects_categories(sample_size=100):
    """Aspectsなしのカテゴリを探す"""
    try:
        # カテゴリデータを読み込み
        with open('categories.json', 'r', encoding='utf-8') as f:
            categories = json.load(f)
        
        # サンプルを取得
        sample_categories = categories[:sample_size]
        
        print(f"📊 全カテゴリ数: {len(categories)}")
        print(f"🔍 サンプルサイズ: {len(sample_categories)}")
        print(f"🚀 Aspectsなしのカテゴリを探します")
        print(f"⏰ 開始時刻: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 80)
        
        publisher = EbayPublisher()
        no_aspects_categories = []
        
        # 各カテゴリを処理
        for i, category in enumerate(sample_categories, 1):
            category_id = category['id']
            category_name = category['name']
            
            print(f"[{i:3d}/{len(sample_categories)}] カテゴリID: {category_id} - {category_name[:60]}{'...' if len(category_name) > 60 else ''}")
            
            try:
                # item specificsを取得
                result = publisher.get_category_aspects(category_id)
                
                # Aspectsなしの場合を記録
                if result.get('source') == 'none' or (result.get('success') and len(result.get('aspects', [])) == 0):
                    no_aspects_categories.append({
                        'id': category_id,
                        'name': category_name,
                        'source': result.get('source', 'unknown'),
                        'aspects_count': len(result.get('aspects', [])),
                        'error': result.get('error', '')
                    })
                    print(f"  ⚪ Aspectsなし: {result.get('source', 'unknown')}")
                elif result.get('success'):
                    if result.get('source') == 'api':
                        print(f"  ✅ API取得成功: {len(result.get('aspects', []))}個のAspects")
                    elif result.get('source') == 'manual_mapping':
                        print(f"  📋 手動マッピング: {len(result.get('aspects', []))}個のAspects")
                else:
                    print(f"  ❌ 失敗: {result.get('error', 'Unknown error')}")
                
                # API制限を避けるための待機
                time.sleep(0.5)
                    
            except Exception as e:
                print(f"  ❌ エラー: {str(e)}")
                time.sleep(1)
        
        # 結果を表示
        print_no_aspects_results(no_aspects_categories)
        
        return no_aspects_categories
        
    except Exception as e:
        print(f"❌ 全体エラー: {e}")
        return []

def print_no_aspects_results(no_aspects_categories):
    """Aspectsなしのカテゴリ結果を表示"""
    print("\n" + "=" * 80)
    print("⚪ Aspectsなしのカテゴリ一覧")
    print("=" * 80)
    
    if not no_aspects_categories:
        print("🎉 Aspectsなしのカテゴリは見つかりませんでした！")
        return
    
    print(f"📊 見つかったAspectsなしカテゴリ数: {len(no_aspects_categories)}")
    print()
    
    for i, cat in enumerate(no_aspects_categories, 1):
        print(f"{i:2d}. カテゴリID: {cat['id']}")
        print(f"    名前: {cat['name']}")
        print(f"    ソース: {cat['source']}")
        print(f"    Aspects数: {cat['aspects_count']}")
        if cat['error']:
            print(f"    エラー: {cat['error']}")
        print()
    
    print("=" * 80)
    print("💡 これらのカテゴリIDはAspectsが取得できませんでした")
    print("💡 カテゴリIDの例:")
    for cat in no_aspects_categories[:5]:  # 最初の5個のIDを表示
        print(f"   - {cat['id']}")

if __name__ == "__main__":
    start_time = time.time()
    print("🚀 Aspectsなしのカテゴリを探します")
    print("⚠️ サンプルサイズ: 100カテゴリ")
    print("⚠️ 実行時間: 約1-2分")
    
    no_aspects_categories = find_no_aspects_categories(100)
    
    print(f"\n⏰ 終了時刻: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    elapsed_time = time.time() - start_time
    print(f"⏱️ 実行時間: {elapsed_time:.1f}秒")
