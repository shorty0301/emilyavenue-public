#!/usr/bin/env python3
"""
S3バケットからeBay画像を削除するスクリプト
"""
import boto3
import os

def delete_s3_images():
    try:
        # S3クライアントを作成
        s3_client = boto3.client('s3')
        bucket_name = 'ebay-images-bucket'
        
        # uploadsフォルダ内の全ファイルをリスト
        response = s3_client.list_objects_v2(
            Bucket=bucket_name,
            Prefix='uploads/'
        )
        
        if 'Contents' in response:
            print(f"削除対象ファイル数: {len(response['Contents'])}")
            
            for obj in response['Contents']:
                key = obj['Key']
                print(f"削除中: {key}")
                
                # ファイルを削除
                s3_client.delete_object(
                    Bucket=bucket_name,
                    Key=key
                )
                print(f"✅ 削除完了: {key}")
        else:
            print("削除対象ファイルがありません")
            
    except Exception as e:
        print(f"❌ エラー: {e}")

if __name__ == "__main__":
    delete_s3_images()
