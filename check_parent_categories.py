#!/usr/bin/env python3
"""
親カテゴリを確認するスクリプト
"""

import json

def check_parent_categories():
    """親カテゴリを確認"""
    try:
        with open('categories.json', 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # 親カテゴリを抽出（level=1で、'>'が含まれていないもの）
        parent_categories = []
        for cat in data:
            if (cat.get('level') == '1' and 
                '>' not in cat.get('name', '') and 
                cat.get('parent_id') == '0'):
                parent_categories.append(cat)
        
        print(f"📊 親カテゴリ数: {len(parent_categories)}")
        print("\n📋 親カテゴリ一覧:")
        print("=" * 60)
        
        for i, cat in enumerate(parent_categories, 1):
            print(f"{i:2d}. ID: {cat['id']:>6} | Name: {cat['name']}")
        
        print(f"\n✅ 合計 {len(parent_categories)} 個の親カテゴリがあります")
        
        return parent_categories
        
    except Exception as e:
        print(f"❌ エラー: {e}")
        return []

if __name__ == "__main__":
    check_parent_categories()

