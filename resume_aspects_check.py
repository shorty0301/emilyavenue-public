#!/usr/bin/env python3
"""
17,000個のAspects確認を途中から再開するスクリプト
"""

import json
import time
import csv
import os
from datetime import datetime
from ebay_publisher import EbayPublisher

def resume_aspects_check():
    """途中から再開"""
    try:
        # カテゴリデータを読み込み
        with open('categories.json', 'r', encoding='utf-8') as f:
            categories = json.load(f)
        
        # 既存の結果ファイルを探す
        result_files = [f for f in os.listdir('.') if f.startswith('aspects_check_results_') and f.endswith('.csv')]
        
        if result_files:
            # 最新の結果ファイルを取得
            latest_file = max(result_files)
            print(f"📁 既存の結果ファイルを発見: {latest_file}")
            
            # 既存の結果を読み込み
            processed_ids = set()
            with open(latest_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    processed_ids.add(row['category_id'])
            
            print(f"✅ 既に処理済み: {len(processed_ids)}個")
            print(f"📊 残り: {len(categories) - len(processed_ids)}個")
            
            # 未処理のカテゴリを取得
            remaining_categories = [cat for cat in categories if cat['id'] not in processed_ids]
            
        else:
            print("📁 既存の結果ファイルが見つかりません。新規開始します。")
            remaining_categories = categories
            processed_ids = set()
        
        if not remaining_categories:
            print("🎉 全てのカテゴリが処理済みです！")
            return
        
        print(f"🚀 残り {len(remaining_categories)}個のカテゴリを処理します")
        print(f"⏰ 開始時刻: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 80)
        
        # 結果を保存するリスト
        results = []
        publisher = EbayPublisher()
        
        # 統計情報
        stats = {
            'total': len(categories),
            'processed': len(processed_ids),
            'remaining': len(remaining_categories),
            'success': 0,
            'failed': 0,
            'api_success': 0,
            'manual_success': 0,
            'no_aspects': 0,
            'errors': 0
        }
        
        # 各カテゴリを処理
        for i, category in enumerate(remaining_categories, 1):
            category_id = category['id']
            category_name = category['name']
            
            print(f"[{i:5d}/{len(remaining_categories)}] カテゴリID: {category_id} - {category_name[:50]}{'...' if len(category_name) > 50 else ''}")
            
            try:
                # item specificsを取得
                result = publisher.get_category_aspects(category_id)
                
                # 結果を記録
                result_data = {
                    'category_id': category_id,
                    'category_name': category_name,
                    'success': result.get('success', False),
                    'source': result.get('source', 'unknown'),
                    'aspects_count': len(result.get('aspects', [])),
                    'total_aspects': result.get('total_aspects', 0),
                    'required_aspects': result.get('required_aspects', 0),
                    'recommended_aspects': result.get('recommended_aspects', 0),
                    'additional_aspects': result.get('additional_aspects', 0),
                    'error_message': result.get('error', ''),
                    'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                }
                
                results.append(result_data)
                stats['processed'] += 1
                
                # 統計を更新
                if result.get('success'):
                    stats['success'] += 1
                    if result.get('source') == 'api':
                        stats['api_success'] += 1
                    elif result.get('source') == 'manual_mapping':
                        stats['manual_success'] += 1
                    elif result.get('source') == 'none':
                        stats['no_aspects'] += 1
                else:
                    stats['failed'] += 1
                    stats['errors'] += 1
                
                # 進捗表示
                if i % 100 == 0:
                    elapsed = time.time() - start_time
                    rate = i / elapsed if elapsed > 0 else 0
                    eta = (len(remaining_categories) - i) / rate if rate > 0 else 0
                    print(f"📊 進捗: {i}/{len(remaining_categories)} ({i/len(remaining_categories)*100:.1f}%) - 速度: {rate:.1f} カテゴリ/秒 - 残り時間: {eta/60:.1f}分")
                    print(f"✅ 成功: {stats['success']} | ❌ 失敗: {stats['failed']} | 🔄 API: {stats['api_success']} | 📋 手動: {stats['manual_success']} | ⚪ なし: {stats['no_aspects']}")
                    print("-" * 80)
                
                # API制限を避けるための待機（100件ごとに少し長めに待機）
                if i % 100 == 0:
                    print("⏳ API制限を避けるため10秒待機中...")
                    time.sleep(10)
                else:
                    time.sleep(0.5)  # 通常の待機時間
                    
            except Exception as e:
                print(f"❌ エラー: {str(e)}")
                stats['errors'] += 1
                stats['failed'] += 1
                
                # エラー結果も記録
                result_data = {
                    'category_id': category_id,
                    'category_name': category_name,
                    'success': False,
                    'source': 'error',
                    'aspects_count': 0,
                    'total_aspects': 0,
                    'required_aspects': 0,
                    'recommended_aspects': 0,
                    'additional_aspects': 0,
                    'error_message': str(e),
                    'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                }
                results.append(result_data)
                stats['processed'] += 1
                
                # エラー時は少し長めに待機
                time.sleep(2)
        
        # 結果を保存
        save_resume_results(results, stats, latest_file if result_files else None)
        
        return results, stats
        
    except Exception as e:
        print(f"❌ 全体エラー: {e}")
        return [], {}

def save_resume_results(results, stats, existing_file=None):
    """結果をCSVファイルに保存（既存ファイルとマージ）"""
    try:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        if existing_file:
            # 既存ファイルとマージ
            csv_filename = existing_file
            print(f"📝 既存ファイルに追加: {csv_filename}")
        else:
            # 新規ファイル作成
            csv_filename = f"aspects_check_results_{timestamp}.csv"
            print(f"📝 新規ファイル作成: {csv_filename}")
        
        # 既存の結果を読み込み
        existing_results = []
        if existing_file and os.path.exists(existing_file):
            with open(existing_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                existing_results = list(reader)
        
        # 新しい結果を追加
        all_results = existing_results + results
        
        # CSVファイルに保存
        with open(csv_filename, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = [
                'category_id', 'category_name', 'success', 'source', 
                'aspects_count', 'total_aspects', 'required_aspects', 
                'recommended_aspects', 'additional_aspects', 'error_message', 'timestamp'
            ]
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(all_results)
        
        # 統計レポートを保存
        report_filename = f"aspects_check_report_{timestamp}.txt"
        with open(report_filename, 'w', encoding='utf-8') as reportfile:
            reportfile.write("=== Item Specifics取得状況レポート（再開版） ===\n")
            reportfile.write(f"実行日時: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            reportfile.write(f"総カテゴリ数: {stats['total']}\n")
            reportfile.write(f"処理済み: {stats['processed']}\n")
            reportfile.write(f"残り: {stats['remaining']}\n")
            reportfile.write(f"成功: {stats['success']}\n")
            reportfile.write(f"失敗: {stats['failed']}\n")
            reportfile.write(f"API取得成功: {stats['api_success']}\n")
            reportfile.write(f"手動マッピング成功: {stats['manual_success']}\n")
            reportfile.write(f"Aspectsなし: {stats['no_aspects']}\n")
            reportfile.write(f"エラー: {stats['errors']}\n")
            reportfile.write(f"成功率: {stats['success']/stats['processed']*100:.1f}%\n")
            reportfile.write(f"API成功率: {stats['api_success']/stats['processed']*100:.1f}%\n")
            reportfile.write(f"手動マッピング率: {stats['manual_success']/stats['processed']*100:.1f}%\n")
            reportfile.write(f"Aspectsなし率: {stats['no_aspects']/stats['processed']*100:.1f}%\n")
            reportfile.write(f"エラー率: {stats['errors']/stats['processed']*100:.1f}%\n")
        
        print(f"\n💾 結果を保存しました:")
        print(f"📊 CSVファイル: {csv_filename}")
        print(f"📋 レポートファイル: {report_filename}")
        
    except Exception as e:
        print(f"❌ 結果保存エラー: {e}")

def print_resume_summary(stats):
    """再開結果サマリーを表示"""
    print("\n" + "=" * 80)
    print("🎯 再開結果サマリー")
    print("=" * 80)
    print(f"📊 総カテゴリ数: {stats['total']}")
    print(f"✅ 処理済み: {stats['processed']}")
    print(f"⏳ 残り: {stats['remaining']}")
    print(f"🎉 成功: {stats['success']} ({stats['success']/stats['processed']*100:.1f}%)")
    print(f"❌ 失敗: {stats['failed']} ({stats['failed']/stats['processed']*100:.1f}%)")
    print(f"🔄 API取得成功: {stats['api_success']} ({stats['api_success']/stats['processed']*100:.1f}%)")
    print(f"📋 手動マッピング成功: {stats['manual_success']} ({stats['manual_success']/stats['processed']*100:.1f}%)")
    print(f"⚪ Aspectsなし: {stats['no_aspects']} ({stats['no_aspects']/stats['processed']*100:.1f}%)")
    print(f"🚨 エラー: {stats['errors']} ({stats['errors']/stats['processed']*100:.1f}%)")
    print("=" * 80)

if __name__ == "__main__":
    start_time = time.time()
    print("🚀 Item Specifics取得状況確認（再開版）を開始します")
    print("⚠️ 既存の結果ファイルから続行します")
    
    results, stats = resume_aspects_check()
    
    if results:
        print_resume_summary(stats)
        print(f"\n⏰ 終了時刻: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        elapsed_time = time.time() - start_time
        print(f"⏱️ 実行時間: {elapsed_time/3600:.1f}時間")
    else:
        print("❌ 処理に失敗しました")
