#!/usr/bin/env python3
"""
AWS Lambda用 SQLiteデータベースファイルをAWS S3にバックアップするスクリプト
"""

import boto3
import os
import logging
import json
from datetime import datetime
import tempfile
import shutil

# ロギング設定
logger = logging.getLogger()
logger.setLevel(logging.INFO)

def lambda_handler(event, context):
    """
    AWS Lambda メイン関数
    """
    try:
        # 環境変数から設定を取得
        bucket_name = os.environ.get('S3_BUCKET_NAME')
        region_name = os.environ.get('AWS_REGION', 'ap-northeast-1')
        
        if not bucket_name:
            logger.error("S3_BUCKET_NAME環境変数が設定されていません")
            return {
                'statusCode': 400,
                'body': json.dumps({'error': 'S3_BUCKET_NAME environment variable not set'})
            }
        
        # S3クライアントを初期化
        s3 = boto3.client('s3', region_name=region_name)
        
        # バックアップ実行
        result = backup_databases(s3, bucket_name)
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': 'Backup completed successfully',
                'details': result
            })
        }
        
    except Exception as e:
        logger.error(f"Lambda execution failed: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }

def backup_databases(s3_client, bucket_name):
    """
    指定されたデータベースファイルをS3バケットにバックアップする
    """
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    # バックアップ対象のデータベースファイル
    databases = ['sales.db', 'inventory.db', 'y.db']
    
    logger.info("🚀 S3へのデータベースバックアップを開始します...")
    
    backup_results = []
    
    for db_file in databases:
        try:
            # 一時ディレクトリにファイルをコピー
            with tempfile.TemporaryDirectory() as temp_dir:
                temp_file_path = os.path.join(temp_dir, db_file)
                
                # ファイルが存在するかチェック
                if os.path.exists(db_file):
                    shutil.copy2(db_file, temp_file_path)
                    
                    # S3にアップロード
                    s3_key = f'backups/{timestamp}/{db_file}'
                    s3_client.upload_file(
                        temp_file_path, 
                        bucket_name, 
                        s3_key, 
                        ExtraArgs={'ServerSideEncryption': 'AES256'}
                    )
                    
                    logger.info(f'✅ {db_file} をS3バケット "{bucket_name}" の "{s3_key}" にバックアップしました')
                    backup_results.append({
                        'file': db_file,
                        'status': 'success',
                        's3_key': s3_key
                    })
                else:
                    logger.warning(f'⚠️ {db_file} が見つかりませんでした。スキップします。')
                    backup_results.append({
                        'file': db_file,
                        'status': 'skipped',
                        'reason': 'file not found'
                    })
                    
        except Exception as e:
            logger.error(f'❌ {db_file} のS3へのアップロード中にエラーが発生しました: {e}')
            backup_results.append({
                'file': db_file,
                'status': 'error',
                'error': str(e)
            })
    
    logger.info("✅ データベースバックアップが完了しました。")
    return backup_results

def list_backups(s3_client, bucket_name):
    """
    S3バケット内のバックアップ一覧を取得する
    """
    try:
        logger.info(f"🔍 S3バケット '{bucket_name}' のバックアップ一覧を表示します...")
        
        response = s3_client.list_objects_v2(Bucket=bucket_name, Prefix='backups/')
        
        backups = []
        if 'Contents' in response:
            for obj in response['Contents']:
                backups.append({
                    'key': obj['Key'],
                    'last_modified': obj['LastModified'].isoformat(),
                    'size': obj['Size']
                })
        
        return backups
        
    except Exception as e:
        logger.error(f"❌ バックアップ一覧の取得中にエラーが発生しました: {e}")
        return []

def restore_from_s3(s3_client, bucket_name, s3_key, local_path):
    """
    S3から指定されたバックアップファイルをローカルに復元する
    """
    try:
        logger.info(f"📥 S3から '{s3_key}' を '{local_path}' に復元中...")
        s3_client.download_file(bucket_name, s3_key, local_path)
        logger.info(f"✅ '{s3_key}' を正常に復元しました。")
        return True
    except Exception as e:
        logger.error(f"❌ '{s3_key}' の復元中にエラーが発生しました: {e}")
        return False

# テスト用のローカル実行
if __name__ == "__main__":
    # ローカルテスト用の設定
    os.environ['S3_BUCKET_NAME'] = 'your-ebay-backup-bucket'
    os.environ['AWS_REGION'] = 'ap-northeast-1'
    
    # ローカルテスト実行
    result = lambda_handler({}, {})
    print(json.dumps(result, indent=2, ensure_ascii=False))

