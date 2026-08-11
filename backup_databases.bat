@echo off
echo ========================================
echo    eBay データベース S3バックアップ
echo ========================================
echo.

REM Pythonスクリプトを実行
python s3_backup.py

echo.
echo バックアップ完了！
echo ログファイル: backup.log
echo.
pause

