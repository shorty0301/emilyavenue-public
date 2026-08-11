#!/usr/bin/env python3
"""
Webアプリケーションのルート一覧を確認するスクリプト
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from web_app import app

def check_routes():
    """登録されているルートを確認"""
    print("🔍 登録されているルート一覧")
    print("=" * 50)
    
    routes = []
    for rule in app.url_map.iter_rules():
        routes.append({
            'rule': rule.rule,
            'methods': list(rule.methods),
            'endpoint': rule.endpoint
        })
    
    # トレカカード関連のルートを探す
    treka_routes = [r for r in routes if 'treka' in r['rule']]
    
    print(f"📊 総ルート数: {len(routes)}")
    print(f"🎯 トレカカード関連ルート: {len(treka_routes)}")
    
    if treka_routes:
        print("\n🎯 トレカカード関連ルート:")
        for route in treka_routes:
            print(f"  {route['methods']} {route['rule']} -> {route['endpoint']}")
    else:
        print("\n❌ トレカカード関連ルートが見つかりません")
    
    # 全ルートを表示（デバッグ用）
    print(f"\n📋 全ルート一覧:")
    for route in routes:
        if 'api' in route['rule']:
            print(f"  {route['methods']} {route['rule']} -> {route['endpoint']}")

if __name__ == "__main__":
    check_routes()
