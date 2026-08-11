#!/usr/bin/env python3
"""
Flaskアプリケーション起動スクリプト
安定した起動とエラーハンドリングを提供
"""

import os
import sys
import time
import traceback
from dotenv import load_dotenv

# 環境変数を読み込み
load_dotenv()

def start_flask_app():
    """Flaskアプリケーションを起動"""
    try:
        print("🚀 eBay自動出品システムを起動中...")
        print("=" * 50)
        
        # 必要なモジュールのインポート
        from web_app import app
        
        print("✅ アプリケーションの読み込み完了")
        print("🌐 サーバーを起動中...")
        print("📱 ブラウザで http://127.0.0.1:5001 にアクセスしてください")
        print("=" * 50)
        
        # 開発サーバー起動（より安定した設定）
        app.run(
            debug=False,  # デバッグモードを無効化して安定性向上
            host='127.0.0.1',  # localhostのみにバインド
            port=5001,
            threaded=True,  # マルチスレッド有効
            use_reloader=False  # 自動リロード無効
        )
        
    except KeyboardInterrupt:
        print("\n🛑 アプリケーションを停止しました")
    except Exception as e:
        print(f"❌ エラーが発生しました: {e}")
        print("詳細:")
        traceback.print_exc()
        print("\n🔄 5秒後に再起動を試みます...")
        time.sleep(5)
        start_flask_app()

if __name__ == '__main__':
    start_flask_app()







