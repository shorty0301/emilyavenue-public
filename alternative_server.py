#!/usr/bin/env python3
"""
代替テストサーバー - 完全に異なる設定
"""

from flask import Flask

app = Flask(__name__)

@app.route('/')
def index():
    return """
    <html>
    <head><title>接続テスト</title></head>
    <body>
        <h1>✅ サーバーは正常に動作しています！</h1>
        <p>接続が成功しました！</p>
        <p>現在の時刻: {}</p>
    </body>
    </html>
    """.format(__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S'))

@app.route('/ping')
def ping():
    return "pong"

if __name__ == '__main__':
    print("🚀 代替テストサーバーを起動中...")
    print("📱 ブラウザで http://0.0.0.0:9999 にアクセスしてください")
    print("📱 または http://localhost:9999 にアクセスしてください")
    
    # 修正された設定
    app.run(
        debug=False,           # デバッグモード無効
        host='127.0.0.1',     # localhostのみでリッスン
        port=9999,            # ポート9999
        threaded=True,        # マルチスレッド有効
        use_reloader=False    # 自動リロード無効
    )
