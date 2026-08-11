#!/usr/bin/env python3
"""
親カテゴリを削除して末端カテゴリのみを残すスクリプト
"""

import json
import shutil
from datetime import datetime

def remove_parent_categories():
    """親カテゴリを削除して末端カテゴリのみを残す"""
    try:
        # バックアップを作成
        backup_filename = f"categories_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        shutil.copy2('categories.json', backup_filename)
        print(f"✅ バックアップを作成しました: {backup_filename}")
        
        # 元のファイルを読み込み
        with open('categories.json', 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        print(f"📊 元のカテゴリ数: {len(data)}")
        
        # 親カテゴリを除外（level=1で、'>'が含まれていないもの）
        filtered_categories = []
        parent_categories_removed = []
        
        for cat in data:
            # 親カテゴリの条件をチェック
            is_parent = (
                cat.get('level') == '1' and 
                '>' not in cat.get('name', '') and 
                cat.get('parent_id') == '0'
            )
            
            if is_parent:
                parent_categories_removed.append(cat)
            else:
                filtered_categories.append(cat)
        
        print(f"🗑️ 削除された親カテゴリ数: {len(parent_categories_removed)}")
        print(f"📊 残ったカテゴリ数: {len(filtered_categories)}")
        
        # 削除された親カテゴリの一覧を表示
        print("\n🗑️ 削除された親カテゴリ:")
        print("=" * 60)
        for i, cat in enumerate(parent_categories_removed, 1):
            print(f"{i:2d}. ID: {cat['id']:>6} | Name: {cat['name']}")
        
        # フィルタリングされたデータを保存
        with open('categories.json', 'w', encoding='utf-8') as f:
            json.dump(filtered_categories, f, ensure_ascii=False, indent=2)
        
        print(f"\n✅ 親カテゴリを削除してcategories.jsonを更新しました")
        print(f"📊 削除前: {len(data)} カテゴリ")
        print(f"📊 削除後: {len(filtered_categories)} カテゴリ")
        print(f"📊 削除数: {len(parent_categories_removed)} カテゴリ")
        
        return {
            'original_count': len(data),
            'filtered_count': len(filtered_categories),
            'removed_count': len(parent_categories_removed),
            'backup_file': backup_filename
        }
        
    except Exception as e:
        print(f"❌ エラー: {e}")
        return None

if __name__ == "__main__":
    result = remove_parent_categories()
    if result:
        print(f"\n🎯 処理完了!")
        print(f"バックアップファイル: {result['backup_file']}")
    else:
        print(f"\n❌ 処理に失敗しました")

