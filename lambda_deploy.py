#!/usr/bin/env python3
"""
AWS Lambda関数をデプロイするためのスクリプト
"""

import boto3
import zipfile
import os
import json
from datetime import datetime

def create_deployment_package():
    """
    Lambda用のデプロイメントパッケージ（ZIPファイル）を作成
    """
    print("📦 Lambdaデプロイメントパッケージを作成中...")
    
    # 必要なファイルのリスト
    files_to_include = [
        'lambda_backup.py',
        'requirements.txt'  # 依存関係の確認用
    ]
    
    zip_filename = 'lambda_backup_package.zip'
    
    with zipfile.ZipFile(zip_filename, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for file in files_to_include:
            if os.path.exists(file):
                zipf.write(file)
                print(f"  ✅ {file} を追加")
            else:
                print(f"  ⚠️ {file} が見つかりません")
    
    print(f"✅ デプロイメントパッケージ '{zip_filename}' を作成しました")
    return zip_filename

def create_lambda_function(function_name, role_arn, zip_filename):
    """
    Lambda関数を作成
    """
    print(f"🚀 Lambda関数 '{function_name}' を作成中...")
    
    lambda_client = boto3.client('lambda')
    
    try:
        # ZIPファイルを読み込み
        with open(zip_filename, 'rb') as zip_file:
            zip_content = zip_file.read()
        
        # Lambda関数を作成
        response = lambda_client.create_function(
            FunctionName=function_name,
            Runtime='python3.9',
            Role=role_arn,
            Handler='lambda_backup.lambda_handler',
            Code={'ZipFile': zip_content},
            Description='eBayデータベース自動バックアップ関数',
            Timeout=300,  # 5分
            MemorySize=256,  # 256MB
            Environment={
                'Variables': {
                    'S3_BUCKET_NAME': 'your-ebay-backup-bucket',  # 実際のバケット名に変更
                    'AWS_REGION': 'ap-northeast-1'
                }
            }
        )
        
        print(f"✅ Lambda関数 '{function_name}' を作成しました")
        print(f"   ARN: {response['FunctionArn']}")
        return response['FunctionArn']
        
    except lambda_client.exceptions.ResourceConflictException:
        print(f"⚠️ Lambda関数 '{function_name}' は既に存在します")
        return update_lambda_function(function_name, zip_filename)
    except Exception as e:
        print(f"❌ Lambda関数の作成中にエラーが発生しました: {e}")
        return None

def update_lambda_function(function_name, zip_filename):
    """
    既存のLambda関数を更新
    """
    print(f"🔄 Lambda関数 '{function_name}' を更新中...")
    
    lambda_client = boto3.client('lambda')
    
    try:
        # ZIPファイルを読み込み
        with open(zip_filename, 'rb') as zip_file:
            zip_content = zip_file.read()
        
        # Lambda関数を更新
        response = lambda_client.update_function_code(
            FunctionName=function_name,
            ZipFile=zip_content
        )
        
        print(f"✅ Lambda関数 '{function_name}' を更新しました")
        return response['FunctionArn']
        
    except Exception as e:
        print(f"❌ Lambda関数の更新中にエラーが発生しました: {e}")
        return None

def create_cloudwatch_rule(rule_name, schedule_expression):
    """
    CloudWatch Events ルールを作成
    """
    print(f"⏰ CloudWatch Events ルール '{rule_name}' を作成中...")
    
    events_client = boto3.client('events')
    
    try:
        # ルールを作成
        response = events_client.put_rule(
            Name=rule_name,
            ScheduleExpression=schedule_expression,
            Description='eBayデータベース自動バックアップスケジュール',
            State='ENABLED'
        )
        
        print(f"✅ CloudWatch Events ルール '{rule_name}' を作成しました")
        print(f"   ARN: {response['RuleArn']}")
        return response['RuleArn']
        
    except Exception as e:
        print(f"❌ CloudWatch Events ルールの作成中にエラーが発生しました: {e}")
        return None

def add_lambda_permission(function_name, rule_arn):
    """
    Lambda関数にCloudWatch Eventsからの実行権限を追加
    """
    print(f"🔐 Lambda関数 '{function_name}' に権限を追加中...")
    
    lambda_client = boto3.client('lambda')
    
    try:
        # 権限を追加
        lambda_client.add_permission(
            FunctionName=function_name,
            StatementId=f'{function_name}-cloudwatch-events',
            Action='lambda:InvokeFunction',
            Principal='events.amazonaws.com',
            SourceArn=rule_arn
        )
        
        print(f"✅ Lambda関数 '{function_name}' に権限を追加しました")
        return True
        
    except lambda_client.exceptions.ResourceConflictException:
        print(f"⚠️ 権限は既に存在します")
        return True
    except Exception as e:
        print(f"❌ 権限の追加中にエラーが発生しました: {e}")
        return False

def add_cloudwatch_target(rule_name, function_arn):
    """
    CloudWatch Events ルールにLambda関数をターゲットとして追加
    """
    print(f"🎯 CloudWatch Events ルール '{rule_name}' にターゲットを追加中...")
    
    events_client = boto3.client('events')
    
    try:
        # ターゲットを追加
        response = events_client.put_targets(
            Rule=rule_name,
            Targets=[
                {
                    'Id': '1',
                    'Arn': function_arn,
                    'Input': json.dumps({})  # 空のイベント
                }
            ]
        )
        
        if response['FailedEntryCount'] == 0:
            print(f"✅ CloudWatch Events ルール '{rule_name}' にターゲットを追加しました")
            return True
        else:
            print(f"❌ ターゲットの追加に失敗しました: {response['FailedEntries']}")
            return False
            
    except Exception as e:
        print(f"❌ ターゲットの追加中にエラーが発生しました: {e}")
        return False

def main():
    """
    メイン実行関数
    """
    print("🚀 AWS Lambda デプロイメントを開始します...")
    
    # 設定
    function_name = 'ebay-db-backup'
    rule_name = 'ebay-db-backup-schedule'
    schedule_expression = 'cron(0 18 * * ? *)'  # 毎日午前3時（UTC 18:00）
    role_arn = 'arn:aws:iam::YOUR_ACCOUNT_ID:role/lambda-s3-backup-role'  # 実際のロールARNに変更
    
    print(f"📋 設定:")
    print(f"   Lambda関数名: {function_name}")
    print(f"   CloudWatchルール名: {rule_name}")
    print(f"   スケジュール: {schedule_expression} (毎日午前3時)")
    print(f"   IAMロール: {role_arn}")
    print()
    
    # 1. デプロイメントパッケージを作成
    zip_filename = create_deployment_package()
    
    # 2. Lambda関数を作成/更新
    function_arn = create_lambda_function(function_name, role_arn, zip_filename)
    if not function_arn:
        print("❌ Lambda関数の作成に失敗しました")
        return
    
    # 3. CloudWatch Events ルールを作成
    rule_arn = create_cloudwatch_rule(rule_name, schedule_expression)
    if not rule_arn:
        print("❌ CloudWatch Events ルールの作成に失敗しました")
        return
    
    # 4. Lambda関数に権限を追加
    if not add_lambda_permission(function_name, rule_arn):
        print("❌ Lambda関数の権限追加に失敗しました")
        return
    
    # 5. CloudWatch Events ルールにターゲットを追加
    if not add_cloudwatch_target(rule_name, function_arn):
        print("❌ CloudWatch Events ルールのターゲット追加に失敗しました")
        return
    
    print()
    print("🎉 AWS Lambda デプロイメントが完了しました！")
    print()
    print("📝 次のステップ:")
    print("1. IAMロール 'lambda-s3-backup-role' を作成")
    print("2. S3バケット名を 'your-ebay-backup-bucket' から実際の名前に変更")
    print("3. アカウントIDを 'YOUR_ACCOUNT_ID' から実際のIDに変更")
    print("4. Lambda関数をテスト実行")
    print()
    print("🔧 設定変更が必要な項目:")
    print(f"   - role_arn: {role_arn}")
    print("   - S3_BUCKET_NAME: your-ebay-backup-bucket")

if __name__ == "__main__":
    main()

