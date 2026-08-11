#!/usr/bin/env python3
"""
最小限のテストサーバー
"""

from flask import Flask

app = Flask(__name__)

@app.route('/')
def index():
    return "✅ サーバーは正常に動作しています！"

@app.route('/test')
def test():
    return "テストページ - 接続成功"

if __name__ == '__main__':
    print("🚀 簡単なテストサーバーを起動中...")
    print("📱 ブラウザで http://localhost:8080 にアクセスしてください")
    app.run(debug=False, host='localhost', port=8080)

