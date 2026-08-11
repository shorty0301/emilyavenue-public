#!/usr/bin/env python3
"""
eBay自動出品システム - Webアプリケーション
"""

from flask import Flask, render_template, request, jsonify, redirect, session
import os
import sys
import time
import hashlib
import sqlite3
import json
from datetime import datetime, timedelta
from dotenv import load_dotenv
# import openai  # 一時的にコメントアウト

# プロジェクトルートをパスに追加
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# 環境変数を読み込み
load_dotenv()

# トレカカード管理クラスをインポート
try:
    # AWS環境の場合はPostgreSQL対応マネージャーを使用
    if os.getenv('RDS_HOST') and os.getenv('DB_USERNAME'):
        from treka_cards_manager_aws import TrekaCardsManagerAWS as TrekaCardsManager
        print("✅ AWS PostgreSQL対応トレカカードマネージャーを使用")
    else:
        from treka_cards_manager import TrekaCardsManager
        print("✅ ローカルSQLite対応トレカカードマネージャーを使用")
except ImportError as e:
    print(f"⚠️ トレカカードマネージャーの読み込みエラー: {e}")
    from treka_cards_manager import TrekaCardsManager

def delete_uploaded_images(image_urls):
    """アップロードされた画像を削除"""
    import os
    import re
    
    for image_url in image_urls:
        try:
            # URLからファイル名を抽出
            if 'uploads/' in image_url:
                filename = image_url.split('uploads/')[-1]
                filepath = os.path.join('uploads', filename)
                
                # ファイルが存在する場合は削除
                if os.path.exists(filepath):
                    os.remove(filepath)
                    print(f"🗑️ 画像を削除しました: {filename}")
                else:
                    print(f"⚠️ ファイルが見つかりません: {filename}")
        except Exception as e:
            print(f"❌ 画像削除エラー: {e}")

# eBay出品管理・在庫自動追加システムをインポート
from ebay_listing_manager import EbayListingManager
from ebay_sales_api import ebay_sales_api

# データベース管理クラスをインポート
try:
    from database_manager import DatabaseManager
    db_manager = DatabaseManager()
    print("✅ DatabaseManager 読み込み成功")
except ImportError as e:
    print(f"⚠️ DatabaseManager 読み込みエラー: {e}")
    db_manager = None

# カレンダーイベント管理（SQLite使用）
try:
    from calendar_sqlite_manager import CalendarSQLiteManager
    calendar_manager = CalendarSQLiteManager()
    print("✅ CalendarSQLiteManager 読み込み成功")
except ImportError as e:
    print(f"⚠️ CalendarSQLiteManager 読み込みエラー: {e}")
    calendar_manager = None

# SQLite売上データ管理クラスをインポート
try:
    from sqlite_sales_manager import SQLiteSalesManager
    sqlite_sales_manager = SQLiteSalesManager()
    print("✅ SQLiteSalesManager 読み込み成功")
except ImportError as e:
    print(f"⚠️ SQLiteSalesManager 読み込みエラー: {e}")
    sqlite_sales_manager = None

# キャッシュシステム
class SearchCache:
    def __init__(self, cache_file='search_cache.json'):
        self.cache_file = cache_file
        self.cache = self.load_cache()
    
    def load_cache(self):
        """キャッシュファイルを読み込み"""
        try:
            if os.path.exists(self.cache_file):
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            print(f"キャッシュ読み込みエラー: {e}")
        return {}
    
    def save_cache(self):
        """キャッシュファイルを保存"""
        try:
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump(self.cache, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"キャッシュ保存エラー: {e}")
    
    def get_cache_key(self, keyword):
        """検索キーワードからキャッシュキーを生成"""
        return hashlib.md5(keyword.lower().strip().encode()).hexdigest()
    
    def get(self, keyword):
        """キャッシュから検索結果を取得"""
        cache_key = self.get_cache_key(keyword)
        if cache_key in self.cache:
            cache_data = self.cache[cache_key]
            # 24時間以内のキャッシュかチェック
            cache_time = datetime.fromisoformat(cache_data['timestamp'])
            if datetime.now() - cache_time < timedelta(hours=24):
                return cache_data['data']
            else:
                # 古いキャッシュを削除
                del self.cache[cache_key]
                self.save_cache()
        return None
    
    def set(self, keyword, data):
        """検索結果をキャッシュに保存"""
        cache_key = self.get_cache_key(keyword)
        self.cache[cache_key] = {
            'timestamp': datetime.now().isoformat(),
            'data': data
        }
        self.save_cache()

# グローバルキャッシュインスタンス
search_cache = SearchCache()

# OpenAI APIキーを設定
# openai.api_key = os.getenv('OPENAI_API_KEY')  # 一時的にコメントアウト

# 必要なモジュールをインポート
ebay_client = None
listing_manager = None
ebay_listing_manager = EbayListingManager()  # eBay出品管理・在庫自動追加システム
image_extractor = None
translator = None
scraper = None
category_manager = None

try:
    from app.image_extractor import ImageExtractor
    image_extractor = ImageExtractor()
    print("✅ ImageExtractor 読み込み成功")
except ImportError as e:
    print(f"⚠️ ImageExtractor 読み込みエラー: {e}")

try:
    from app.translator import Translator
    translator = Translator()
    print("✅ Translator 読み込み成功")
except ImportError as e:
    print(f"⚠️ Translator 読み込みエラー: {e}")

try:
    from multi_site_scraper import FastScraper
    scraper = FastScraper()
    print("✅ FastScraper 読み込み成功")
except ImportError as e:
    print(f"⚠️ FastScraper 読み込みエラー: {e}")

try:
    from app.category_manager import CategoryManager
    category_manager = CategoryManager()
    print("✅ CategoryManager 読み込み成功")
except ImportError as e:
    print(f"⚠️ CategoryManager 読み込みエラー: {e}")

# eBay API設定を読み込み
ebay_client_id = os.getenv('EBAY_CLIENT_ID')
ebay_client_secret = os.getenv('EBAY_CLIENT_SECRET')
ebay_refresh_token = os.getenv('EBAY_REFRESH_TOKEN')
ebay_env = os.getenv('EBAY_ENV', 'PRODUCTION')

# eBay Aspects Managerの設定
try:
    from ebay_api_config import ebay_aspects_manager
    
    if ebay_client_id:
        # eBayアプリIDを設定（Client IDを使用）
        ebay_aspects_manager.set_app_id(ebay_client_id)
        print(f"✅ eBay API設定完了 - Client ID: {ebay_client_id[:20]}...")
        print(f"✅ eBay環境: {ebay_env}")
    else:
        print("⚠️ eBay Client IDが設定されていません")
        
except ImportError as e:
    print(f"⚠️ eBay Aspects Manager読み込みエラー: {e}")

# eBayクライアントは後で動的に作成
print("ℹ️ eBayクライアントは接続時に動的に作成されます")

app = Flask(__name__)
app.config['TEMPLATES_AUTO_RELOAD'] = True
app.jinja_env.auto_reload = True
app.secret_key = os.getenv('SECRET_KEY', 'your-secret-key-here')  # セッション用の秘密鍵
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=1)  # セッション有効期限を1時間に設定

# uploadsディレクトリへの静的ファイルアクセスを有効化
from flask import send_from_directory

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    """アップロードされたファイルを提供"""
    try:
        filepath = os.path.join('uploads', filename)
        
        # ファイルの存在確認
        if not os.path.exists(filepath):
            print(f"❌ ファイルが見つかりません: {filename}")
            return "File not found", 404
        
        # ファイルサイズ確認
        file_size = os.path.getsize(filepath)
        if file_size == 0:
            print(f"❌ ファイルサイズが0です: {filename}")
            return "File is empty", 404
        
        print(f"✅ ファイル配信中: {filename} ({file_size} bytes)")
        return send_from_directory('uploads', filename)
        
    except Exception as e:
        print(f"❌ ファイル配信エラー: {filename} - {str(e)}")
        return f"Error serving file: {str(e)}", 500

# 認証機能
def require_auth(f):
    """認証が必要なページのデコレータ"""
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('authenticated'):
            return redirect('/login')
        
        # セッションの最終アクセス時間をチェック
        last_activity = session.get('last_activity')
        if last_activity:
            # 1時間（3600秒）経過しているかチェック
            if time.time() - last_activity > 3600:
                session.clear()  # セッションをクリア
                return redirect('/login')
        
        # アクティビティ時間を更新
        session['last_activity'] = time.time()
        session.permanent = True  # セッションを永続化
        
        return f(*args, **kwargs)
    return decorated_function

@app.route('/login', methods=['GET', 'POST'])
def login():
    """ログインページ"""
    if request.method == 'POST':
        password = request.form.get('password')
        admin_password = os.getenv('ADMIN_PASSWORD', 'jensen0301')
        
        if password == admin_password:
            session['authenticated'] = True
            session['last_activity'] = time.time()  # ログイン時のアクティビティ時間を記録
            session.permanent = True  # セッションを永続化
            return redirect('/')
        else:
            return render_template('login.html', error='パスワードが正しくありません')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    """ログアウト"""
    session.pop('authenticated', None)
    return redirect('/login')

@app.route('/')
@require_auth
def index():
    """メインページ - リンク集にリダイレクト"""
    return redirect('/news')

@app.route('/favicon.ico')
def favicon():
    """favicon.icoを提供（404エラー回避）"""
    return '', 204  # No Content

@app.route('/calendar')
@require_auth
def calendar():
    """カレンダーページ"""
    return render_template('calendar.html')

