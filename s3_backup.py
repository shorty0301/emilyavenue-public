#!/usr/bin/env python3
"""
AWS S3 データベースバックアップシステム
売上データベースを自動的にS3にバックアップします
"""

import boto3
import os
import logging
from datetime import datetime
from pathlib import Path

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('backup.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class S3BackupManager:
    def __init__(self, bucket_name, aws_region='ap-northeast-1'):
        """
        S3バックアップマネージャーの初期化
        
        Args:
            bucket_name (str): S3バケット名
            aws_region (str): AWSリージョン
        """
        self.bucket_name = bucket_name
        self.aws_region = aws_region
        
        try:
            # S3クライアントの初期化
            self.s3_client = boto3.client('s3', region_name=aws_region)
            logger.info(f"✅ S3クライアント初期化完了 - リージョン: {aws_region}")
        except Exception as e:
            logger.error(f"❌ S3クライアント初期化エラー: {e}")
            raise
    
    def backup_database(self, db_file, backup_prefix='backups'):
        """
        データベースファイルをS3にバックアップ
        
        Args:
            db_file (str): バックアップするデータベースファイル
            backup_prefix (str): S3内のバックアッププレフィックス
            
        Returns:
            bool: バックアップ成功の場合True
        """
        if not os.path.exists(db_file):
            logger.warning(f"⚠️ ファイルが存在しません: {db_file}")
            return False
        
        try:
            # タイムスタンプ付きファイル名
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            file_extension = Path(db_file).suffix
            backup_filename = f"{Path(db_file).stem}_{timestamp}{file_extension}"
            
            # S3キー（パス）
            s3_key = f"{backup_prefix}/{timestamp}/{backup_filename}"
            
            # ファイルサイズ取得
            file_size = os.path.getsize(db_file)
            
            # S3にアップロード
            logger.info(f"📤 アップロード開始: {db_file} -> s3://{self.bucket_name}/{s3_key}")
            
            self.s3_client.upload_file(
                db_file, 
                self.bucket_name, 
                s3_key,
                ExtraArgs={
                    'ServerSideEncryption': 'AES256',
                    'Metadata': {
                        'backup_date': timestamp,
                        'original_file': db_file,
                        'file_size': str(file_size)
                    }
                }
            )
            
            logger.info(f"✅ バックアップ完了: {backup_filename} ({file_size} bytes)")
            return True
            
        except Exception as e:
            logger.error(f"❌ バックアップエラー ({db_file}): {e}")
            return False
    
    def backup_all_databases(self):
        """
        全てのデータベースファイルをバックアップ
        """
        databases = ['sales.db', 'inventory.db', 'y.db']
        success_count = 0
        
        logger.info("🔄 全データベースバックアップ開始")
        
        for db_file in databases:
            if self.backup_database(db_file):
                success_count += 1
        
        logger.info(f"📊 バックアップ結果: {success_count}/{len(databases)} ファイル成功")
        return success_count == len(databases)
    
    def list_backups(self, limit=10):
        """
        バックアップ一覧を取得
        
        Args:
            limit (int): 取得する件数
            
        Returns:
            list: バックアップ情報のリスト
        """
        try:
            response = self.s3_client.list_objects_v2(
                Bucket=self.bucket_name,
                Prefix='backups/',
                MaxKeys=limit
            )
            
            backups = []
            if 'Contents' in response:
                for obj in response['Contents']:
                    backups.append({
                        'key': obj['Key'],
                        'size': obj['Size'],
                        'last_modified': obj['LastModified']
                    })
            
            logger.info(f"📋 バックアップ一覧: {len(backups)}件")
            return backups
            
        except Exception as e:
            logger.error(f"❌ バックアップ一覧取得エラー: {e}")
            return []
    
    def restore_database(self, s3_key, local_file):
        """
        S3からデータベースを復元
        
        Args:
            s3_key (str): S3オブジェクトキー
            local_file (str): 復元先のローカルファイルパス
            
        Returns:
            bool: 復元成功の場合True
        """
        try:
            logger.info(f"📥 復元開始: s3://{self.bucket_name}/{s3_key} -> {local_file}")
            
            self.s3_client.download_file(
                self.bucket_name,
                s3_key,
                local_file
            )
            
            logger.info(f"✅ 復元完了: {local_file}")
            return True
            
        except Exception as e:
            logger.error(f"❌ 復元エラー: {e}")
            return False

def main():
    """メイン実行関数"""
    # 設定（実際の値に置き換えてください）
    BUCKET_NAME = 'your-ebay-backup-bucket'  # ← 実際のバケット名に変更
    AWS_REGION = 'ap-northeast-1'
    
    try:
        # バックアップマネージャーの初期化
        backup_manager = S3BackupManager(BUCKET_NAME, AWS_REGION)
        
        # 全データベースのバックアップ実行
        success = backup_manager.backup_all_databases()
        
        if success:
            logger.info("🎉 全バックアップ完了")
        else:
            logger.warning("⚠️ 一部バックアップが失敗しました")
        
        # バックアップ一覧表示
        backups = backup_manager.list_backups(5)
        for backup in backups:
            logger.info(f"📁 {backup['key']} - {backup['size']} bytes - {backup['last_modified']}")
            
    except Exception as e:
        logger.error(f"❌ メイン実行エラー: {e}")

if __name__ == "__main__":
    main()

