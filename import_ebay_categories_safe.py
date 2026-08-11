#!/usr/bin/env python3
"""
安全にeBayカテゴリーデータを処理するスクリプト
小さなバッチで処理して、エラーを防ぎます
"""

import requests
import json
import csv
from io import StringIO
from app.category_manager import CategoryManager

def get_google_sheet_data(sheet_id, gid):
    """Googleスプレッドシートからデータを取得"""
    try:
        url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv&gid={gid}"
        response = requests.get(url)
        response.raise_for_status()
        
        csv_data = StringIO(response.text)
        reader = csv.reader(csv_data)
        rows = list(reader)
        print(f"データ行数: {len(rows)}")
        
        return rows
        
    except Exception as e:
        print(f"スプレッドシート取得エラー: {e}")
        return None

def parse_ebay_categories(rows):
    """eBayカテゴリーデータを解析"""
    categories = []
    
    for i, row in enumerate(rows):
        if not row or len(row) < 2:
            continue
            
        try:
            category_name = str(row[0]).strip()
            category_id = str(row[1]).strip()
            
            if category_id and category_name:
                # 階層レベルを推定
                if " > " in category_name:
                    parts = category_name.split(" > ")
                    if len(parts) == 2:
                        level = "2"
                    elif len(parts) >= 3:
                        level = "3"
                    else:
                        level = "1"
                else:
                    level = "1"
                
                category = {
                    "id": category_id,
                    "name": category_name,
                    "parent_id": "0",
                    "level": level
                }
                
                categories.append(category)
                
                if i < 10:
                    print(f"カテゴリー: {category}")
                    
        except Exception as e:
            print(f"行 {i+1} の解析エラー: {e}")
            continue
    
    return categories

def save_categories_batch(categories, batch_size=1000):
    """カテゴリーを小さなバッチで保存"""
    try:
        # バッチごとに保存
        for i in range(0, len(categories), batch_size):
            batch = categories[i:i+batch_size]
            batch_num = (i // batch_size) + 1
            total_batches = (len(categories) + batch_size - 1) // batch_size
            
            print(f"📦 バッチ {batch_num}/{total_batches} を処理中... ({len(batch)}件)")
            
            # 一時ファイルに保存
            temp_file = f"categories_batch_{batch_num}.json"
            with open(temp_file, 'w', encoding='utf-8') as f:
                json.dump(batch, f, ensure_ascii=False, indent=2)
            
            print(f"  ✅ バッチ {batch_num} を {temp_file} に保存")
        
        # 全データを統合
        print("🔄 全データを統合中...")
        all_categories = []
        for batch_num in range(1, total_batches + 1):
            temp_file = f"categories_batch_{batch_num}.json"
            with open(temp_file, 'r', encoding='utf-8') as f:
                batch_data = json.load(f)
                all_categories.extend(batch_data)
        
        # 最終ファイルに保存
        with open("categories.json", 'w', encoding='utf-8') as f:
            json.dump(all_categories, f, ensure_ascii=False, indent=2)
        
        print(f"✅ 全 {len(all_categories)} 件のカテゴリーを categories.json に保存")
        
        # 一時ファイルを削除
        for batch_num in range(1, total_batches + 1):
            temp_file = f"categories_batch_{batch_num}.json"
            try:
                import os
                os.remove(temp_file)
            except:
                pass
        
        return True
        
    except Exception as e:
        print(f"❌ 保存エラー: {e}")
        return False

def main():
    print("🚀 安全にeBayカテゴリーを処理中...")
    
    # スプレッドシートからデータを取得
    sheet_id = "130MXFAtpSFxxh7FWk8mRWAHAZ8xMA5LVjvV8Hmu7IJo"
    gid = "824648859"
    
    rows = get_google_sheet_data(sheet_id, gid)
    if not rows:
        print("❌ データの取得に失敗しました")
        return
    
    # カテゴリーデータを解析
    categories = parse_ebay_categories(rows)
    if not categories:
        print("❌ カテゴリーデータの解析に失敗しました")
        return
    
    print(f"\n📊 解析されたカテゴリー数: {len(categories)}")
    
    # 安全に保存
    if save_categories_batch(categories, batch_size=1000):
        print("\n🎉 カテゴリー処理が完了しました！")
        
        # カテゴリーマネージャーで確認
        try:
            manager = CategoryManager()
            final_count = len(manager.get_all_categories())
            print(f"📁 データベース内の総カテゴリー数: {final_count}")
        except Exception as e:
            print(f"⚠️ カテゴリーマネージャー確認エラー: {e}")
    else:
        print("\n❌ カテゴリー処理に失敗しました")

if __name__ == "__main__":
    main()
