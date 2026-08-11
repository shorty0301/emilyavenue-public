#!/usr/bin/env python3
"""
AWS認証情報を設定するスクリプト
"""

import os
import boto3
import logging

# ログ設定
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def setup_aws_credentials():
    """
    AWS認証情報を設定
    """
    print("🔑 AWS認証情報を設定します")
    print("=" * 50)
    
    # 認証情報を入力
    access_key_id = input("アクセスキーID を入力してください: ").strip()
    secret_access_key = input("シークレットアクセスキー を入力してください: ").strip()
    region = input("リージョン (デフォルト: ap-northeast-1): ").strip() or "ap-northeast-1"
    
    # 環境変数を設定
    os.environ['AWS_ACCESS_KEY_ID'] = access_key_id
    os.environ['AWS_SECRET_ACCESS_KEY'] = secret_access_key
    os.environ['AWS_DEFAULT_REGION'] = region
    
    print("\n✅ 環境変数を設定しました")
    
    # 認証情報ファイルを作成
    aws_dir = os.path.expanduser('~/.aws')
    os.makedirs(aws_dir, exist_ok=True)
    
    # credentials ファイル
    credentials_file = os.path.join(aws_dir, 'credentials')
    with open(credentials_file, 'w') as f:
        f.write(f"""[default]
aws_access_key_id = {access_key_id}
aws_secret_access_key = {secret_access_key}
""")
    
    # config ファイル
    config_file = os.path.join(aws_dir, 'config')
    with open(config_file, 'w') as f:
        f.write(f"""[default]
region = {region}
output = json
""")
    
    print(f"✅ 認証情報ファイルを作成しました:")
    print(f"   {credentials_file}")
    print(f"   {config_file}")
    
    return True

def test_aws_connection():
    """
    AWS接続をテスト
    """
    try:
        print("\n🧪 AWS接続をテスト中...")
        
        # S3クライアントを作成
        s3_client = boto3.client('s3')
        
        # バケット一覧を取得
        response = s3_client.list_buckets()
        
        print("✅ AWS接続成功！")
        print(f"📋 見つかったバケット数: {len(response['Buckets'])}")
        
        for bucket in response['Buckets'][:5]:  # 最初の5個だけ表示
            print(f"   📁 {bucket['Name']}")
        
        if len(response['Buckets']) > 5:
            print(f"   ... 他 {len(response['Buckets']) - 5} 個")
        
        return True
        
    except Exception as e:
        print(f"❌ AWS接続エラー: {e}")
        return False

def create_s3_bucket():
    """
    S3バケットを作成
    """
    try:
        print("\n🚀 S3バケットを作成します...")
        
        s3_client = boto3.client('s3')
        
        # バケット名（一意である必要がある）
        bucket_name = 'ebay-backup-haata-2024'
        region = 'ap-northeast-1'
        
        print(f"📦 バケット名: {bucket_name}")
        print(f"🌍 リージョン: {region}")
        
        # バケットを作成
        if region == 'us-east-1':
            s3_client.create_bucket(Bucket=bucket_name)
        else:
            s3_client.create_bucket(
                Bucket=bucket_name,
                CreateBucketConfiguration={'LocationConstraint': region}
            )
        
        print(f"✅ S3バケット '{bucket_name}' を作成しました")
        return bucket_name
        
    except s3_client.exceptions.BucketAlreadyExists:
        print(f"⚠️ バケット '{bucket_name}' は既に存在します")
        return bucket_name
    except s3_client.exceptions.BucketAlreadyOwnedByYou:
        print(f"⚠️ バケット '{bucket_name}' は既にあなたが所有しています")
        return bucket_name
    except Exception as e:
        print(f"❌ S3バケット作成エラー: {e}")
        return None

def main():
    """
    メイン実行関数
    """
    print("🚀 AWS認証情報設定スクリプト")
    print("=" * 50)
    
    # 1. 認証情報を設定
    if not setup_aws_credentials():
        print("❌ 認証情報の設定に失敗しました")
        return
    
    # 2. 接続をテスト
    if not test_aws_connection():
        print("❌ AWS接続テストに失敗しました")
        return
    
    # 3. S3バケットを作成
    bucket_name = create_s3_bucket()
    
    if bucket_name:
        print(f"\n🎉 セットアップ完了！")
        print(f"📦 S3バケット: {bucket_name}")
        print("\n📝 次のステップ:")
        print("1. s3_backup.py の BUCKET_NAME を更新")
        print("2. 手動バックアップを実行")
        print("3. AWS Lambda設定")
    else:
        print("❌ S3バケットの作成に失敗しました")

if __name__ == "__main__":
    main()

