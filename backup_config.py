"""
S3バックアップ設定ファイル
実際の値に置き換えてください
"""

# AWS設定
AWS_REGION = 'ap-northeast-1'  # 東京リージョン

# S3バケット設定
S3_BUCKET_NAME = 'your-ebay-backup-bucket'  # ← 実際のバケット名に変更

# バックアップ設定
BACKUP_PREFIX = 'backups'
BACKUP_RETENTION_DAYS = 30  # バックアップ保持期間（日）

# データベースファイル設定
DATABASE_FILES = [
    'sales.db',
    'inventory.db', 
    'y.db'
]

# ログ設定
LOG_LEVEL = 'INFO'
LOG_FILE = 'backup.log'

# 通知設定（オプション）
SLACK_WEBHOOK_URL = None  # Slack通知を使用する場合は設定
NOTIFICATION_ENABLED = False