# カレンダーイベント関連のAPIエンドポイント
@app.route('/api/calendar/events', methods=['GET'])
def get_calendar_events():
    """カレンダーイベントを取得"""
    try:
        if not calendar_manager:
            return jsonify({'error': 'データベース接続が利用できません'}), 500
        
        # 日付範囲を取得（オプション）
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        # データベースからイベントを取得
        events = calendar_manager.get_events(start_date, end_date)
        
        return jsonify(events)
        
    except Exception as e:
        print(f"❌ カレンダーイベント取得エラー: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/calendar/events', methods=['POST'])
def save_calendar_event():
    """カレンダーイベントを保存"""
    try:
        if not calendar_manager:
            return jsonify({'error': 'データベース接続が利用できません'}), 500
        
        data = request.get_json()
        event_date = data.get('date')
        event_time = data.get('time')
        title = data.get('title')
        url = data.get('url', '')
        
        if not all([event_date, event_time, title]):
            return jsonify({'error': '必須フィールドが不足しています'}), 400
        
        # イベントをデータベースに保存
        event_id = calendar_manager.add_event(event_date, event_time, title, url)
        
        return jsonify({
            'success': True,
            'id': event_id,
            'message': 'イベントが正常に保存されました'
        })
        
    except Exception as e:
        print(f"❌ カレンダーイベント保存エラー: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/calendar/events/<int:event_id>', methods=['PUT'])
def update_calendar_event(event_id):
    """カレンダーイベントを更新"""
    try:
        if not calendar_manager:
            return jsonify({'error': 'カレンダー管理システムが利用できません'}), 500
        
        data = request.get_json()
        event_date = data.get('date')
        event_time = data.get('time')
        title = data.get('title')
        url = data.get('url', '')
        
        if not all([event_date, event_time, title]):
            return jsonify({'error': '必須フィールドが不足しています'}), 400
        
        # イベントを更新
        calendar_manager.update_event(event_id, event_date, event_time, title, url)
        
        return jsonify({
            'success': True,
            'message': 'イベントが正常に更新されました'
        })
        
    except Exception as e:
        print(f"❌ カレンダーイベント更新エラー: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/calendar/events/<int:event_id>', methods=['DELETE'])
def delete_calendar_event(event_id):
    """カレンダーイベントを削除"""
    try:
        if not calendar_manager:
            return jsonify({'error': 'データベース接続が利用できません'}), 500
        
        # イベントを削除
        calendar_manager.delete_event(event_id)
        
        return jsonify({
            'success': True,
            'message': 'イベントが正常に削除されました'
        })
        
    except Exception as e:
        print(f"❌ カレンダーイベント削除エラー: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/news')
@require_auth
def news():
    """ニュースページ"""
    return render_template('news.html')

@app.route('/sites')
@require_auth
def sites():
    """サイト集ページ"""
    return render_template('sites.html')

@app.route('/bulk_search')
@require_auth
def bulk_search():
    """一括検索ページ"""
    return render_template('bulk_search.html')

@app.route('/listing')
@require_auth
def listing():
    """eBay出品ページ"""
    return render_template('listing.html')

@app.route('/ebay_treka')
@require_auth
def ebay_treka():
    """eBayトレカページ"""
    return render_template('ebay_treka.html')

@app.route('/bulk_listing')
@require_auth
def bulk_listing():
    """eBay一括出品ページ"""
    return render_template('bulk_listing.html')

@app.route('/inventory')
@require_auth
def inventory():
    """在庫管理ページ"""
    return render_template('inventory.html')

@app.route('/health')
def health_check():
    """ヘルスチェックエンドポイント"""
    try:
        # テンプレートファイルの存在確認
        import os
        template_files = [
            'templates/index.html',
            'templates/sales.html',
            'templates/inventory.html',
            'templates/listing.html'
        ]
        
        missing_files = []
        for template_file in template_files:
            if not os.path.exists(template_file):
                missing_files.append(template_file)
        
        return jsonify({
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'template_files': {
                'all_exist': len(missing_files) == 0,
                'missing': missing_files
            },
            'routes': [
                '/', '/sales', '/inventory', '/listing', 
                '/bulk_search', '/api/sales-data'
            ]
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500

@app.route('/sales')
@require_auth
def sales():
    """売上管理ページ"""
    try:
        return render_template('sales.html')
    except Exception as e:
        print(f"❌ 売上管理ページ読み込みエラー: {e}")
        return f"売上管理ページの読み込みに失敗しました: {e}", 500

@app.route('/api/sales-data')
def api_sales_data():
    """eBay売上データ取得API"""
    try:
        # パラメータを取得
        days = request.args.get('days', 90, type=int)
        
        # eBay APIから売上データを取得
        summary = ebay_sales_api.get_sales_summary(days=days)
        
        return jsonify({
            'success': True,
            'data': summary
        })
        
    except Exception as e:
        print(f"❌ 売上データ取得エラー: {e}")
        return jsonify({
            'success': False,
            'error': str(e),
            'data': {
                'total_sales': 0,
                'total_profit': 0,
                'total_orders': 0,
                'avg_order_value': 0,
                'sales_data': []
            }
        }), 500

@app.route('/api/sales-data-from-db')
def api_sales_data_from_db():
    """データベースから売上データを取得"""
    try:
        print("🔍 API: 売上データ取得リクエスト受信")
        
        # SQLiteから売上データを取得
        if sqlite_sales_manager:
            sales_data = sqlite_sales_manager.get_sales_data()
            sales_stats = sqlite_sales_manager.get_sales_statistics()
        else:
            print("⚠️ SQLiteSalesManagerが利用できません")
            return jsonify({
                'success': False,
                'error': 'SQLiteSalesManagerが利用できません',
                'data': {
                    'total_sales': 0,
                    'total_profit': 0,
                    'total_orders': 0,
                    'avg_order_value': 0,
                    'sales_data': []
                }
            }), 500
        
        # データを整形
        formatted_data = []
        for row in sales_data:
            formatted_data.append({
                'id': row['id'],
                'date': row['date'],
                'product': row['product'],
                'sales': float(row['sales']) if row['sales'] else 0,
                'cost': float(row['cost']) if row['cost'] else 0,
                'shipping': float(row['shipping']) if row['shipping'] else 0,
                'profit': float(row['profit']) if row['profit'] else 0,
                'profit_rate': float(row['profit_rate']) if row['profit_rate'] else 0,
                'order_id': row['order_id'],
                'quantity': row['quantity'],
                'ebay_fee': float(row['ebay_fee']) if row['ebay_fee'] else 0,
                'paypal_fee': float(row['paypal_fee']) if row['paypal_fee'] else 0
            })
        
        print(f"📊 API: {len(formatted_data)}件の売上データを取得")
        
        # サマリー計算
        total_sales = sales_stats.get('total_sales', 0)
        total_profit = sales_stats.get('total_profit', 0)
        total_orders = sales_stats.get('total_orders', 0)
        avg_order_value = sales_stats.get('avg_order_value', 0)
        
        return jsonify({
            'success': True,
            'data': {
                'total_sales': float(total_sales) if total_sales else 0,
                'total_profit': float(total_profit) if total_profit else 0,
                'total_orders': int(total_orders) if total_orders else 0,
                'avg_order_value': float(avg_order_value) if avg_order_value else 0,
                'sales_data': formatted_data
            }
        })
        
    except Exception as e:
        print(f"❌ データベースから売上データ取得エラー: {e}")
        return jsonify({
            'success': False,
            'error': str(e),
            'data': {
                'total_sales': 0,
                'total_profit': 0,
                'total_orders': 0,
                'avg_order_value': 0,
                'sales_data': []
            }
        }), 500

@app.route('/api/sync-sales-data', methods=['POST'])
def sync_sales_data():
    """売上データをデータベースに同期"""
    try:
        data = request.get_json()
        sales_data = data.get('sales_data', [])
        
        if not sales_data:
            return jsonify({
                'success': False,
                'error': '売上データがありません'
            }), 400
        
        # SQLiteデータベースに売上データを保存
        if sqlite_sales_manager:
            if sqlite_sales_manager.update_sales_data(sales_data):
                print(f"✅ {len(sales_data)}件の売上データを同期しました")
                return jsonify({
                    'success': True,
                    'message': f'{len(sales_data)}件の売上データを同期しました'
                })
            else:
                return jsonify({
                    'success': False,
                    'error': 'データベースへの保存に失敗しました'
                }), 500
        else:
            return jsonify({
                'success': False,
                'error': 'SQLiteSalesManagerが利用できません'
            }), 500
        
    except Exception as e:
        print(f"❌ 売上データ同期エラー: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/shipping')
def shipping():
    """送料一覧ページ"""
    return render_template('shipping.html')

@app.route('/cpass_economy')
def cpass_economy():
    """CPASS ECONOMY送料一覧ページ"""
    return render_template('cpass_economy.html')

@app.route('/cpass_dhl')
def cpass_dhl():
    """CPASS DHL送料一覧ページ"""
    return render_template('cpass_dhl.html')

@app.route('/cpass_fedex')
def cpass_fedex():
    """CPASS FedEx送料一覧ページ"""
    return render_template('cpass_fedex.html')

@app.route('/cpass_ficp')
def cpass_ficp():
    """CPASS FICP送料一覧ページ"""
    return render_template('cpass_ficp.html')

@app.route('/cpass_ip')
def cpass_ip():
    """CPASS IP送料一覧ページ"""
    return render_template('cpass_ip.html')

@app.route('/elogi_dhl')
def elogi_dhl():
    """ELOGI DHL送料一覧ページ"""
    return render_template('elogi_dhl.html')

@app.route('/elogi_fedex_ficp')
def elogi_fedex_ficp():
    """ELOGI FedEx FICP送料一覧ページ"""
    return render_template('elogi_fedex_ficp.html')

@app.route('/elogi_fedex_ip')
def elogi_fedex_ip():
    """ELOGI FedEx IP送料一覧ページ"""
    return render_template('elogi_fedex_ip.html')

@app.route('/elogi_fedex_ie')
def elogi_fedex_ie():
    """ELOGI FedEx IE送料一覧ページ"""
    return render_template('elogi_fedex_ie.html')

@app.route('/elogi_ups')
def elogi_ups():
    """ELOGI UPS送料一覧ページ"""
    return render_template('elogi_ups.html')

@app.route('/api/test_ebay_connection', methods=['POST'])
def test_ebay_connection():
    """eBay接続テスト - 設定チェック版"""
    try:
        data = request.get_json()
        client_id = data.get('client_id')
        client_secret = data.get('client_secret')
        refresh_token = data.get('refresh_token')
        environment = data.get('environment', 'SANDBOX')
        
        if not all([client_id, client_secret, refresh_token]):
            return jsonify({
                'success': False,
                'message': '必要な設定が不足しています'
            }), 400
        
        # 設定の妥当性チェックのみ
        if (len(client_id) > 0 and len(client_secret) > 0 and len(refresh_token) > 0):
            return jsonify({
                'success': True,
                'message': '設定が正しく入力されています（eBayクライアントは未実装）',
                'config_valid': True,
                'note': 'eBayクライアントモジュールは現在実装中です'
            })
        else:
            return jsonify({
                'success': False,
                'message': '設定が不完全です'
            }), 400
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'設定チェックエラー: {str(e)}'
        }), 400

@app.route('/api/fetch_product_info', methods=['POST'])
def fetch_product_info():
    """商品情報取得"""
    try:
        data = request.get_json()
        url = data.get('url')
        
        if not url:
            return jsonify({'success': False, 'message': 'URLが入力されていません'}), 400
        
        if not scraper:
            return jsonify({'success': False, 'message': 'スクレイパーが利用できません'}), 500
        
        print(f"商品情報取得開始: {url}")
        
        # スクレイパーで商品情報取得
        result = scraper.get_product_info(url)
        
        print(f"スクレイパー結果: {result}")
        
        if result.get('error'):
            print(f"エラー発生: {result['error']}")
            return jsonify({'success': False, 'message': result['error']}), 400
        
        # 画像情報のデバッグ出力
        if 'images' in result:
            print(f"抽出された画像数: {len(result['images'])}")
            for i, img in enumerate(result['images']):
                print(f"  画像{i+1}: {img}")
        else:
            print("画像データが見つかりません")
        
        return jsonify({
            'success': True,
            'data': result
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

# 古いextract_images関数を削除 - 970行目の新しい関数を使用

@app.route('/api/inventory', methods=['GET'])
def get_inventory_items():
    """在庫管理の商品一覧を取得"""
    try:
        print("🔄 在庫管理API開始...")
        
        # データベースから取得
        from inventory_database import InventoryDatabase
        db = InventoryDatabase()
        products = db.get_all_products()
        
        print(f"📊 データベースから{len(products)}件の商品を取得")
        
        # フロントエンド用の形式に変換
        formatted_products = []
        for i, product in enumerate(products):
            try:
                print(f"🔄 商品{i+1}を変換中: {product}")
                
                # 価格の安全な変換
                current_price = product['current_price']
                if current_price and current_price != '':
                    try:
                        price_value = float(current_price)
                        price_str = f"¥{price_value:,.0f}"
                    except (ValueError, TypeError):
                        price_str = '価格不明'
                else:
                    price_str = '価格不明'
                
                last_price = product['last_price']
                if last_price and last_price != '':
                    try:
                        last_price_value = float(last_price)
                        last_price_str = f"¥{last_price_value:,.0f}"
                    except (ValueError, TypeError):
                        last_price_str = '-'
                else:
                    last_price_str = '-'
                
                formatted_product = {
                    'id': product['id'],
                    'sku': product['sku'] or '',
                    'ebayId': product['ebay_item_id'] or '',
                    'url': product['url'] or '',
                    'price': price_str,
                    'previousPrice': last_price_str,
                    'stock': product['current_stock'] or '在庫不明',
                    'lastUpdate': product['last_check'] or '',
                    'memo': product['note'] or '',
                    'site': product['site'] or 'eBay'
                }
                formatted_products.append(formatted_product)
                print(f"✅ 商品{i+1}変換完了")
                
            except Exception as e:
                print(f"❌ 商品{i+1}変換エラー: {str(e)}")
                print(f"❌ 商品データ: {product}")
                continue
        
        print(f"✅ 在庫管理API完了: {len(formatted_products)}件の商品を返却")
        
        return jsonify({
            'success': True,
            'data': formatted_products
        })
        
    except Exception as e:
        print(f"❌ 在庫管理APIエラー: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/inventory/add', methods=['POST'])
def add_inventory_item():
    """在庫管理に商品を追加"""
    try:
        data = request.get_json()
        
        # 必須フィールドの検証（titleは不要になったので削除）
        if not data.get('url'):
            return jsonify({'success': False, 'error': 'URLが入力されていません'}), 400
        
        # 商品情報を構築
        product_data = {
            'sku': data.get('sku', ''),
            'ebay_id': data.get('ebay_item_id', ''),
            'url': data['url'],
            'site': data.get('site', 'eBay'),
            'price': data.get('price', ''),
            'previous_price': data.get('price', ''),
            'stock': data.get('quantity', '出品中'),
            'memo': data.get('note', ''),
        }
        
        # データベースに追加
        db_product_data = {
            'product_name': '',  # 商品名は空にする
            'sku': data.get('sku', ''),
            'ebay_item_id': data.get('ebay_item_id', ''),
            'url': data['url'],
            'site': data.get('site', 'eBay'),
            'current_price': data.get('price'),
            'current_stock': data.get('quantity', ''),
            'category': '',  # カテゴリは空にする
            'note': data.get('note', '')
        }
        
        from inventory_database import InventoryDatabase
        db = InventoryDatabase()
        product_id = db.add_product(db_product_data)
        
        if product_id > 0:
            return jsonify({
                'success': True,
                'product_id': product_id,
                'message': '商品を在庫管理に追加しました'
            })
        else:
            return jsonify({'success': False, 'error': '商品の追加に失敗しました'}), 500
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/inventory/update', methods=['POST'])
def update_inventory_item():
    """在庫管理の商品情報を更新"""
    try:
        data = request.get_json()
        
        if not data.get('id'):
            return jsonify({'success': False, 'error': '商品IDが指定されていません'}), 400
        
        # データベースを更新
        from inventory_database import InventoryDatabase
        db = InventoryDatabase()
        
        # 更新データを構築
        update_data = {}
        if 'memo' in data:
            update_data['note'] = data['memo']
        if 'price' in data:
            update_data['current_price'] = data['price']
        if 'stock' in data:
            update_data['current_stock'] = data['stock']
        if 'ebay_id' in data:
            update_data['ebay_item_id'] = data['ebay_id']
        if 'url' in data:
            update_data['url'] = data['url']
        
        if not update_data:
            return jsonify({'success': False, 'error': '更新するデータがありません'}), 400
        
        # データベースを更新
        success = db.update_product(data['id'], update_data)
        
        if success:
            return jsonify({
                'success': True,
                'message': '商品情報を更新しました'
            })
        else:
            return jsonify({'success': False, 'error': '商品情報の更新に失敗しました'}), 500
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/inventory/delete', methods=['POST'])
def delete_inventory_item():
    """在庫管理の商品を削除"""
    try:
        data = request.get_json()
        
        if not data.get('id'):
            return jsonify({'success': False, 'error': '商品IDが指定されていません'}), 400
        
        from inventory_database import InventoryDatabase
        db = InventoryDatabase()
        
        # データベースから削除
        success = db.delete_product(data['id'])
        
        if success:
            return jsonify({
                'success': True,
                'message': '商品を削除しました'
            })
        else:
            return jsonify({'success': False, 'error': '商品の削除に失敗しました'}), 500
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/ebay/fetch_my_items', methods=['POST'])
def fetch_my_ebay_items():
    """eBayから自分の出品商品を取得して在庫管理に追加"""
    try:
        print("🔄 eBay出品商品取得API開始...")
        
        from ebay_publisher import EbayPublisher
        publisher = EbayPublisher()
        
        # eBayから自分の出品商品を取得
        print("🔄 eBay出品商品を取得中...")
        my_items = publisher.get_my_items()
        
        print(f"📊 取得結果: {len(my_items) if my_items else 0}件")
        
        if not my_items:
            return jsonify({
                'success': False,
                'error': 'eBay出品商品が見つかりませんでした。eBayに出品商品があるか確認してください。'
            }), 404
        
        print(f"📦 {len(my_items)}件のeBay出品商品を取得しました")
        
        # 在庫管理に追加
        added_count = 0
        skipped_count = 0
        from inventory_database import InventoryDatabase
        db = InventoryDatabase()
        
        for item in my_items:
            try:
                item_id = item.get('item_id', '')
                if not item_id:
                    print(f"⚠️ 商品IDが空のためスキップ")
                    continue
                
                # 既存チェック
                existing = db.get_product_by_ebay_id(item_id)
                if existing:
                    print(f"⏭️ 既存商品をスキップ: {item_id}")
                    skipped_count += 1
                    continue
                
                # 在庫管理に追加
                product_data = {
                    'product_name': '',  # 商品名は空にする
                    'sku': item.get('sku', ''),
                    'ebay_item_id': item_id,
                    'url': f"https://www.ebay.com/itm/{item_id}",
                    'site': 'eBay',
                    'current_price': item.get('current_price'),
                    'last_price': item.get('current_price'),
                    'current_stock': '出品中',
                    'last_check': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'note': f'eBay出品商品 - {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}',
                    'category': ''
                }
                
                product_id = db.add_product(product_data)
                if product_id > 0:
                    added_count += 1
                    print(f"✅ 商品を追加: {item_id}")
                else:
                    print(f"❌ 商品追加失敗: {item_id}")
                
            except Exception as e:
                print(f"❌ 商品追加エラー: {item.get('item_id', 'unknown')} - {str(e)}")
                continue
        
        return jsonify({
            'success': True,
            'message': f'{added_count}件のeBay出品商品を在庫管理に追加しました（{skipped_count}件は既存のためスキップ）',
            'added_count': added_count,
            'skipped_count': skipped_count,
            'total_found': len(my_items)
        })
        
    except Exception as e:
        print(f"❌ eBay出品商品取得エラー: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': f'eBay出品商品取得エラー: {str(e)}'}), 500

@app.route('/api/upload-image', methods=['POST'])
def upload_image():
    """base64画像をアップロードしてURLを返す（S3対応）"""
    try:
        data = request.get_json()
        base64_image = data.get('image')
        
        if not base64_image:
            return jsonify({'error': 'No image provided'}), 400
        
        # base64データをデコード
        import base64
        import io
        
        image_data = base64.b64decode(base64_image.split(',')[1])
        
        # 画像をPILで処理（最小限）
        try:
            from PIL import Image
            img = Image.open(io.BytesIO(image_data))
            
            # 最小サイズのみチェック
            min_size = 500
            
            # eBay Gallery要件: 最小サイズを満たすようにリサイズ（アスペクト比保持）
            if img.width < min_size or img.height < min_size:
                # アスペクト比を保持してリサイズ
                if img.width < img.height:
                    new_width = min_size
                    new_height = int((min_size * img.height) / img.width)
                else:
                    new_height = min_size
                    new_width = int((min_size * img.width) / img.height)
                
                img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
                print(f"✅ 画像をリサイズ（アスペクト比保持）: {img.width} x {img.height}")
            
            # RGBに変換（アルファチャンネルを削除）
            if img.mode in ('RGBA', 'LA'):
                background = Image.new('RGB', img.size, (255, 255, 255))
                if img.mode == 'RGBA':
                    background.paste(img, mask=img.split()[-1])
                else:
                    background.paste(img)
                img = background
            
            # 元の形式で保存
            output = io.BytesIO()
            img.save(output, format='PNG', quality=95, optimize=True)
            image_data = output.getvalue()
            
        except Exception as e:
            print(f"⚠️ 画像処理エラー、元のデータを使用: {e}")
            # エラーの場合は元のデータを使用
        
        # ファイル名を生成
        filename = f"image_{int(time.time())}.png"
        
        # AWS環境の場合はS3に保存
        if os.getenv('AWS_REGION') or os.getenv('S3_BUCKET_NAME'):
            try:
                import boto3
                from botocore.exceptions import ClientError
                
                # S3クライアントを作成
                s3_client = boto3.client('s3')
                bucket_name = os.getenv('S3_BUCKET_NAME', 'ebay-images-bucket')
                
                # S3にアップロード
                s3_key = f"uploads/{filename}"
                s3_client.put_object(
                    Bucket=bucket_name,
                    Key=s3_key,
                    Body=image_data,
                    ContentType='image/png'
                )
                
                # S3の公開URLを生成
                image_url = f"https://{bucket_name}.s3.amazonaws.com/{s3_key}"
                print(f"✅ 画像をS3にアップロード: {image_url}")
                
            except Exception as e:
                print(f"⚠️ S3アップロード失敗、ローカル保存にフォールバック: {e}")
                # S3失敗時はローカル保存にフォールバック
                filepath = os.path.join('uploads', filename)
                with open(filepath, 'wb') as f:
                    f.write(image_data)
                
                # ローカルURLを生成
                host = os.getenv('HOST', 'localhost')
                port = os.getenv('PORT', '5000')
                base_url = os.getenv('BASE_URL')
                if not base_url:
                    base_url = f"http://{host}:{port}"
                image_url = f"{base_url}/uploads/{filename}"
        else:
            # ローカル環境の場合はローカル保存
            filepath = os.path.join('uploads', filename)
            with open(filepath, 'wb') as f:
                f.write(image_data)
            
            # ローカルURLを生成
            host = os.getenv('HOST', 'localhost')
            port = os.getenv('PORT', '5000')
            base_url = os.getenv('BASE_URL')
            if not base_url:
                base_url = f"http://{host}:{port}"
            image_url = f"{base_url}/uploads/{filename}"
        
        return jsonify({'url': image_url})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/ebay/publish', methods=['POST'])
def publish_ebay_item():
    """eBayに商品を出品"""
    try:
        data = request.get_json()
        
        # 必須フィールドの検証
        required_fields = ['title', 'price', 'category_id']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'success': False, 'error': f'必須フィールドが不足: {field}'}), 400
        
        # eBay出品処理
        from ebay_publisher import EbayPublisher
        publisher = EbayPublisher()
        
        # 出品データを構築
        item_data = {
            'title': data['title'],
            'description': data.get('description', 'Auto-generated card description'),  # プレーンテキスト（Inventory用）
            'html_description': data.get('html_description', ''),  # HTML説明（Offer用）
            'price': float(data['price']),
            'quantity': int(data.get('quantity', 1)),
            'category_id': data['category_id'],
            'store_category_id': data.get('store_category_id', ''),  # Store category IDを追加
            'sku': data.get('sku', f"SKU_{int(time.time())}"),
            'condition': data.get('condition', 'USED'),
            'card_condition': data.get('card_condition', 'Near Mint or better'),
            'fulfillment_policy': data.get('fulfillment_policy', ''),
            'payment_policy': data.get('payment_policy', ''),
            'store_id': data.get('store_id', ''),
            'merchant_location_key': data.get('merchant_location_key', 'default'),
            'image_urls': data.get('image_urls', []),
            'aspects': data.get('aspects', {}),  # Aspectsデータを追加（ブランドも含む）
            'auth_token': os.getenv('EBAY_AUTH_TOKEN', ''),
            'paypal_email': os.getenv('EBAY_PAYPAL_EMAIL', '')
        }
        
        # eBayに出品
        result = publisher.publish_item(item_data)
        
        if result.get('success'):
                # eBay出品成功後、画像を保持するように変更
                # try:
                #     delete_uploaded_images(data.get('image_urls', []))
                #     print("✅ 出品成功後、アップロード画像を削除しました")
                # except Exception as e:
                #     print(f"⚠️ 画像削除エラー: {e}")
                print("✅ 出品成功、画像は保持されます")
                
                # eBay出品成功後、在庫管理に自動追加
                ebay_item_id = result.get('ebay_item_id')
                if ebay_item_id:
                    inventory_data = {
                        'sku': data.get('sku', f"SKU_{int(time.time())}"),
                        'ebay_item_id': ebay_item_id,
                        'ebay_url': f"https://www.ebay.com/itm/{ebay_item_id}",
                        'price': float(data['price']),
                        'listing_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    }
                    
                    # 在庫管理に自動追加（eBayの価格・URLは使用しない）
                    print(f"🔄 在庫管理に自動追加開始: {inventory_data}")
                    try:
                        # eBayの価格とURLを除外して在庫管理に追加
                        inventory_data_for_db = {
                            'sku': inventory_data['sku'],
                            'ebay_item_id': inventory_data['ebay_item_id'],
                            'ebay_url': inventory_data['ebay_url'],
                            'price': '',  # 空（元の仕入れ先からスクレイピング）
                            'listing_date': inventory_data['listing_date']
                        }
                        inventory_added = ebay_listing_manager.add_listed_product_to_inventory(inventory_data_for_db)
                        print(f"✅ 在庫管理自動追加結果: {inventory_added}")
                    except Exception as e:
                        print(f"❌ 在庫管理自動追加エラー: {str(e)}")
                        inventory_added = False
                    
                    response_data = {
                        'success': True,
                        'ebay_item_id': ebay_item_id,
                        'message': result.get('message', '出品に成功しました'),
                        'inventory_added': inventory_added
                    }
                    
                    if inventory_added:
                        response_data['inventory_message'] = '在庫管理に自動追加されました'
                    else:
                        response_data['inventory_message'] = '在庫管理への追加に失敗しました（手動で追加してください）'
                    
                    return jsonify(response_data)
                else:
                    return jsonify({
                        'success': True,
                        'ebay_item_id': None,
                        'message': result.get('message', '出品に成功しました（eBay番号取得失敗）')
                    })
        else:
            return jsonify({
                'success': False,
                'error': result.get('error', '出品に失敗しました')
            }), 500
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

def _generate_enhanced_description(product_info):
    """実際の商品情報を基に魅力的な商品説明を生成"""
    description_parts = []
    
    # まず、直接的な商品説明がある場合はそれを使用（商品名は除外）
    if product_info.get('description'):
        clean_description = product_info['description'].replace('|', '').strip()
        if clean_description:
            # 商品名が含まれている場合は除去
            title = product_info.get('title', '')
            if title:
                # タイトルに含まれる主要な単語を商品説明から除去
                title_words = [word.strip() for word in title.split() if len(word.strip()) > 1]
                for word in title_words:
                    clean_description = clean_description.replace(word, '')
                
                # 商品コードを除去（【数字】の形式）
                clean_description = re.sub(r'【\d+】', '', clean_description)
                clean_description = re.sub(r'\[\d+\]', '', clean_description)
                clean_description = re.sub(r'\(\d+\)', '', clean_description)
                
                # 重複スペースを削除
                clean_description = re.sub(r'\s{2,}', ' ', clean_description.strip())
            
            if clean_description and len(clean_description) > 5:
                description_parts.append(clean_description)
    
            # 商品の特徴・仕様
        if product_info.get('specifications'):
            description_parts.append("\n商品仕様")
            for spec in product_info['specifications']:
                if spec.get('name') and spec.get('value'):
                    # 「|」文字を除去
                    clean_name = spec['name'].replace('|', '').strip()
                    clean_value = spec['value'].replace('|', '').strip()
                    
                    # 商品コードや商品名を除外
                    if clean_name and clean_value:
                        # 商品コードの形式を除外
                        if not re.search(r'【\d+】|\[\d+\]|\(\d+\)', clean_name) and not re.search(r'【\d+】|\[\d+\]|\(\d+\)', clean_value):
                            description_parts.append(f"・{clean_name}: {clean_value}")
    
    # 商品の状態
    if product_info.get('condition'):
        clean_condition = product_info['condition'].replace('|', '').strip()
        if clean_condition:
            description_parts.append(f"\n商品状態\n{clean_condition}")
    
    # 商品の特徴（空想ではなく実際の情報から）
    if product_info.get('features'):
        description_parts.append("\n商品の特徴")
        for feature in product_info['features']:
            clean_feature = feature.replace('|', '').strip()
            if clean_feature:
                description_parts.append(f"・{clean_feature}")
    
    # 注意事項（発送に関する評価は除外）
    if product_info.get('notes'):
        filtered_notes = []
        for note in product_info['notes']:
            # 発送に関する評価の文を除外
            if not _is_shipping_evaluation(note):
                # 「|」文字を除去
                clean_note = note.replace('|', '').strip()
                if clean_note:
                    filtered_notes.append(note)
        
        if filtered_notes:
            description_parts.append("\n注意事項")
            for note in filtered_notes:
                description_parts.append(f"・{note}")
    
    # 商品説明が空の場合は基本的な情報のみ
    if not description_parts:
        description_parts.append("商品の詳細情報を確認中です。")
    
            # 最終的な説明文からも「|」文字を除去
        final_description = "\n".join(description_parts)
        final_description = final_description.replace('|', '')
        
        # 商品コードや商品名を最終的に除去
        final_description = re.sub(r'【\d+】', '', final_description)
        final_description = re.sub(r'\[\d+\]', '', final_description)
        final_description = re.sub(r'\(\d+\)', '', final_description)
        
        # 重複スペースを削除
        final_description = re.sub(r'\s{2,}', ' ', final_description.strip())
        
        return final_description

def _enhance_description_with_ai(raw_description: str, product_info: dict) -> str:
    """AIを使って商品説明を整理・改善する（より厳密に）"""
    try:
        from app.translator import Translator
        translator = Translator()
        
        # 商品の基本情報を抽出
        title = product_info.get('title', '')
        category = product_info.get('category', '')
        brand = product_info.get('brand', '')
        
        # AIに商品説明の整理を依頼（より魅力的で購入者を惹きつける表現）
        prompt = f"""
以下の商品情報を基に、正しい商品の説明のみを抽出し、購入者が欲しくなる魅力的な商品説明を作成してください。

【商品の基本情報】
- タイトル: {title}
- カテゴリー: {category}
- ブランド: {brand}

【絶対に守るべきルール】
1. 上記の基本情報と一致する商品の説明のみを抽出
2. 発送方法、価格、評価、取引条件、注意事項、取引ルールなどは絶対に含めない
3. 商品の種類、状態、特徴、動作確認状況、商品の魅力のみを含める
4. 箇条書きを活用して読みやすく
5. 購入者が欲しくなる魅力的で感情に訴える表現を使用
6. 間違った商品の説明を絶対に作らない
7. 【】などの記号は一切使用しない

【商品説明に含めるもの】
- 商品の種類（ゲームソフト、ぬいぐるみ、フィギュアなど）
- 商品の状態（新品、中古、動作確認済みなど）
- 商品の特徴（人気キャラクター、希少性、デザインなど）
- 商品の魅力を表す表現

【商品説明に含めないもの】
- 商品名（タイトルに既に記載されているため）
- 「ブランド：ポケモン」のようなブランド明記
- 会社名、メーカー名の明記
- 発送、価格、取引条件などの情報

【魅力的な表現のポイント】
- 「素晴らしい」「素敵な」「魅力的な」「人気の」「おすすめ」などのポジティブな形容詞を使用
- 「必見」「注目」「お得」「希少」「限定」などの購買意欲を高める言葉を使用
- 商品の価値や魅力を強調する表現
- 感情に訴える魅力的な説明

【禁止事項】
- 発送に関する記述
- 価格に関する記述
- 取引条件に関する記述
- 評価に関する記述
- 注意事項に関する記述
- 商品と関係ない情報
- 【】などの記号
- 商品名の重複記載
- ブランド、会社、メーカー名の明記

【元の商品説明】
{raw_description}

【魅力的な商品説明（基本情報と一致する商品のみ）】
"""
        
        # GPTで商品説明を整理
        enhanced = translator._generate_description_with_gpt(prompt)
        
        if enhanced and len(enhanced) > 20:
            return enhanced
        
        return raw_description
        
    except Exception as e:
        print(f"AI説明文生成エラー: {e}")
        return raw_description

def _validate_ai_description(ai_description: str, product_info: dict) -> bool:
    """AIが生成した商品説明が妥当かどうかをチェック"""
    try:
        # 商品の基本情報
        title = product_info.get('title', '').lower()
        category = product_info.get('category', '').lower()
        brand = product_info.get('brand', '').lower()
        
        # AI説明文
        ai_desc_lower = ai_description.lower()
        
        # 基本的な妥当性チェック
        if len(ai_description) < 20:
            return False
        
        # 発送関連のキーワードが含まれていないかチェック
        shipping_keywords = [
            '発送', '配送', '送料', '送金', '支払い', '取引', '評価', '注意事項',
            'letterpack', 'yu-pack', '補償', '責任', 'キャンセル', '返品'
        ]
        
        for keyword in shipping_keywords:
            if keyword in ai_desc_lower:
                print(f"発送関連キーワード '{keyword}' が含まれているため、AI説明文を拒否")
                return False
        
        # 商品の基本情報と一致する要素が含まれているかチェック
        title_words = [word for word in title.split() if len(word) > 2]
        category_words = [word for word in category.split() if len(word) > 2]
        brand_words = [word for word in brand.split() if len(word) > 2]
        
        relevant_words = title_words + category_words + brand_words
        
        # 少なくとも1つの関連ワードが含まれているかチェック
        if relevant_words:
            has_relevant_content = any(word in ai_desc_lower for word in relevant_words)
            if not has_relevant_content:
                print("商品の基本情報と一致する内容が含まれていないため、AI説明文を拒否")
                return False
        
        return True
        
    except Exception as e:
        print(f"AI説明文妥当性チェックエラー: {e}")
        return False

def _enhance_yahoo_auction_description(raw_description: str, product_info: dict) -> str:
    """ヤフオク専用の商品説明処理（AIで商品情報を抽出してまとめる）"""
    try:
        from app.translator import Translator
        translator = Translator()
        
        # 商品の基本情報を抽出
        title = product_info.get('title', '')
        category = product_info.get('category', '')
        brand = product_info.get('brand', '')
        
        # AIに商品説明の整理を依頼（ヤフオク専用）
        prompt = f"""
以下のヤフオクの商品説明から、商品自体の情報のみを抽出し、魅力的な商品説明にまとめてください。

【商品の基本情報】
- タイトル: {title}
- カテゴリー: {category}
- ブランド: {brand}

【重要なルール】
1. 商品の名前、種類、状態、特徴、動作確認状況、商品の魅力のみを含める
2. 発送方法、価格、取引条件、評価、注意事項、取引ルールなどは絶対に含めない
3. 箇条書きを活用して読みやすく
4. 購入者が欲しくなる魅力的で感情に訴える表現を使用
5. 記号（【】、●、★、☆、◆、◇、■、□、※、■、・など）は一切使用しない

【商品説明に含めるもの】
- 商品の種類（ゲームソフト、ぬいぐるみ、フィギュアなど）
- 商品の状態（新品、中古、動作確認済みなど）
- 商品の特徴（人気キャラクター、希少性、デザインなど）
- 商品の魅力を表す表現

【商品説明に含めないもの】
- 商品名（タイトルに既に記載されているため）
- 「ブランド：ポケモン」のようなブランド明記
- 会社名、メーカー名の明記
- 発送、価格、取引条件などの情報

【魅力的な表現のポイント】
- 「素晴らしい」「素敵な」「魅力的な」「人気の」「おすすめ」などのポジティブな形容詞を使用
- 「必見」「注目」「お得」「希少」「限定」などの購買意欲を高める言葉を使用
- 商品の価値や魅力を強調する表現
- 感情に訴える魅力的な説明

【元の商品説明】
{raw_description}

【魅力的な商品説明（商品情報のみ）】
"""
        
        # GPTで商品説明を整理
        enhanced = translator._generate_description_with_gpt(prompt)
        
        if enhanced and len(enhanced) > 20:
            return enhanced
        
        return raw_description
        
    except Exception as e:
        print(f"ヤフオク商品説明処理エラー: {e}")
        return raw_description

@app.route('/api/generate_description', methods=['POST'])
def generate_description():
    """商品説明生成（実際の商品説明を読み取って簡潔で魅力的に）"""
    try:
        data = request.get_json()
        url = data.get('url')
        
        if not url:
            return jsonify({'success': False, 'message': 'URLが入力されていません'}), 400
        
        if not scraper:
            return jsonify({'success': False, 'message': '商品説明生成機能が利用できません'}), 500
        
        # 商品情報を取得
        result = scraper.get_product_info(url)
        
        if result.get('error'):
            return jsonify({'success': False, 'message': result.get('error', '商品情報の取得に失敗しました')}), 400
        
        # 商品説明を生成（実際の情報を基に）
        enhanced_description = _generate_enhanced_description(result)
        
        # 商品コードや商品名を直接除去
        if enhanced_description:
            # 商品コードの形式を除去
            enhanced_description = re.sub(r'商品コード[：:]\s*【\d+】', '', enhanced_description)
            enhanced_description = re.sub(r'商品コード\s*\d+', '', enhanced_description)
            enhanced_description = re.sub(r'【\d+】', '', enhanced_description)
            enhanced_description = re.sub(r'\[\d+\]', '', enhanced_description)
            enhanced_description = re.sub(r'\(\d+\)', '', enhanced_description)
            
            # 商品名の形式を除去
            enhanced_description = re.sub(r'商品名\s*【.*?】', '', enhanced_description)
            enhanced_description = re.sub(r'【.*?】', '', enhanced_description)
            
            # 重複スペースを削除
            enhanced_description = re.sub(r'\s{2,}', ' ', enhanced_description.strip())
        
        # 発送方法や評価の中から商品説明を抽出してAIで整理（より厳密に）
        if enhanced_description and len(enhanced_description) > 100:
            try:
                # ヤフオクの場合は特別処理（前のバージョンに戻す）
                if 'auctions.yahoo.co.jp' in result.get('url', ''):
                    print("ヤフオク専用の商品説明処理を実行")
                    enhanced_description = _enhance_yahoo_auction_description(enhanced_description, result)
                else:
                    # 他のサイトの場合はAI処理
                    ai_enhanced_description = _enhance_description_with_ai(enhanced_description, result)
                    if ai_enhanced_description and len(ai_enhanced_description) > 20:
                        # AIの結果が妥当かチェック
                        if _validate_ai_description(ai_enhanced_description, result):
                            print("AI説明文が妥当と判定されました")
                            enhanced_description = ai_enhanced_description
                        else:
                            print("AI説明文が妥当でないため、元の説明文を使用")
                    else:
                        print("AI説明文が短すぎるため、元の説明文を使用")
            except Exception as e:
                print(f"AI説明文生成エラー: {e}")
                print("エラーのため、元の説明文を使用")
        
        return jsonify({
            'success': True,
            'data': {
                'description': enhanced_description,
                'original_data': result
            }
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

@app.route('/api/generate_title', methods=['POST'])
def generate_title():
    """AIでタイトル生成"""
    try:
        data = request.get_json()
        url = data.get('url')
        product_info = data.get('product_info', {})
        
        if not url:
            return jsonify({'success': False, 'message': 'URLが入力されていません'}), 400
        
        # 商品情報がない場合は取得
        if not product_info:
            if not scraper:
                return jsonify({'success': False, 'message': 'スクレイパーが利用できません'}), 500
            
            result = scraper.get_product_info(url)
            if result.get('error'):
                return jsonify({'success': False, 'message': result['error']}), 400
            product_info = result
        
        # AIでタイトル生成
        from app.translator import Translator
        translator = Translator()
        
        # 商品情報からタイトル生成用のテキストを作成
        title_text = _create_title_text(product_info)
        
        # GPTでタイトル生成
        generated_title = translator._generate_title_with_gpt(title_text)
        
        # 「|」文字を除去
        clean_title = generated_title.replace('|', '').strip()
        
        return jsonify({
            'success': True,
            'data': {
                'title': clean_title
            }
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

def _create_title_text(product_info):
    """商品情報からタイトル生成用のテキストを作成"""
    parts = []
    
    # ブランド
    if product_info.get('brand'):
        parts.append(f"ブランド: {product_info['brand']}")
    
    # カテゴリー
    if product_info.get('category'):
        parts.append(f"カテゴリー: {product_info['category']}")
    
    # 商品名
    if product_info.get('title'):
        parts.append(f"商品名: {product_info['title']}")
    
    # キャラクター名
    if product_info.get('character'):
        parts.append(f"キャラクター: {product_info['character']}")
    
    # 味の種類
    if product_info.get('flavor'):
        parts.append(f"味: {product_info['flavor']}")
    
    # 色・サイズ
    if product_info.get('color'):
        parts.append(f"色: {product_info['color']}")
    if product_info.get('size'):
        parts.append(f"サイズ: {product_info['size']}")
    
    # 状態
    if product_info.get('condition'):
        parts.append(f"状態: {product_info['condition']}")
    
    return " ".join(parts)

def _is_shipping_evaluation(text):
    """発送に関する評価の文かどうかを判定"""
    if not text:
        return False
    
    # 発送に関する評価のキーワード
    shipping_eval_keywords = [
        '発送が早い', '発送が遅い', '発送が良い', '発送が悪い',
        '配送が早い', '配送が遅い', '配送が良い', '配送が悪い',
        '送料が安い', '送料が高い', '送料が良い', '送料が悪い',
        '梱包が良い', '梱包が悪い', '梱包が丁寧', '梱包が雑',
        '発送評価', '配送評価', '送料評価', '梱包評価',
        '発送★★★★', '配送★★★★', '送料★★★★', '梱包★★★★',
        '発送☆☆☆☆', '配送☆☆☆☆', '送料☆☆☆☆', '梱包☆☆☆☆'
    ]
    
    text_lower = text.lower()
    return any(keyword.lower() in text_lower for keyword in shipping_eval_keywords)

@app.route('/api/translate', methods=['POST'])
def translate_text():
    """翻訳"""
    try:
        data = request.get_json()
        text = data.get('text')
        max_length = data.get('max_length')
        
        if not text:
            return jsonify({'success': False, 'message': 'テキストが入力されていません'}), 400
        
        # 翻訳機能のテスト用モック実装
        if not translator or not translator.openai_api_key:
            # モック翻訳（実際の翻訳機能が利用できない場合）
            mock_translations = {
                'hello': 'こんにちは',
                'thank you': 'ありがとうございます',
                'good morning': 'おはようございます',
                'good evening': 'こんばんは',
                'how are you': 'お元気ですか',
                'nice to meet you': 'はじめまして',
                'goodbye': 'さようなら',
                'see you later': 'また後で',
                'have a nice day': '良い一日を',
                'welcome': 'いらっしゃいませ'
            }
            
            # 簡単な翻訳マッピング
            text_lower = text.lower().strip()
            if text_lower in mock_translations:
                translated_text = mock_translations[text_lower]
            else:
                # デフォルトの翻訳
                translated_text = f"[翻訳] {text}"
            
            return jsonify({
                'success': True,
                'translated_text': translated_text,
                'note': 'モック翻訳機能を使用しています。実際の翻訳にはAPIキーの設定が必要です。'
            })
        
        # 実際の翻訳機能を使用
        translated_text = translator.translate_to_english(text, max_length)
        
        # 「|」文字を除去
        translated_text = translated_text.replace('|', '')
        
        # 文字数制限がある場合は適用
        if max_length and len(translated_text) > max_length:
            translated_text = translated_text[:max_length]
        
        return jsonify({
            'success': True,
            'translated_text': translated_text
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400


@app.route('/api/bulk_create_listings', methods=['POST'])
def bulk_create_listings():
    """eBay一括出品作成"""
    try:
        data = request.get_json()
        products = data.get('products', [])
        
        if not products:
            return jsonify({'success': False, 'message': '商品データがありません'}), 400
        
        if not ebay_client or not listing_manager:
            return jsonify({'success': False, 'message': 'eBayクライアントが初期化されていません'}), 400
        
        results = []
        success_count = 0
        error_count = 0
        
        for i, product in enumerate(products):
            try:
                # 必須項目チェック
                required_fields = ['sku', 'title', 'price', 'quantity']
                missing_fields = [field for field in required_fields if not product.get(field)]
                
                if missing_fields:
                    results.append({
                        'index': i + 1,
                        'success': False,
                        'message': f'必須項目が不足: {", ".join(missing_fields)}'
                    })
                    error_count += 1
                    continue
                
                # 出品データ構築
                listing_data = {
                    'sku': product['sku'],
                    'title': product['title'],
                    'description_plain': product.get('description_plain', ''),
                    'description_html': product.get('description_html', ''),
                    'price': float(product['price']),
                    'quantity': int(product['quantity']),
                    'category_id': product.get('category_id', 'default'),
                    'image_urls': product.get('image_urls', []),
                    'brand': product.get('brand', 'Unbranded'),
                    'condition': product.get('condition', 'USED'),
                    'fulfillment_policy_id': product.get('fulfillment_policy_id', 'default'),
                    'payment_policy_id': product.get('payment_policy_id', '380107556022'),
                    'merchant_location_key': product.get('merchant_location_key', 'default')
                }
                
                # 出品実行（現在はモック）
                # listing_id = listing_manager.create_listing(listing_data)
                listing_id = f"MOCK_{product['sku']}_{i+1}"
                
                results.append({
                    'index': i + 1,
                    'success': True,
                    'listing_id': listing_id,
                    'message': f'出品成功: {listing_id}'
                })
                success_count += 1
                
            except Exception as e:
                results.append({
                    'index': i + 1,
                    'success': False,
                    'message': f'エラー: {str(e)}'
                })
                error_count += 1
        
        return jsonify({
            'success': True,
            'message': f'一括出品完了: {success_count}個成功, {error_count}個失敗',
            'results': results,
            'summary': {
                'total': len(products),
                'success': success_count,
                'error': error_count
            }
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'一括出品エラー: {str(e)}'}), 400

@app.route('/api/scrape', methods=['GET'])
def api_scrape():
    """中古商品検索API - HybridSearchApp.jsx対応"""
    try:
        keyword = request.args.get('keyword', '').strip()
        only = request.args.get('only', '').strip()
        
        if not keyword:
            return jsonify({'success': False, 'message': '検索キーワードが入力されていません'}), 400
        
        # 一括検索専用スクレイパーを使用
        from bulk_search_scraper import BulkSearchScraper
        bulk_scraper = BulkSearchScraper()
        
        # onlyパラメータに基づいて検索対象サイトを決定
        print(f"🔍 DEBUG: only パラメータ: '{only}'")
        if only:
            # カンマ区切りで複数サイト指定
            sites = [site.strip() for site in only.split(',') if site.strip()]
            print(f"🔍 DEBUG: only指定によりサイト設定: {sites}")
        else:
            # デフォルトは全中古サイト（ラクマを最初に配置）
            sites = ['rakuma', 'mercari', 'paypay', 'suruga', 'offmall', 'trefac', 'yahoo_auction']
            print(f"🔍 DEBUG: デフォルトサイト設定: {sites}")
        
        # 各サイトで個別に検索を実行
        results = []
        max_results_per_site = 10
        print(f"🔍 DEBUG: 検索対象サイト一覧: {sites}")
        
        # ラクマが含まれていない場合は強制的に追加
        if 'rakuma' not in sites:
            sites.insert(0, 'rakuma')
            print(f"🔍 DEBUG: ラクマを強制的に追加: {sites}")
        
        for site in sites:
            try:
                print(f"🔍 DEBUG: サイト '{site}' の検索を開始")
                if site == 'mercari':
                    print(f"🔍 DEBUG: メルカリ検索を実行")
                    site_results = bulk_scraper.search_mercari(keyword, max_results_per_site)
                    print(f"🔍 DEBUG: メルカリ検索完了 - 結果数: {len(site_results)}")
                elif site == 'rakuma':
                    print(f"🔍 DEBUG: ラクマ検索を実行")
                    print(f"🔍 DEBUG: ラクマ検索関数を呼び出します")
                    site_results = bulk_scraper.search_rakuma(keyword, max_results_per_site)
                    print(f"🔍 DEBUG: ラクマ検索完了 - 結果数: {len(site_results)}")
                elif site == 'paypay':
                    site_results = bulk_scraper.search_paypay(keyword, max_results_per_site)
                elif site == 'suruga':
                    site_results = bulk_scraper.search_suruga(keyword, max_results_per_site)
                elif site == 'offmall':
                    site_results = bulk_scraper.search_offmall(keyword, max_results_per_site)
                elif site == 'trefac':
                    site_results = bulk_scraper.search_trefac(keyword, max_results_per_site)
                elif site == 'yahoo_auction':
                    site_results = bulk_scraper.search_yahoo_auction(keyword, max_results_per_site)
                else:
                    continue
                
                results.extend(site_results)
                
            except Exception as e:
                print(f"サイト {site} の検索でエラー: {e}")
                continue
        
        return jsonify(results)
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': f'検索エラー: {str(e)}'}), 500

@app.route('/api/bulk_search', methods=['POST'])
def api_bulk_search():
    """一括検索API - 複数サイトから商品情報を取得"""
    try:
        data = request.get_json()
        keyword = data.get('keyword', '').strip()
        sites = data.get('sites', [])
        
        print(f"🔍 DEBUG: 一括検索API呼び出し - キーワード: '{keyword}', サイト: {sites}")
        
        if not keyword:
            return jsonify({'success': False, 'message': '検索キーワードが入力されていません'}), 400
        
        if not sites:
            return jsonify({'success': False, 'message': '検索対象サイトが選択されていません'}), 400
        
        if not scraper:
            return jsonify({'success': False, 'message': 'スクレイパーが利用できません'}), 500
        
        # 各サイトから検索結果を取得
        results = []
        
        # 一括検索専用スクレイパーを使用（エラーハンドリング付き）
        try:
            from bulk_search_scraper import BulkSearchScraper
            bulk_scraper = BulkSearchScraper()
            print(f"✅ BulkSearchScraper初期化成功")
        except Exception as e:
            print(f"❌ BulkSearchScraper初期化エラー: {e}")
            return jsonify({'success': False, 'message': f'スクレイパー初期化エラー: {str(e)}'}), 500
        
        # 実際のスクレイピングを実行
        results = []
        site_results_info = []  # 各サイトの結果情報を保存
        
        print(f"🔍 DEBUG: 検索開始 - キーワード: '{keyword}', サイト数: {len(sites)}")
        
        # 一括検索を実行
        # サイト別に検索件数を設定
        def get_max_results_for_site(site):
            if site in ['mercari', 'rakuma', 'paypay', 'yahoo_auction', 'suruga', 'offmall', 'trefac']:
                return 10  # 中古サイトは全て10件
            elif site == 'rakuten':
                return 20  # 楽天は20件
            elif site in ['amazon', 'yahoo']:
                return 20  # 新品サイトは20件
            elif site in ['sofmap', 'digimart', 'geo', 'bigcamera', 'yodobashi', 'nojima']:
                return 10  # 電化製品サイトは10件
            else:
                return 10  # デフォルトは10件
        
        # 各サイトで個別に検索を実行（エラーハンドリング付き）
        all_results = []
        for site in sites:
            try:
                max_results = get_max_results_for_site(site)
                print(f"🔍 {site}検索開始: {keyword} (最大{max_results}件)")
                
                # より詳細なデバッグログ
                print(f"🔧 デバッグ: bulk_scraper.bulk_search呼び出し前")
                site_results = bulk_scraper.bulk_search(keyword, [site], max_results)
                print(f"🔧 デバッグ: bulk_scraper.bulk_search呼び出し後 - 結果数: {len(site_results) if site_results else 0}")
                
                if site_results:
                    print(f"📊 {site}検索結果: {len(site_results)}件")
                    for i, result in enumerate(site_results[:3]):  # 最初の3件の詳細を表示
                        print(f"  - 商品{i+1}: {result.get('title', 'タイトル不明')[:50]}...")
                        print(f"    URL: {result.get('url', 'URL不明')}")
                        print(f"    価格: {result.get('price', '価格不明')}")
                else:
                    print(f"⚠️ {site}検索結果: 0件")
                    # 検索結果が0件の場合の詳細デバッグ
                    print(f"🔧 デバッグ: {site}検索で0件の原因を調査中...")
                
                all_results.extend(site_results)
            except Exception as e:
                print(f"❌ {site}検索エラー: {e}")
                import traceback
                print(f"❌ エラー詳細: {traceback.format_exc()}")
                # エラーが発生しても他のサイトの検索は続行
                continue
        
        # サイト別に結果を分類
        site_results_dict = {}
        for result in all_results:
            site = result.get('site', 'unknown')
            if site not in site_results_dict:
                site_results_dict[site] = []
            site_results_dict[site].append(result)
        
        # 各サイトの結果情報を保存（0件でも含める）
        for site in sites:
            site_results = site_results_dict.get(site, [])
            site_info = {
                'site': site,
                'success': True,
                'results': site_results,
                'count': len(site_results)
            }
            site_results_info.append(site_info)
            
            # 結果を追加
            results.extend(site_results)
        
        print(f"🔍 DEBUG: 検索完了 - 総結果数: {len(results)}, サイト数: {len(site_results_info)}")
        
        response_data = {
            'success': True,
            'results': results,
            'total': len(results),
            'site_results': site_results_info,  # 各サイトの結果情報を追加
            'keyword': keyword,
            'sites_searched': sites,
            'debug_info': {
                'total_sites': len(sites),
                'sites_with_results': len([s for s in site_results_info if s['count'] > 0]),
                'sites_without_results': len([s for s in site_results_info if s['count'] == 0])
            }
        }
        
        print(f"📊 最終レスポンス準備完了:")
        print(f"  - 総結果数: {len(results)}")
        print(f"  - 検索サイト数: {len(sites)}")
        print(f"  - 結果ありサイト数: {len([s for s in site_results_info if s['count'] > 0])}")
        print(f"  - 結果なしサイト数: {len([s for s in site_results_info if s['count'] == 0])}")
        print(f"🔍 DEBUG: レスポンス送信 - success: {response_data['success']}, total: {response_data['total']}")
        
        return jsonify(response_data)
        
    except Exception as e:
        import traceback
        error_traceback = traceback.format_exc()
        print(f"❌ 一括検索エラー詳細: {error_traceback}")
        return jsonify({
            'success': False, 
            'message': f'一括検索エラー: {str(e)}',
            'traceback': error_traceback
        }), 400

@app.route('/api/search_categories', methods=['GET'])
def search_categories():
    """カテゴリー検索API"""
    try:
        if not category_manager:
            return jsonify({'success': False, 'message': 'カテゴリーマネージャーが初期化されていません'}), 400
        
        query = request.args.get('q', '')
        limit = request.args.get('limit', 50, type=int)
        
        if limit > 100:  # 最大100件まで
            limit = 100
        
        categories = category_manager.search_categories(query, limit)
        
        return jsonify({
            'success': True,
            'data': categories,
            'total': len(categories),
            'query': query
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'カテゴリー検索エラー: {str(e)}'}), 400

@app.route('/api/get_category_by_id/<category_id>', methods=['GET'])
def get_category_by_id(category_id):
    """カテゴリーIDでカテゴリーを取得"""
    try:
        if not category_manager:
            return jsonify({'success': False, 'message': 'カテゴリーマネージャーが初期化されていません'}), 400
        
        category = category_manager.get_category_by_id(category_id)
        
        if category:
            return jsonify({
                'success': True,
                'data': category
            })
        else:
            return jsonify({
                'success': False,
                'message': f'カテゴリーID {category_id} が見つかりません'
            }), 404
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'カテゴリー取得エラー: {str(e)}'}), 400

@app.route('/api/get_all_categories', methods=['GET'])
def get_all_categories():
    """全カテゴリーを取得"""
    try:
        if not category_manager:
            return jsonify({'success': False, 'message': 'カテゴリーマネージャーが初期化されていません'}), 400
        
        categories = category_manager.get_all_categories()
        
        return jsonify({
            'success': True,
            'data': categories,
            'total': len(categories)
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'カテゴリー取得エラー: {str(e)}'}), 400

# @app.route('/api/get_category_aspects/<category_id>', methods=['GET'])
# def get_category_aspects(category_id):
#     """カテゴリーIDからAspectsを取得"""
#     try:
#         from ebay_api_config import ebay_aspects_manager
#         
#         aspects = ebay_aspects_manager.get_category_aspects(category_id)
#         
#         if aspects:
#             return jsonify({
#                 'success': True,
#                 'data': aspects
#             })
#         else:
#             return jsonify({
#                 'success': False,
#                 'message': f'カテゴリーID {category_id} のAspectsが見つかりません'
#             }), 404
#         
#     except Exception as e:
#         return jsonify({'success': False, 'message': f'Aspects取得エラー: {str(e)}'}), 400

@app.route('/api/validate_aspects', methods=['POST'])
def validate_aspects():
    """Aspectsの検証"""
    try:
        from ebay_api_config import ebay_aspects_manager
        
        data = request.get_json()
        category_id = data.get('category_id')
        provided_aspects = data.get('aspects', {})
        
        if not category_id:
            return jsonify({'success': False, 'message': 'カテゴリーIDが必要です'}), 400
        
        validation_result = ebay_aspects_manager.validate_aspects(category_id, provided_aspects)
        
        return jsonify({
            'success': True,
            'data': validation_result
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'Aspects検証エラー: {str(e)}'}), 400

@app.route('/api/get_all_category_aspects', methods=['POST'])
def get_all_category_aspects():
    """すべてのカテゴリからASPECTを取得（バッチ処理）"""
    try:
        from ebay_api_config import ebay_aspects_manager
        
        data = request.get_json() or {}
        batch_size = data.get('batch_size', 100)
        max_categories = data.get('max_categories', None)
        
        print(f"🚀 すべてのカテゴリからASPECT取得開始 - バッチサイズ: {batch_size}, 最大カテゴリ数: {max_categories}")
        
        # バックグラウンドで処理を開始
        all_aspects = ebay_aspects_manager.get_all_category_aspects_batch(
            batch_size=batch_size,
            max_categories=max_categories
        )
        
        return jsonify({
            'success': True,
            'message': f'{len(all_aspects)}個のカテゴリからASPECTを取得しました',
            'count': len(all_aspects),
            'data': all_aspects
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'全カテゴリアスペクト取得エラー: {str(e)}'}), 400

@app.route('/api/load_aspects_cache', methods=['GET'])
def load_aspects_cache():
    """保存されたASPECTキャッシュを読み込み"""
    try:
        from ebay_api_config import ebay_aspects_manager
        
        cache_data = ebay_aspects_manager.load_aspects_cache()
        
        return jsonify({
            'success': True,
            'count': len(cache_data),
            'data': cache_data
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'ASPECTキャッシュ読み込みエラー: {str(e)}'}), 400

# @app.route('/api/translate_openai', methods=['POST'])
# def translate_openai():
#     """OpenAIを使用した翻訳"""
#     try:
#         data = request.get_json()
#         text = data.get('text', '')
#         from_lang = data.get('from', 'ja')
#         to_lang = data.get('to', 'en')
#         context = data.get('context', 'eBay商品出品用の自然な英語翻訳')
#         
#         if not text:
#             return jsonify({'success': False, 'message': '翻訳するテキストがありません'}), 400
#         
#         # OpenAI APIを使用して翻訳
#         response = openai.ChatCompletion.create(
#             model="gpt-3.5-turbo",
#             messages=[
#                 {
#                     "role": "system",
#                     "content": f"あなたは{context}の専門家です。日本語を自然な英語に翻訳してください。商品名やブランド名は適切に英語表記に変換し、eBayでの出品に適した表現を使用してください。"
#                 },
#                 {
#                     "role": "user",
#                     "content": f"以下の日本語を英語に翻訳してください：\n\n{text}"
#                 }
#             ],
#             max_tokens=500,
#             temperature=0.3
#         )
#         
#         translated_text = response.choices[0].message.content.strip()
#         
#         return jsonify({
#             'success': True,
#             'translatedText': translated_text,
#             'originalText': text
#         })
#         
#     except Exception as e:
#         print(f"OpenAI翻訳エラー: {e}")
#         return jsonify({
#             'success': False,
#             'message': f'翻訳中にエラーが発生しました: {str(e)}'
#         }), 400

@app.route('/extract_images', methods=['POST'])
def extract_images():
    """商品URLから画像を抽出"""
    try:
        data = request.get_json()
        url = data.get('url', '')
        
        if not url:
            return jsonify({'success': False, 'message': 'URLが必要です'}), 400
        
        print(f"画像抽出開始: {url}")
        
        # FastScraperを使用して画像抽出
        if scraper:
            print("FastScraperを使用して画像を抽出")
            product_info = scraper.get_product_info(url)
            
            if product_info.get('error'):
                print(f"FastScraper エラー: {product_info['error']}")
                # エラーの場合は従来のImageExtractorを試す
                if image_extractor:
                    print("ImageExtractorで再試行")
                    images = image_extractor.extract_images_from_url(url)
                else:
                    return jsonify({
                        'success': False,
                        'message': f'画像抽出エラー: {product_info["error"]}'
                    }), 400
            else:
                images = product_info.get('images', [])
                print(f"FastScraperで画像取得: {len(images)}枚")
        else:
            # FastScraperが利用できない場合は従来のImageExtractorを使用
            if not image_extractor:
                return jsonify({'success': False, 'message': '画像抽出機能が利用できません'}), 500
            
            print("ImageExtractorを使用して画像を抽出")
            images = image_extractor.extract_images_from_url(url)
        
        if images and len(images) > 0:
            print(f"画像抽出成功: {len(images)}枚")
            return jsonify({
                'success': True,
                'images': images,
                'count': len(images)
            })
        else:
            print("画像が見つかりませんでした")
            return jsonify({
                'success': False,
                'message': '画像が見つかりませんでした'
            }), 404
        
    except Exception as e:
        print(f"画像抽出エラー: {e}")
        return jsonify({
            'success': False,
            'message': f'画像抽出中にエラーが発生しました: {str(e)}'
        }), 400

@app.route('/api/ebay/category-aspects/<category_id>', methods=['GET'])
def get_category_aspects_by_id(category_id):
    """カテゴリIDからAspectsを取得（URLパラメータ版）"""
    try:
        if not category_id:
            return jsonify({'success': False, 'message': 'category_idが必要です'}), 400
        
        # eBay Taxonomy APIでAspectsを取得
        from ebay_publisher import EbayPublisher
        publisher = EbayPublisher()
        
        result = publisher.get_category_aspects(category_id)
        
        if result.get('success'):
            return jsonify(result)
        else:
            return jsonify(result), 400
            
    except Exception as e:
        return jsonify({'success': False, 'message': f'Aspects取得エラー: {str(e)}'}), 500

@app.route('/api/ebay/category-aspects', methods=['GET'])
def get_category_aspects():
    """カテゴリIDからAspectsを取得（クエリパラメータ版）"""
    try:
        category_id = request.args.get('category_id')
        if not category_id:
            return jsonify({'success': False, 'message': 'category_idが必要です'}), 400
        
        # eBay Taxonomy APIでAspectsを取得
        from ebay_publisher import EbayPublisher
        publisher = EbayPublisher()
        
        result = publisher.get_category_aspects(category_id)
        
        if result.get('success'):
            return jsonify(result)
        else:
            return jsonify(result), 400
            
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/ebay/search-categories', methods=['GET'])
def search_ebay_categories():
    """カテゴリ名からカテゴリIDを検索"""
    try:
        query = request.args.get('q')
        if not query:
            return jsonify({'success': False, 'message': '検索クエリが必要です'}), 400
        
        from ebay_publisher import EbayPublisher
        publisher = EbayPublisher()
        result = publisher.search_categories(query)
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/news/collaboration', methods=['GET'])
def get_collaboration_news():
    """コラボ商品ニュースを取得（ファッションプレス + PR TIMES）"""
    try:
        # キャッシュから取得を試行
        cached_result = search_cache.get('collaboration_news')
        if cached_result:
            return jsonify({
                'success': True,
                'news': cached_result['news'],
                'total': cached_result['total'],
                'cached': True,
                'last_updated': cached_result.get('last_updated')
            })
        
        all_news = []
        
        # 1. ファッションプレスからコラボニュースを取得
        try:
            fashion_press_news = get_fashion_press_news()
            all_news.extend(fashion_press_news)
        except Exception as e:
            pass
        
        # 2. PR TIMESからコラボニュースを取得
        try:
            pr_times_news = get_pr_times_news()
            all_news.extend(pr_times_news)
        except Exception as e:
            pass
        
        # 日付でソート（新しい順）
        all_news.sort(key=lambda x: x.get('date', ''), reverse=True)
        
        # 結果をキャッシュに保存（1時間）
        import time
        cache_data = {
            'news': all_news,
            'total': len(all_news),
            'last_updated': time.time()
        }
        search_cache.set('collaboration_news', cache_data)
        
        return jsonify({
            'success': True,
            'news': all_news,
            'total': len(all_news),
            'cached': False,
            'last_updated': time.time()
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'ニュース取得エラー: {str(e)}'
        }), 500

# ===== トレカカード管理API =====

@app.route('/api/treka-cards/add', methods=['POST'])
def add_treka_card():
    """トレカカードを追加"""
    try:
        data = request.get_json()
        
        # デバッグ情報をログに出力
        print(f"🔍 カード追加リクエスト受信: {data}")
        print(f"🔍 環境変数 RDS_HOST: {os.getenv('RDS_HOST')}")
        print(f"🔍 環境変数 DB_USERNAME: {os.getenv('DB_USERNAME')}")
        
        # 必須フィールドをチェック
        required_fields = ['card_name', 'card_number', 'series', 'rarity']
        for field in required_fields:
            if not data.get(field):
                error_msg = f'必須フィールドが不足: {field}'
                print(f"❌ {error_msg}")
                return jsonify({'success': False, 'error': error_msg}), 400
        
        # トレカカード管理クラスを使用
        print("🔍 TrekaCardsManager を初期化中...")
        manager = TrekaCardsManager()
        print("✅ TrekaCardsManager 初期化完了")
        
        print("🔍 カード追加を実行中...")
        result = manager.add_card(data)
        print(f"🔍 カード追加結果: {result}")
        
        if result['success']:
            print(f"✅ カード追加成功: ID {result['card_id']}")
            return jsonify({'success': True, 'card_id': result['card_id']})
        else:
            error_msg = f"カード追加失敗: {result['error']}"
            print(f"❌ {error_msg}")
            return jsonify({'success': False, 'error': error_msg}), 500
            
    except Exception as e:
        error_msg = f"予期しないエラー: {str(e)}"
        print(f"❌ {error_msg}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': error_msg}), 500

@app.route('/api/treka-cards/get', methods=['GET'])
def get_treka_cards():
    """全てのトレカカードを取得"""
    try:
        print("🔍 カード取得リクエスト受信")
        print(f"🔍 環境変数 RDS_HOST: {os.getenv('RDS_HOST')}")
        print(f"🔍 環境変数 DB_USERNAME: {os.getenv('DB_USERNAME')}")
        
        print("🔍 TrekaCardsManager を初期化中...")
        manager = TrekaCardsManager()
        print("✅ TrekaCardsManager 初期化完了")
        
        print("🔍 カード取得を実行中...")
        result = manager.get_all_cards()
        print(f"🔍 カード取得結果: {result}")
        
        if result['success']:
            print(f"✅ カード取得成功: {len(result['data'])}枚")
            return jsonify({'success': True, 'cards': result['data']})
        else:
            error_msg = f"カード取得失敗: {result['error']}"
            print(f"❌ {error_msg}")
            return jsonify({'success': False, 'error': error_msg}), 500
            
    except Exception as e:
        error_msg = f"予期しないエラー: {str(e)}"
        print(f"❌ {error_msg}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': error_msg}), 500

@app.route('/api/treka-cards/update/<int:card_id>', methods=['PUT'])
def update_treka_card(card_id):
    """トレカカードを更新"""
    try:
        data = request.get_json()
        
        manager = TrekaCardsManager()
        result = manager.update_card(card_id, data)
        
        if result['success']:
            return jsonify({'success': True})
        else:
            return jsonify({'success': False, 'error': result['error']}), 500
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/treka-cards/delete/<int:card_id>', methods=['DELETE'])
def delete_treka_card(card_id):
    """トレカカードを削除"""
    try:
        manager = TrekaCardsManager()
        result = manager.delete_card(card_id)
        
        if result['success']:
            return jsonify({'success': True})
        else:
            return jsonify({'success': False, 'error': result['error']}), 500
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/treka-cards/search', methods=['GET'])
def search_treka_cards():
    """トレカカードを検索"""
    try:
        card_number = request.args.get('card_number', '')
        rarity = request.args.get('rarity', '')
        
        # 検索条件がない場合は全カードを返す
        if not card_number and not rarity:
            manager = TrekaCardsManager()
            result = manager.get_all_cards()
            if result['success']:
                return jsonify({'success': True, 'cards': result['data']})
            else:
                return jsonify({'success': False, 'error': result['error']}), 500
        
        manager = TrekaCardsManager()
        result = manager.search_cards_by_criteria(card_number, rarity)
        
        if result['success']:
            return jsonify({'success': True, 'cards': result['data']})
        else:
            return jsonify({'success': False, 'error': result['error']}), 500
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/delete-image/<filename>', methods=['DELETE'])
def delete_image(filename):
    """画像ファイルを削除"""
    try:
        import os
        
        filepath = os.path.join('uploads', filename)
        
        if os.path.exists(filepath):
            os.remove(filepath)
            return jsonify({'success': True, 'message': f'画像 {filename} を削除しました'})
        else:
            return jsonify({'success': False, 'error': 'ファイルが見つかりません'}), 404
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

def get_fashion_press_news():
    """ファッションプレスからコラボニュースを取得"""
    import requests
    from bs4 import BeautifulSoup
    import time
    import random
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'ja,en-US;q=0.7,en;q=0.3',
    }
    
    # ランダム待機
    time.sleep(random.uniform(1, 2))
    
    # ファッションプレスのコラボ商品ページからニュースを取得
    response = requests.get('https://www.fashion-press.net/words/744', headers=headers, timeout=15)
    
    if response.status_code != 200:
        raise Exception(f"HTTP {response.status_code}")
    
    soup = BeautifulSoup(response.content, 'html.parser')
    news_items = []
    
    # コラボ商品ページから記事を抽出
    # より広範囲なセレクターを使用して記事を取得
    articles = soup.select('a[href*="/news/"], .news-item, .post-item, article, .list-item, .item, h3 a, h2 a, h1 a, .title a, .post-title a, .item-title a, .list-title a, .article-title a, .news-title a')
    
    for article in articles[:30]:  # 最大30件
        try:
            # タイトル（リンク要素から直接取得）
            if article.name == 'a':
                title = article.get_text(strip=True)
                link = article.get('href', '')
            else:
                # リンク要素を探す
                link_elem = article.select_one('a')
                if link_elem:
                    title = link_elem.get_text(strip=True)
                    link = link_elem.get('href', '')
                else:
                    title = article.get_text(strip=True)
                    link = ''
            
            # リンクの正規化
            if link and not link.startswith('http'):
                link = 'https://www.fashion-press.net' + link
            
            # 画像（より広範囲なセレクターを使用）
            img_elem = article.select_one('img, .image, .thumbnail, .photo, .picture')
            if not img_elem:
                # 親要素からも画像を探す
                parent = article.parent
                if parent:
                    img_elem = parent.select_one('img, .image, .thumbnail, .photo, .picture')
            
            image_url = img_elem.get('src') if img_elem else ''
            if not image_url and img_elem:
                # data-src属性もチェック（遅延読み込み画像）
                image_url = img_elem.get('data-src', '')
            if image_url and not image_url.startswith('http'):
                image_url = 'https://www.fashion-press.net' + image_url
            
            
            # 日付
            date_elem = article.select_one('.date, .post-date, time, .item-date, .list-date')
            date = date_elem.get_text(strip=True) if date_elem else ''
            
            # このページは既にコラボ商品に特化しているので、すべてのニュース記事を対象とする
            # タイトルが適切で、リンクがあり、ニュース記事の場合のみ追加
            if title and link and len(title) > 10 and '/news/' in link:
                news_items.append({
                    'title': title,
                    'url': link,
                    'image_url': image_url,
                    'date': date,
                    'source': 'ファッションプレス',
                    'category': 'コラボ商品'
                })
                
        except Exception as e:
            continue
    
    return news_items

def get_pr_times_news():
    """PR TIMESからコラボニュースを取得"""
    import requests
    from bs4 import BeautifulSoup
    import time
    import random
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'ja,en-US;q=0.7,en;q=0.3',
    }
    
    # ランダム待機
    time.sleep(random.uniform(1, 2))
    
    # PR TIMESのコラボ商品ページからニュースを取得
    response = requests.get('https://prtimes.jp/topics/keywords/%E3%82%B3%E3%83%A9%E3%83%9C%E5%95%86%E5%93%81', headers=headers, timeout=15)
    
    if response.status_code != 200:
        raise Exception(f"HTTP {response.status_code}")
    
    soup = BeautifulSoup(response.content, 'html.parser')
    news_items = []
    
    # コラボ商品ページから記事を抽出（PR TIMESの構造に合わせて調整）
    articles = soup.select('a[href*="/main/"], .list-article, .news-item, .post-item, .item, .list-item, h3 a, h2 a, h1 a, .title a, .post-title a, .item-title a, .list-title a, .article-title a, .news-title a')
    
    for article in articles[:30]:  # 最大30件
        try:
            # タイトル（リンク要素から直接取得）
            if article.name == 'a':
                title = article.get_text(strip=True)
                link = article.get('href', '')
            else:
                # リンク要素を探す
                link_elem = article.select_one('a')
                if link_elem:
                    title = link_elem.get_text(strip=True)
                    link = link_elem.get('href', '')
                else:
                    title = article.get_text(strip=True)
                    link = ''
            
            # リンクの正規化
            if link and not link.startswith('http'):
                link = 'https://prtimes.jp' + link
            
            # 画像（PR TIMESの構造に合わせて調整）
            img_elem = article.select_one('img, .image, .thumbnail, .photo, .picture, .list-article-image, .news-image')
            if not img_elem:
                # 親要素からも画像を探す
                parent = article.parent
                if parent:
                    img_elem = parent.select_one('img, .image, .thumbnail, .photo, .picture, .list-article-image, .news-image')
                # さらに上位の親要素も探す
                if not img_elem and parent and parent.parent:
                    img_elem = parent.parent.select_one('img, .image, .thumbnail, .photo, .picture, .list-article-image, .news-image')
            
            image_url = img_elem.get('src') if img_elem else ''
            if not image_url and img_elem:
                # data-src属性もチェック（遅延読み込み画像）
                image_url = img_elem.get('data-src', '')
            if image_url and not image_url.startswith('http'):
                image_url = 'https://prtimes.jp' + image_url
            
            
            # 日付
            date_elem = article.select_one('.date, .post-date, time, .list-article-date, .item-date')
            date = date_elem.get_text(strip=True) if date_elem else ''
            
            # このページは既にコラボ商品に特化しているので、すべてのニュース記事を対象とする
            # タイトルが適切で、リンクがあり、ニュース記事の場合のみ追加
            if title and link and len(title) > 10 and '/main/' in link:
                news_items.append({
                    'title': title,
                    'url': link,
                    'image_url': image_url,
                    'date': date,
                    'source': 'PR TIMES',
                    'category': 'コラボ商品'
                })
                
        except Exception as e:
            continue
    
    return news_items





if __name__ == '__main__':
    # 本番環境用の設定
    port = int(os.getenv('PORT', 5000))
    host = os.getenv('HOST', '0.0.0.0')
    debug = os.getenv('FLASK_DEBUG', 'True').lower() == 'true'  # 一時的にデバッグモードを有効化
    
    # ログレベルを設定（デバッグ用）
    import logging
    import sys
    
    # ログ設定
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    # Flaskのログレベルも設定
    app.logger.setLevel(logging.DEBUG)
    
    print("🚀 eBay自動出品システムを起動中...")
    print(f"📱 ブラウザで http://{host}:{port} にアクセスしてください")
    print(f"🔧 デバッグモード: {debug}")
    
    # テンプレートファイルの存在確認
    import os
    template_files = ['templates/index.html', 'templates/sales.html', 'templates/inventory.html', 'templates/listing.html']
    print("📁 テンプレートファイル確認:")
    for template_file in template_files:
        exists = os.path.exists(template_file)
        print(f"  {'✅' if exists else '❌'} {template_file}")
    
    # ルート確認
    print("🛣️ 登録済みルート:")
    for rule in app.url_map.iter_rules():
        print(f"  {rule.methods} {rule.rule}")
    
    try:
        app.run(debug=debug, host=host, port=port, threaded=True)
    except Exception as e:
        print(f"❌ サーバー起動エラー: {e}")
        import traceback
        traceback.print_exc()
        raise


