# S3バックアップシステム セットアップガイド

## 🚀 セットアップ手順

### 1. AWSアカウント準備
- AWSアカウントにログイン
- IAMユーザーを作成（プログラム用アクセス）
- S3フルアクセスポリシーを付与

### 2. S3バケット作成
```bash
# AWS CLIでバケット作成
aws s3 mb s3://your-ebay-backup-bucket --region ap-northeast-1
```

### 3. AWS認証情報設定
```bash
# AWS CLI設定
aws configure

# または環境変数設定
set AWS_ACCESS_KEY_ID=your_access_key
set AWS_SECRET_ACCESS_KEY=your_secret_key
set AWS_DEFAULT_REGION=ap-northeast-1
```

### 4. 設定ファイル更新
`backup_config.py` を編集：
```python
S3_BUCKET_NAME = 'your-actual-bucket-name'  # 実際のバケット名に変更
```

### 5. 必要なライブラリインストール
```bash
pip install boto3
```

### 6. バックアップ実行
```bash
# 手動実行
python s3_backup.py

# またはバッチファイル実行
backup_databases.bat
```

## 📋 使用方法

### 手動バックアップ
```bash
python s3_backup.py
```

### 自動バックアップ設定
Windowsタスクスケジューラで毎日実行：
1. タスクスケジューラを開く
2. 基本タスクの作成
3. トリガー: 毎日
4. 操作: プログラムの開始
5. プログラム: `python`
6. 引数: `s3_backup.py`
7. 開始: `C:\Users\haata\ebayebay`

### 復元方法
```python
from s3_backup import S3BackupManager

backup_manager = S3BackupManager('your-bucket-name')
backup_manager.restore_database('backups/20241201_120000/sales_20241201_120000.db', 'sales.db')
```

## 🔧 トラブルシューティング

### よくある問題

#### 1. 認証エラー
```
NoCredentialsError: Unable to locate credentials
```
**解決方法**: AWS認証情報を設定してください

#### 2. バケットアクセスエラー
```
AccessDenied: Access Denied
```
**解決方法**: IAMユーザーにS3権限を付与してください

#### 3. バケットが存在しない
```
NoSuchBucket: The specified bucket does not exist
```
**解決方法**: バケット名を確認し、作成してください

## 📊 コスト概算

### S3料金（東京リージョン）
- **ストレージ**: $0.025/GB/月
- **PUT リクエスト**: $0.0004/1000リクエスト
- **GET リクエスト**: $0.0004/1000リクエスト

### 月額予想コスト
- データベースサイズ: 約50KB
- 月額バックアップ: 約30回
- **月額コスト**: 約$0.01（1円未満）

## 🛡️ セキュリティ

### 推奨設定
1. **暗号化**: サーバーサイド暗号化（AES256）を有効化
2. **アクセス制御**: IAMロールで最小権限を付与
3. **バージョニング**: バケットバージョニングを有効化
4. **ライフサイクル**: 古いバックアップを自動削除

## 📞 サポート

問題が発生した場合：
1. `backup.log` ファイルを確認
2. AWS CloudTrailでAPI呼び出しを確認
3. S3バケットのアクセスログを確認

