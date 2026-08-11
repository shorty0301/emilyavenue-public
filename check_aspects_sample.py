#!/usr/bin/env python3
"""
サンプルカテゴリでitem specifics取得状況を確認するスクリプト（テスト用）
"""

import json
import time
import csv
from datetime import datetime
from ebay_publisher import EbayPublisher

def check_aspects_sample(sample_size=50):
    """サンプルカテゴリでitem specifics取得状況を確認"""
    try:
        # カテゴリデータを読み込み
        with open('categories.json', 'r', encoding='utf-8') as f:
            categories = json.load(f)
        
        # サンプルを取得（最初のN個）
        sample_categories = categories[:sample_size]
        
        print(f"📊 全カテゴリ数: {len(categories)}")
        print(f"🔍 サンプルサイズ: {len(sample_categories)}")
        print(f"🚀 item specifics取得状況確認を開始します")
        print(f"⏰ 開始時刻: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 80)
        
        # 結果を保存するリスト
        results = []
        publisher = EbayPublisher()
        
        # 統計情報
        stats = {
            'total': len(sample_categories),
            'processed': 0,
            'success': 0,
            'failed': 0,
            'api_success': 0,
            'manual_success': 0,
            'no_aspects': 0,
            'errors': 0
        }
        
        # 各カテゴリを処理
        for i, category in enumerate(sample_categories, 1):
            category_id = category['id']
            category_name = category['name']
            
            print(f"[{i:3d}/{len(sample_categories)}] カテゴリID: {category_id} - {category_name[:60]}{'...' if len(category_name) > 60 else ''}")
            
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
                
                # 結果を即座に表示
                if result.get('success'):
                    if result.get('source') == 'api':
                        print(f"  ✅ API取得成功: {result_data['aspects_count']}個のAspects")
                    elif result.get('source') == 'manual_mapping':
                        print(f"  📋 手動マッピング: {result_data['aspects_count']}個のAspects")
                    elif result.get('source') == 'none':
                        print(f"  ⚪ Aspectsなし")
                else:
                    print(f"  ❌ 失敗: {result.get('error', 'Unknown error')}")
                
                # API制限を避けるための待機
                time.sleep(1)  # 1秒待機
                    
            except Exception as e:
                print(f"  ❌ エラー: {str(e)}")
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
        save_sample_results(results, stats)
        
        return results, stats
        
    except Exception as e:
        print(f"❌ 全体エラー: {e}")
        return [], {}

def save_sample_results(results, stats):
    """サンプル結果をCSVファイルに保存"""
    try:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # CSVファイルに保存
        csv_filename = f"aspects_sample_results_{timestamp}.csv"
        with open(csv_filename, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = [
                'category_id', 'category_name', 'success', 'source', 
                'aspects_count', 'total_aspects', 'required_aspects', 
                'recommended_aspects', 'additional_aspects', 'error_message', 'timestamp'
            ]
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(results)
        
        print(f"\n💾 サンプル結果を保存しました: {csv_filename}")
        
    except Exception as e:
        print(f"❌ 結果保存エラー: {e}")

def print_sample_summary(stats):
    """サンプル結果サマリーを表示"""
    print("\n" + "=" * 80)
    print("🎯 サンプル結果サマリー")
    print("=" * 80)
    print(f"📊 サンプル数: {stats['total']}")
    print(f"✅ 成功: {stats['success']} ({stats['success']/stats['processed']*100:.1f}%)")
    print(f"❌ 失敗: {stats['failed']} ({stats['failed']/stats['processed']*100:.1f}%)")
    print(f"🔄 API取得成功: {stats['api_success']} ({stats['api_success']/stats['processed']*100:.1f}%)")
    print(f"📋 手動マッピング成功: {stats['manual_success']} ({stats['manual_success']/stats['processed']*100:.1f}%)")
    print(f"⚪ Aspectsなし: {stats['no_aspects']} ({stats['no_aspects']/stats['processed']*100:.1f}%)")
    print(f"🚨 エラー: {stats['errors']} ({stats['errors']/stats['processed']*100:.1f}%)")
    print("=" * 80)

if __name__ == "__main__":
    start_time = time.time()
    print("🚀 Item Specifics取得状況確認（サンプル版）を開始します")
    print("⚠️ サンプルサイズ: 50カテゴリ")
    print("⚠️ 実行時間: 約1-2分")
    
    results, stats = check_aspects_sample(50)
    
    if results:
        print_sample_summary(stats)
        print(f"\n⏰ 終了時刻: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        elapsed_time = time.time() - start_time
        print(f"⏱️ 実行時間: {elapsed_time:.1f}秒")
        
        # 失敗したカテゴリの詳細を表示
        failed_categories = [r for r in results if not r['success']]
        if failed_categories:
            print(f"\n❌ 失敗したカテゴリ ({len(failed_categories)}個):")
            for cat in failed_categories[:10]:  # 最初の10個を表示
                print(f"  - ID: {cat['category_id']} | {cat['category_name'][:50]}... | エラー: {cat['error_message']}")
    else:
        print("❌ 処理に失敗しました")

