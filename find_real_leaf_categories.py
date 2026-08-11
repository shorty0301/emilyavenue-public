#!/usr/bin/env python3
"""
実際の末端カテゴリを特定するスクリプト
"""

import json

def find_real_leaf_categories():
    """実際の末端カテゴリを特定"""
    try:
        with open('categories.json', 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        print(f"📊 全カテゴリ数: {len(data)}")
        
        # 階層レベル別にカテゴリを分類
        level_stats = {}
        for cat in data:
            level = cat.get('level', '1')
            if level not in level_stats:
                level_stats[level] = []
            level_stats[level].append(cat)
        
        print(f"\n📊 階層レベル別統計:")
        for level in sorted(level_stats.keys()):
            count = len(level_stats[level])
            print(f"  レベル {level}: {count} カテゴリ")
        
        # 最も深い階層のカテゴリを探す
        max_level = max(level_stats.keys(), key=int)
        deepest_categories = level_stats[max_level]
        
        print(f"\n🔍 最も深い階層（レベル {max_level}）のカテゴリ（最初の10個）:")
        print("=" * 100)
        
        for i, cat in enumerate(deepest_categories[:10], 1):
            print(f"{i:2d}. ID: {cat['id']:>6} | Name: {cat['name']}")
        
        # 階層が深いカテゴリを探す（'>'の数が多いもの）
        deep_hierarchy_categories = []
        for cat in data:
            name = cat.get('name', '')
            if '>' in name:
                depth = name.count('>')
                deep_hierarchy_categories.append((depth, cat))
        
        # 深さ順にソート
        deep_hierarchy_categories.sort(key=lambda x: x[0], reverse=True)
        
        print(f"\n🔍 最も深い階層のカテゴリ（'>'の数が多い順、最初の10個）:")
        print("=" * 100)
        
        for i, (depth, cat) in enumerate(deep_hierarchy_categories[:10], 1):
            print(f"{i:2d}. ID: {cat['id']:>6} | 深さ: {depth} | Name: {cat['name']}")
        
        return deep_hierarchy_categories[:5]  # 最初の5個を返す
        
    except Exception as e:
        print(f"❌ エラー: {e}")
        return []

if __name__ == "__main__":
    find_real_leaf_categories()

