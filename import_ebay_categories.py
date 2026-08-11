#!/usr/bin/env python3
"""
GoogleスプレッドシートからeBayカテゴリーデータを取得して登録するスクリプト
"""

import requests
import json
import csv
from io import StringIO
from app.category_manager import CategoryManager

def get_google_sheet_data(sheet_id, gid):
    """Googleスプレッドシートからデータを取得"""
    try:
        # CSV形式でエクスポート
        url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv&gid={gid}"
        response = requests.get(url)
        response.raise_for_status()
        
        # CSVデータを解析
        csv_data = StringIO(response.text)
        reader = csv.reader(csv_data)
        
        # データ行を取得（ヘッダー行なし）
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
        if not row or len(row) < 2:  # 空行をスキップ
            continue
            
        try:
            # A列: カテゴリー名、B列: カテゴリーID
            category_name = str(row[0]).strip() if len(row) > 0 else ""
            category_id = str(row[1]).strip() if len(row) > 1 else ""
            
            # 有効なデータかチェック
            if category_id and category_name and category_id != "ID" and category_name != "Name":
                # 階層レベルを推定（カテゴリー名の構造から）
                level = "1"  # デフォルト
                parent_id = "0"  # デフォルト
                
                # カテゴリー名から階層を推定
                if " > " in category_name:
                    parts = category_name.split(" > ")
                    if len(parts) == 2:
                        level = "2"
                    elif len(parts) >= 3:
                        level = "3"
                
                category = {
                    "id": category_id,
                    "name": category_name,
                    "parent_id": parent_id,
                    "level": level
                }
                
                categories.append(category)
                
                if i < 10:  # 最初の10件を表示
                    print(f"カテゴリー: {category}")
                    
        except Exception as e:
            print(f"行 {i+1} の解析エラー: {e}, データ: {row}")
            continue
    
    return categories

def main():
    print("🚀 GoogleスプレッドシートからeBayカテゴリーを取得中...")
    
    # スプレッドシートIDとGID
    sheet_id = "130MXFAtpSFxxh7FWk8mRWAHAZ8xMA5LVjvV8Hmu7IJo"
    gid = "824648859"
    
    # データを取得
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
    
    # カテゴリーマネージャーに登録
    try:
        manager = CategoryManager()
        
        # 既存のサンプルカテゴリーを削除
        print("🗑️ 既存のサンプルカテゴリーを削除中...")
        manager.categories = []
        manager.save_categories([])
        
        # 新しいカテゴリーを追加
        print("➕ 新しいeBayカテゴリーを登録中...")
        success_count = 0
        error_count = 0
        
        for category in categories:
            try:
                if manager.add_category(category):
                    success_count += 1
                else:
                    error_count += 1
            except Exception as e:
                print(f"カテゴリー登録エラー: {e}")
                error_count += 1
        
        print(f"\n✅ 登録完了!")
        print(f"  成功: {success_count}件")
        print(f"  エラー: {error_count}件")
        print(f"  合計: {len(categories)}件")
        
        # 最終的なカテゴリー数を確認
        final_count = len(manager.get_all_categories())
        print(f"📁 データベース内の総カテゴリー数: {final_count}")
        
    except Exception as e:
        print(f"❌ カテゴリー登録エラー: {e}")

if __name__ == "__main__":
    main()
