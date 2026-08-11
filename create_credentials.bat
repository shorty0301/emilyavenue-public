@echo off
echo AWS認証情報ファイルを作成します...

REM .awsディレクトリを作成
if not exist "%USERPROFILE%\.aws" mkdir "%USERPROFILE%\.aws"

REM credentialsファイルを作成
echo [default] > "%USERPROFILE%\.aws\credentials"
echo aws_access_key_id = YOUR_AWS_ACCESS_KEY_ID >> "%USERPROFILE%\.aws\credentials"
echo aws_secret_access_key = YOUR_AWS_SECRET_ACCESS_KEY >> "%USERPROFILE%\.aws\credentials"

REM configファイルを作成
echo [default] > "%USERPROFILE%\.aws\config"
echo region = ap-northeast-1 >> "%USERPROFILE%\.aws\config"
echo output = json >> "%USERPROFILE%\.aws\config"

echo.
echo ✅ AWS認証情報ファイルを作成しました！
echo 📁 場所: %USERPROFILE%\.aws\
echo.
echo 📝 次のステップ:
echo 1. python check_s3_buckets.py を実行してS3バケットを作成
echo 2. python s3_backup.py --backup を実行してバックアップ
echo.
pause

