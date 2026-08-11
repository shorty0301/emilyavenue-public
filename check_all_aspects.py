#!/usr/bin/env python3
"""
全カテゴリのitem specifics取得状況を確認するスクリプト
API制限を避けるため安全に実行
"""

import json
import time
import csv
from datetime import datetime
from ebay_publisher import EbayPublisher

def check_all_aspects():
    """全カテゴリのitem specifics取得状況を確認"""
    try:
        # カテゴリデータを読み込み
        with open('categories.json', 'r', encoding='utf-8') as f:
            categories = json.load(f)
        
        print(f"📊 全カテゴリ数: {len(categories)}")
        print(f"🚀 item specifics取得状況確認を開始します")
        print(f"⏰ 開始時刻: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 80)
        
        # 結果を保存するリスト
        results = []
        publisher = EbayPublisher()
        
        # 統計情報
        stats = {
            'total': len(categories),
            'processed': 0,
            'success': 0,
            'failed': 0,
            'api_success': 0,
            'manual_success': 0,
            'no_aspects': 0,
            'errors': 0
        }
        
        # 各カテゴリを処理
        for i, category in enumerate(categories, 1):
            category_id = category['id']
            category_name = category['name']
            
            print(f"[{i:5d}/{len(categories)}] カテゴリID: {category_id} - {category_name[:50]}{'...' if len(category_name) > 50 else ''}")
            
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
                    eta = (len(categories) - i) / rate if rate > 0 else 0
                    print(f"📊 進捗: {i}/{len(categories)} ({i/len(categories)*100:.1f}%) - 速度: {rate:.1f} カテゴリ/秒 - 残り時間: {eta/60:.1f}分")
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
        
        # 最終結果を保存
        save_results(results, stats)
        
        return results, stats
        
    except Exception as e:
        print(f"❌ 全体エラー: {e}")
        return [], {}

def save_results(results, stats):
    """結果をCSVファイルに保存"""
    try:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # CSVファイルに保存
        csv_filename = f"aspects_check_results_{timestamp}.csv"
        with open(csv_filename, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = [
                'category_id', 'category_name', 'success', 'source', 
                'aspects_count', 'total_aspects', 'required_aspects', 
                'recommended_aspects', 'additional_aspects', 'error_message', 'timestamp'
            ]
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(results)
        
        # 統計レポートを保存
        report_filename = f"aspects_check_report_{timestamp}.txt"
        with open(report_filename, 'w', encoding='utf-8') as reportfile:
            reportfile.write("=== Item Specifics取得状況レポート ===\n")
            reportfile.write(f"実行日時: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            reportfile.write(f"総カテゴリ数: {stats['total']}\n")
            reportfile.write(f"処理済み: {stats['processed']}\n")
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

def print_final_summary(stats):
    """最終サマリーを表示"""
    print("\n" + "=" * 80)
    print("🎯 最終結果サマリー")
    print("=" * 80)
    print(f"📊 総カテゴリ数: {stats['total']}")
    print(f"✅ 処理済み: {stats['processed']}")
    print(f"🎉 成功: {stats['success']} ({stats['success']/stats['processed']*100:.1f}%)")
    print(f"❌ 失敗: {stats['failed']} ({stats['failed']/stats['processed']*100:.1f}%)")
    print(f"🔄 API取得成功: {stats['api_success']} ({stats['api_success']/stats['processed']*100:.1f}%)")
    print(f"📋 手動マッピング成功: {stats['manual_success']} ({stats['manual_success']/stats['processed']*100:.1f}%)")
    print(f"⚪ Aspectsなし: {stats['no_aspects']} ({stats['no_aspects']/stats['processed']*100:.1f}%)")
    print(f"🚨 エラー: {stats['errors']} ({stats['errors']/stats['processed']*100:.1f}%)")
    print("=" * 80)

if __name__ == "__main__":
    start_time = time.time()
    print("🚀 Item Specifics取得状況確認を開始します")
    print("⚠️ この処理には時間がかかります（約2-3時間）")
    print("⚠️ API制限を避けるため適切な待機時間を設けています")
    
    # 確認
    response = input("\n続行しますか？ (y/N): ")
    if response.lower() != 'y':
        print("❌ 処理をキャンセルしました")
        exit()
    
    results, stats = check_all_aspects()
    
    if results:
        print_final_summary(stats)
        print(f"\n⏰ 終了時刻: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        elapsed_time = time.time() - start_time
        print(f"⏱️ 総実行時間: {elapsed_time/3600:.1f}時間")
    else:
        print("❌ 処理に失敗しました")

