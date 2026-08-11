@echo off
chcp 65001 >nul
echo 🚀 eBay自動出品システムを起動中...
echo.

cd /d "%~dp0"

echo 📂 現在のディレクトリ: %CD%
echo.

echo 🔍 Pythonの確認中...
python --version
if errorlevel 1 (
    echo ❌ Pythonが見つかりません
    echo Pythonをインストールしてください
    pause
    exit /b 1
)

echo.
echo 🔍 必要なパッケージの確認中...
python -c "import flask" 2>nul
if errorlevel 1 (
    echo ❌ Flaskがインストールされていません
    echo インストール中...
    pip install flask python-dotenv
)

echo.
echo 🌐 アプリケーションを起動中...
echo 📱 ブラウザで http://127.0.0.1:5000 にアクセスしてください
echo.
echo 🛑 停止するには Ctrl+C を押してください
echo.

python start_app.py

echo.
echo 👋 アプリケーションが終了しました
pause

















