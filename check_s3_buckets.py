#!/usr/bin/env python3
"""
S3バケット一覧を確認するスクリプト
"""

import boto3
import logging

# ログ設定
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def list_s3_buckets():
    """
    既存のS3バケット一覧を表示
    """
    try:
        s3_client = boto3.client('s3')
        
        logger.info("🔍 既存のS3バケット一覧を取得中...")
        
        response = s3_client.list_buckets()
        
        if 'Buckets' in response:
            logger.info(f"📋 見つかったバケット数: {len(response['Buckets'])}")
            
            for bucket in response['Buckets']:
                bucket_name = bucket['Name']
                creation_date = bucket['CreationDate']
                
                logger.info(f"  📁 {bucket_name} (作成日: {creation_date})")
                
                # バケットのリージョンを取得
                try:
                    location_response = s3_client.get_bucket_location(Bucket=bucket_name)
                    region = location_response.get('LocationConstraint', 'us-east-1')
                    if region is None:
                        region = 'us-east-1'
                    logger.info(f"     🌍 リージョン: {region}")
                except Exception as e:
                    logger.warning(f"     ⚠️ リージョン取得エラー: {e}")
        else:
            logger.info("📋 S3バケットが見つかりませんでした")
            
    except Exception as e:
        logger.error(f"❌ S3バケット一覧取得エラー: {e}")

def create_backup_bucket():
    """
    バックアップ用のS3バケットを作成
    """
    try:
        s3_client = boto3.client('s3')
        
        # バケット名（一意である必要がある）
        bucket_name = 'ebay-backup-haata-2024'
        region = 'ap-northeast-1'
        
        logger.info(f"🚀 バックアップ用S3バケット '{bucket_name}' を作成中...")
        
        # バケットを作成
        if region == 'us-east-1':
            s3_client.create_bucket(Bucket=bucket_name)
        else:
            s3_client.create_bucket(
                Bucket=bucket_name,
                CreateBucketConfiguration={'LocationConstraint': region}
            )
        
        logger.info(f"✅ バックアップ用S3バケット '{bucket_name}' を作成しました")
        logger.info(f"   🌍 リージョン: {region}")
        
        return bucket_name
        
    except s3_client.exceptions.BucketAlreadyExists:
        logger.warning(f"⚠️ バケット '{bucket_name}' は既に存在します")
        return bucket_name
    except s3_client.exceptions.BucketAlreadyOwnedByYou:
        logger.warning(f"⚠️ バケット '{bucket_name}' は既にあなたが所有しています")
        return bucket_name
    except Exception as e:
        logger.error(f"❌ S3バケット作成エラー: {e}")
        return None

def main():
    """
    メイン実行関数
    """
    logger.info("🚀 S3バケット確認・作成スクリプトを開始します...")
    
    # 既存のバケット一覧を表示
    list_s3_buckets()
    
    print("\n" + "="*50)
    
    # バックアップ用バケットを作成
    backup_bucket = create_backup_bucket()
    
    if backup_bucket:
        print(f"\n🎉 バックアップ用バケット: {backup_bucket}")
        print("📝 次のステップ:")
        print("1. s3_backup.py の BUCKET_NAME を更新")
        print("2. backup_config.py の S3_BUCKET_NAME を更新")
        print("3. 手動バックアップを実行")

if __name__ == "__main__":
    main()

